"""La VPN de cada equipo: WireGuard (o la que tenga NetworkManager) y Tailscale.

Solo se cierra lo que abrió Perigeo: se apunta en un fichero con el `boot_id`,
para que la marca sobreviva a una recarga del plugin pero no a un reinicio.
"""

import asyncio
import json
import os
import re

from . import commands

NINGUNA = ""
NM = "nm"
TAILSCALE = "tailscale"
TIPOS = (NINGUNA, NM, TAILSCALE)
ESPERA = 30
ESPERA_CASA = 2.0
BOOT_ID = "/proc/sys/kernel/random/boot_id"
RUTAS_TAILSCALE = ("/opt/tailscale/tailscale", "/usr/bin/tailscale")
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
# El plugin corre fuera de la sesión del usuario y polkit le niega la red: ver docs/HALLAZGOS.md.
_EN_SESION = ["systemd-run", "--user", "--wait", "--pipe", "--quiet", "--collect", "--setenv=LC_ALL=C"]


class Fallo(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code = code
        self.detail = detail


def es_uuid(valor):
    return isinstance(valor, str) and _UUID.fullmatch(valor) is not None


def direccion_de_casa(texto):
    """(equipo, puerto) de `equipo:puerto` o `[IPv6]:puerto`; None si no vale."""
    hallado = re.fullmatch(r"(?:\[([0-9A-Fa-f:.%a-z]+)\]|([A-Za-z0-9_][A-Za-z0-9._-]*)):(\d{1,5})",
                           texto if isinstance(texto, str) else "")
    if not hallado or not 0 < int(hallado[3]) < 65536:
        return None
    return hallado[1] or hallado[2], int(hallado[3])


async def responde(direccion, espera=ESPERA_CASA):
    """¿Acepta una conexión TCP?"""
    try:
        _, escritor = await asyncio.wait_for(asyncio.open_connection(*direccion), espera)
    except (OSError, TimeoutError, ValueError):
        return False
    escritor.close()
    return True


def _campos(linea):
    """Una línea de `nmcli -t`: separa por `:` y deshace los escapes."""
    campos, actual, escape = [], "", False
    for c in linea:
        if escape:
            actual += c
            escape = False
        elif c == "\\":
            escape = True
        elif c == ":":
            campos.append(actual)
            actual = ""
        else:
            actual += c
    return [*campos, actual]


class Vpn:
    def __init__(self, home, marcas, ejecutar=commands.ejecutar, boot_id=BOOT_ID, rutas=None):
        self.home = home
        self.marcas = marcas
        self.ejecutar = ejecutar
        self.boot_id = boot_id
        self.rutas = rutas
        self.cerrojo = asyncio.Lock()
        self.cambios = 0  # para no borrar una marca puesta mientras se miraba

    @property
    def ocupada(self):
        return self.cerrojo.locked()

    async def _correr(self, argv):
        lineas = []
        entorno = {**os.environ, "LC_ALL": "C"}
        resultado = await self.ejecutar(argv, self.home, espera=ESPERA, entorno=entorno,
                                        bruto=lineas.append)
        if resultado["timed_out"]:
            raise Fallo("vpn_tiempo")
        return resultado, lineas

    def _fallo(self, resultado, lineas):
        texto = "\n".join(lineas).lower()
        ultima = resultado["last"]
        if resultado["code"] is None:
            return Fallo("vpn_no_instalada", ultima)
        if "not authorized" in texto:
            return Fallo("vpn_sin_permiso", ultima)
        if "operator" in texto or "access denied" in texto:
            return Fallo("vpn_operator")
        if "unknown connection" in texto:
            return Fallo("vpn_no_existe")
        if "failed to connect to local tailscale" in texto:
            return Fallo("vpn_no_instalada", ultima)
        return Fallo("vpn_fallo", ultima)

    # NetworkManager

    async def _conexiones(self):
        resultado, lineas = await self._correr(
            ["nmcli", "-t", "-f", "NAME,UUID,TYPE,ACTIVE", "connection", "show"])
        if not resultado["ok"]:
            raise self._fallo(resultado, lineas)
        filas = (_campos(linea) for linea in lineas)
        return [
            {"name": f[0], "uuid": f[1], "active": f[3] == "yes"}
            for f in filas
            if len(f) == 4 and f[2] in ("wireguard", "vpn") and es_uuid(f[1])
        ]

    async def listar(self):
        return [{"uuid": c["uuid"], "name": c["name"]} for c in await self._conexiones()]

    async def permiso(self):
        """True, False o None si no se sabe. Solo lee."""
        resultado, lineas = await self._correr([*_EN_SESION, "nmcli", "general", "permissions"])
        if not resultado["ok"]:
            return None
        for linea in lineas:
            partes = linea.split()
            if len(partes) >= 2 and partes[0] == "org.freedesktop.NetworkManager.network-control":
                return partes[1] == "yes"
        return None

    # Tailscale

    def _tailscale(self):
        rutas = self.rutas
        if rutas is None:
            path = os.environ.get("PATH", "").split(os.pathsep)
            rutas = [os.path.join(c, "tailscale") for c in path if c]
            rutas += [*RUTAS_TAILSCALE, os.path.join(self.home, ".local/bin/tailscale")]
        for ruta in rutas:
            if os.path.isfile(ruta) and os.access(ruta, os.X_OK):
                return ruta
        raise Fallo("vpn_no_instalada")

    async def _estado_tailscale(self):
        resultado, lineas = await self._correr([self._tailscale(), "status", "--json"])
        hallado = re.search(r'"BackendState":\s*"(\w+)"', "\n".join(lineas))
        if not hallado:
            raise self._fallo(resultado, lineas)
        return hallado[1]

    # Común

    async def _activa(self, config):
        if config["kind"] == TAILSCALE:
            return await self._estado_tailscale() in ("Running", "Starting")
        for conexion in await self._conexiones():
            if conexion["uuid"] == config["connection"]:
                return conexion["active"]
        raise Fallo("vpn_no_existe")

    async def activa(self, config):
        antes = self.cambios
        activa = await self._activa(config)
        if not activa and not self.ocupada and self.cambios == antes:
            self._desmarcar(config)
        return activa

    async def estado(self, config):
        try:
            activa, error = await self.activa(config), ""
        except Fallo as fallo:
            activa, error = None, fallo.code
        return {"active": activa, "ours": self.marcada(config), "error": error}

    async def abrir(self, config):
        """Si ya estaba activa no se apunta: no la abrió Perigeo."""
        async with self.cerrojo:
            self.cambios += 1
            if config["kind"] == TAILSCALE:
                estado = await self._estado_tailscale()
                if estado in ("Running", "Starting"):
                    return
                if estado in ("NeedsLogin", "NeedsMachineAuth", "InUseOtherUser"):
                    raise Fallo("vpn_sin_sesion")
                argv = [self._tailscale(), "up", "--timeout=25s"]
            else:
                if await self._activa(config):
                    return
                argv = self._nm("up", config)
            # Antes de subir: si se recarga el plugin a medias, se podrá cerrar.
            self._marcar(config)
            try:
                resultado, lineas = await self._correr(argv)
                if not resultado["ok"]:
                    raise self._fallo(resultado, lineas)
            except Fallo:
                try:
                    subio = await self._activa(config)
                except Fallo:
                    subio = False
                if not subio:
                    self._desmarcar(config)
                    raise

    async def cerrar(self, config):
        """Cierra solo lo que abrió Perigeo. True si ha cerrado algo."""
        async with self.cerrojo:
            self.cambios += 1
            if not self.marcada(config):
                return False
            if not await self._activa(config):
                self._desmarcar(config)
                return False
            argv = ([self._tailscale(), "down"] if config["kind"] == TAILSCALE
                    else self._nm("down", config))
            resultado, lineas = await self._correr(argv)
            if not resultado["ok"]:
                raise self._fallo(resultado, lineas)
            self._desmarcar(config)
            return True

    def _nm(self, accion, config):
        if not es_uuid(config["connection"]):
            raise Fallo("vpn_no_existe")
        return [*_EN_SESION, "nmcli", "--wait", "25", "connection", accion, "uuid",
                config["connection"]]

    # Marcas

    def _arranque(self):
        try:
            with open(self.boot_id, encoding="ascii") as fichero:
                return fichero.read().strip()
        except OSError:
            return ""

    def _leer(self):
        try:
            with open(self.marcas, encoding="utf-8") as fichero:
                datos = json.load(fichero)
            if datos["boot"] == self._arranque():
                return [m for m in datos["open"] if isinstance(m, str)]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return []

    def _escribir(self, marcas):
        os.makedirs(os.path.dirname(self.marcas), exist_ok=True)
        with open(self.marcas + ".tmp", "w", encoding="utf-8") as fichero:
            json.dump({"boot": self._arranque(), "open": marcas}, fichero)
        os.replace(self.marcas + ".tmp", self.marcas)

    @staticmethod
    def _clave(config):
        return TAILSCALE if config["kind"] == TAILSCALE else f"{NM}:{config['connection']}"

    def marcada(self, config):
        return self._clave(config) in self._leer()

    def _marcar(self, config):
        marcas = self._leer()
        if self._clave(config) not in marcas:
            self._escribir([*marcas, self._clave(config)])

    def _desmarcar(self, config):
        marcas = self._leer()
        if self._clave(config) in marcas:
            self._escribir([m for m in marcas if m != self._clave(config)])
