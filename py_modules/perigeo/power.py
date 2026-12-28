"""Encender, apagar y el estado de cada equipo.

Los errores viajan como códigos (`code`) para que la interfaz los traduzca; el
detalle (`detail`) es la última línea que escribió la orden.
"""

import asyncio
import re

from . import commands, serverinfo, wol
from . import vpn as redes

ENCENDER = "on"
APAGAR = "off"

# Segundos. `tras_orden` es el margen para GameStream cuando la orden ya terminó
# (se supone que deja el equipo en pie); con WoL hay que sumar el arranque.
TIEMPOS = {"wol": 180, "tras_orden": 90, "reenvio_wol": 15, "apagado": 60, "sondeo": 2,
           "al_terminar": 60, "reenvio_rele": 30, "orden_rele": 30}


class Fallo(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code)
        self.code = code
        self.detail = detail


def derivar_estado(info, operacion, apps):
    """Estado que ve el usuario a partir de serverinfo y de la operación en curso."""
    en_curso = operacion is not None and not operacion["done"]
    estado = {"state": "off", "game": None, "host": None, "port": None}
    if info is not None:
        estado.update(state="ready", host=info["host"], port=info["port"])
        if info["currentgame"]:
            nombres = {a["id"]: a["name"] for a in apps}
            estado.update(state="playing", game=nombres.get(info["currentgame"], ""))
    if en_curso and operacion["kind"] == APAGAR:
        estado["state"] = "powering_off"
    elif en_curso and info is None:
        estado["state"] = "booting"
    return estado


def casa(config):
    """(equipo, puerto) que solo responde estando en casa, o None."""
    escrita = redes.direccion_de_casa(config["vpn"]["home"])
    rele = config["power_on"]
    if escrita or rele["method"] != "relay" or not rele["address"]:
        return escrita
    return rele["address"], rele["ssh_port"]


def mac_normalizada(mac):
    if not mac:
        raise Fallo("sin_mac")
    try:
        return wol.mac_a_bytes(mac).hex(":")
    except ValueError as error:
        raise Fallo("mac_mala") from error


def argumentos_ssh(config, host):
    usuario = config["user"]
    if not usuario:
        raise Fallo("ssh_sin_usuario")
    # Nada que ssh pueda tomar por una opción.
    if not re.fullmatch(r"[^-@\s][^@\s]*", usuario) or not re.fullmatch(r"[^-@\s][^@\s]*", host):
        raise Fallo("ssh_destino")
    argv = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
            "-o", "StrictHostKeyChecking=accept-new", "-p", str(config["port"])]
    if config["key"]:
        argv += ["-i", config["key"], "-o", "IdentitiesOnly=yes"]
    argv += ["--", f"{usuario}@{host}"]
    if config["remote_command"]:
        argv.append(config["remote_command"])
    return argv


class Controlador:
    """Una operación como mucho por equipo. Vive en el backend, así que sigue
    aunque se cierre el menú."""

    def __init__(self, home, consultar=serverinfo.consultar, ejecutar=commands.ejecutar,
                 enviar_wol=wol.enviar, tiempos=None, vpn=None, responde=redes.responde):
        self.home = home
        self.consultar = consultar
        self.ejecutar = ejecutar
        self.enviar_wol = enviar_wol
        self.vpn = vpn
        self.responde = responde
        self.tiempos = {**TIEMPOS, **(tiempos or {})}
        self.operaciones = {}
        self.tareas = {}
        self.finales = set()  # órdenes «al terminar» en marcha

    async def estado(self, equipo, config=None):
        red = config["vpn"] if config and config["vpn"]["kind"] and self.vpn else None
        if red is None:
            info, vista, en_casa = await self.consultar(equipo), None, None
        else:
            # A la vez, para que el sondeo del panel no se alargue.
            info, vista, en_casa = await asyncio.gather(
                self.consultar(equipo), self.vpn.estado(red), self._en_casa(config))
        operacion = self.operaciones.get(equipo["uuid"])
        estado = derivar_estado(info, operacion, equipo["apps"])
        if vista is not None:
            vista["at_home"] = en_casa
            if estado["state"] == "off" and not vista["active"] and not en_casa:
                estado["state"] = "away"
        estado["vpn"] = vista
        estado["operation"] = dict(operacion) if operacion else None
        return estado

    async def _en_casa(self, config):
        direccion = casa(config)
        return await self.responde(direccion) if direccion else None

    async def abrir_vpn(self, config):
        """Estando en casa no se abre nunca."""
        if not config["vpn"]["kind"]:
            return {"ok": True, "code": "", "detail": ""}
        if await self._en_casa(config):
            return {"ok": False, "code": "vpn_en_casa", "detail": ""}
        return await self._red(self.vpn.abrir(config["vpn"]))

    async def cerrar_vpn(self, config):
        if not config["vpn"]["kind"]:
            return {"ok": True, "code": "", "detail": ""}
        return await self._red(self.vpn.cerrar(config["vpn"]))

    @staticmethod
    async def _red(accion):
        try:
            await accion
        except redes.Fallo as fallo:
            return {"ok": False, "code": fallo.code, "detail": fallo.detail}
        return {"ok": True, "code": "", "detail": ""}

    async def probar_vpn(self, config):
        """Solo mira: no conecta nada."""
        red = config["vpn"]
        informe = {"error": "", "active": None, "permission": None, "at_home": None}
        if not red["kind"]:
            return informe
        informe["at_home"] = await self._en_casa(config)
        try:
            informe["active"] = await self.vpn.activa(red)
            if red["kind"] == redes.NM:
                informe["permission"] = await self.vpn.permiso()
        except redes.Fallo as fallo:
            informe["error"] = fallo.code
        return informe

    def iniciar(self, clase, equipo, config):
        uuid = equipo["uuid"]
        actual = self.operaciones.get(uuid)
        if actual and not actual["done"]:
            if actual["kind"] == clase:
                return dict(actual)
            raise Fallo("ocupado")
        operacion = {"kind": clase, "done": False, "ok": False, "code": "", "detail": ""}
        self.operaciones[uuid] = operacion
        self.tareas[uuid] = asyncio.ensure_future(self._llevar(operacion, equipo, config))
        return dict(operacion)

    async def esperar(self, uuid):
        tarea = self.tareas.get(uuid)
        if tarea:
            await asyncio.gather(tarea, return_exceptions=True)

    def cancelar(self, uuid):
        """Deja de esperar y mata la orden. No deshace lo que ya se haya enviado."""
        tarea = self.tareas.get(uuid)
        operacion = self.operaciones.get(uuid)
        if tarea and not tarea.done():
            tarea.cancel()
            operacion.update(done=True, ok=False, code="cancelado")

    def ocupado(self):
        if self.vpn and self.vpn.ocupada:
            return True
        return bool(self.finales) or any(not o["done"] for o in self.operaciones.values())

    async def al_terminar(self, argv):
        """La orden opcional tras la sesión, aparte de encender y apagar."""
        if not argv:
            return {"ok": True, "code": "", "detail": ""}
        tarea = asyncio.ensure_future(
            self.ejecutar(argv, self.home, espera=self.tiempos["al_terminar"]))
        self.finales.add(tarea)
        try:
            resultado = await tarea
        except asyncio.CancelledError:
            return {"ok": False, "code": "cancelado", "detail": ""}
        finally:
            self.finales.discard(tarea)
        if resultado["ok"]:
            return {"ok": True, "code": "", "detail": ""}
        codigo = "orden_tiempo" if resultado["timed_out"] else "orden_fallo"
        return {"ok": False, "code": codigo, "detail": resultado["last"]}

    async def cerrar(self):
        finales = list(self.finales)
        for tarea in finales:
            tarea.cancel()
        await asyncio.gather(*finales, return_exceptions=True)
        for uuid in list(self.tareas):
            self.cancelar(uuid)
            await self.esperar(uuid)

    async def _llevar(self, operacion, equipo, config):
        try:
            if operacion["kind"] == ENCENDER:
                await self._encender(operacion, equipo, config["power_on"])
            else:
                await self._apagar(operacion, equipo, config)
            operacion.update(ok=True)
        except Fallo as fallo:
            operacion.update(code=fallo.code, detail=fallo.detail)
        except asyncio.CancelledError:
            operacion.update(code="cancelado")
            raise
        except Exception as error:  # que la interfaz nunca se quede girando
            operacion.update(code="interno", detail=type(error).__name__)
        finally:
            operacion["done"] = True

    async def _orden(self, operacion, argv, espera=None):
        if not argv:
            raise Fallo("sin_orden")

        def progreso(linea):
            operacion["detail"] = linea

        extra = {} if espera is None else {"espera": espera}
        resultado = await self.ejecutar(argv, self.home, progreso=progreso, **extra)
        if resultado["timed_out"]:
            raise Fallo("orden_tiempo", resultado["last"])
        if not resultado["ok"]:
            raise Fallo("orden_fallo", resultado["last"])

    async def _encender(self, operacion, equipo, config):
        if await self.consultar(equipo) is not None:
            return
        if config["method"] == "relay":
            await self._encender_por_rele(operacion, equipo, config)
            return
        if config["method"] == "orden":
            await self._orden(operacion, config["command"])
            limite, mac = self.tiempos["tras_orden"], None
        else:
            limite, mac = self.tiempos["wol"], config["mac"] or equipo["mac"]
            if not mac:
                raise Fallo("sin_mac")

        reloj = asyncio.get_running_loop().time
        fin = reloj() + limite
        siguiente = reloj()
        while True:
            if mac and reloj() >= siguiente:
                try:
                    self.enviar_wol(mac, config["broadcast"], config["port"])
                except ValueError as error:
                    raise Fallo("mac_mala") from error
                except OSError as error:
                    raise Fallo("wol_red", error.strerror or "") from error
                siguiente = reloj() + self.tiempos["reenvio_wol"]
            if await self.consultar(equipo) is not None:
                return
            if reloj() >= fin:
                raise Fallo("no_responde", operacion["detail"])
            await asyncio.sleep(self.tiempos["sondeo"])

    async def _encender_por_rele(self, operacion, equipo, config):
        mac = mac_normalizada(config["mac"] or equipo["mac"])
        if not config["address"]:
            raise Fallo("rele_sin_direccion")
        argv = argumentos_ssh({
            "user": config["user"],
            "key": config["key"],
            "port": config["ssh_port"],
            "remote_command": config["remote_command"].replace("{mac}", mac),
        }, config["address"])
        reloj = asyncio.get_running_loop().time
        fin = reloj() + self.tiempos["wol"]
        siguiente = reloj()
        primera = True
        while True:
            if reloj() >= siguiente:
                try:
                    await self._orden(operacion, argv, espera=self.tiempos["orden_rele"])
                except Fallo:
                    if primera:
                        raise
                primera = False
                siguiente = reloj() + self.tiempos["reenvio_rele"]
            if await self.consultar(equipo) is not None:
                return
            if reloj() >= fin:
                raise Fallo("no_responde", operacion["detail"])
            await asyncio.sleep(self.tiempos["sondeo"])

    async def _vpn_activa(self, red):
        try:
            return await self.vpn.activa(red)
        except redes.Fallo:
            return False

    async def _apagar(self, operacion, equipo, ajustes):
        config = ajustes["power_off"]
        red = ajustes["vpn"] if ajustes["vpn"]["kind"] and self.vpn else None
        habia_vpn = red is not None and await self._vpn_activa(red)
        info = await self.consultar(equipo)
        fallo = None
        try:
            if config["method"] == "orden":
                # Aunque no responda: la orden puede tener que abrir antes una VPN.
                await self._orden(operacion, config["command"])
            else:
                host = config["address"] or (info or {}).get("host")
                if not host:
                    raise Fallo("inalcanzable")
                await self._orden(operacion, argumentos_ssh(config, host))
        except Fallo as error:
            # Al apagar, ssh puede cortarse antes de devolver 0: manda lo que se vea.
            if info is None or error.code not in ("orden_fallo", "orden_tiempo"):
                raise
            fallo = error

        reloj = asyncio.get_running_loop().time
        fin = reloj() + (self.tiempos["apagado"] if fallo is None else 10)
        while await self.consultar(equipo) is not None:
            if reloj() >= fin:
                raise fallo or Fallo("sigue_encendido", operacion["detail"])
            await asyncio.sleep(self.tiempos["sondeo"])
        # Que deje de responder porque se ha cerrado la VPN no es haberse apagado.
        if red is not None and not await self._vpn_activa(red):
            if habia_vpn or (info is None and not await self._en_casa(ajustes)):
                raise Fallo("vpn_caida")
