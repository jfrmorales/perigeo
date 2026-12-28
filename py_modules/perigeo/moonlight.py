"""Lectura (nunca escritura) de los equipos emparejados en Moonlight.conf.

El fichero es un INI de QSettings. Dentro de [hosts] las claves son
`1\\uuid=…`, `1\\apps\\2\\name=…`.
"""

import os

RUTAS = (
    # Flatpak
    ".var/app/com.moonlight_stream.Moonlight/config/Moonlight Game Streaming Project/Moonlight.conf",
    # Instalación nativa
    ".config/Moonlight Game Streaming Project/Moonlight.conf",
)
PUERTO_POR_DEFECTO = 47989

_ESCAPES = {
    "a": "\a", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\v",
    '"': '"', "'": "'", "?": "?", "\\": "\\",
}
_HEX = "0123456789abcdefABCDEF"
_OCTAL = "01234567"


def _sin_escapes(texto):
    """Deshace los escapes de QSettings y quita las comillas que delimitan."""
    salida = []
    i = 0
    fin = len(texto)
    while i < fin:
        c = texto[i]
        if c == '"':
            i += 1
            continue
        if c != "\\" or i + 1 >= fin:
            salida.append(c)
            i += 1
            continue
        n = texto[i + 1]
        if n == "x":
            j = i + 2
            while j < fin and texto[j] in _HEX:
                j += 1
            codigo = int(texto[i + 2:j], 16) if j > i + 2 else None
            if codigo is None or codigo > 0x10FFFF:
                salida.append("x")
                i += 2
                continue
            salida.append(chr(codigo))
            i = j
        elif n in _OCTAL:
            j = i + 1
            while j < fin and j < i + 4 and texto[j] in _OCTAL:
                j += 1
            salida.append(chr(int(texto[i + 1:j], 8)))
            i = j
        else:
            salida.append(_ESCAPES.get(n, n))
            i += 2
    return "".join(salida)


def decodificar(crudo):
    """Valor de una línea del INI: comillas, escapes, `@@` y `@ByteArray(…)`."""
    valor = _sin_escapes(crudo.strip())
    if valor.startswith("@ByteArray(") and valor.endswith(")"):
        return valor[len("@ByteArray("):-1]
    if valor.startswith("@@"):
        return valor[1:]
    return valor


def leer_ini(texto):
    """{sección: {clave: valor}}. Las líneas que no se entienden se ignoran."""
    secciones = {}
    actual = secciones.setdefault("General", {})
    for linea in texto.split("\n"):
        linea = linea.rstrip("\r")
        if linea.startswith("[") and linea.endswith("]"):
            actual = secciones.setdefault(linea[1:-1], {})
        elif "=" in linea:
            clave, valor = linea.split("=", 1)
            actual[clave.strip()] = decodificar(valor)
    return secciones


def mac_legible(valor):
    """Los 6 bytes de la MAC como `aa:bb:cc:dd:ee:ff`, o cadena vacía."""
    if len(valor) != 6 or any(ord(c) > 255 for c in valor) or set(valor) == {"\0"}:
        return ""
    return ":".join(f"{ord(c):02x}" for c in valor)


def _puerto(valor):
    try:
        puerto = int(valor)
    except (TypeError, ValueError):
        return PUERTO_POR_DEFECTO
    return puerto if 0 < puerto < 65536 else PUERTO_POR_DEFECTO


def _entero(valor):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return None


def equipos_de(secciones):
    """Equipos emparejados, en el orden de Moonlight."""
    entradas = {}
    for clave, valor in secciones.get("hosts", {}).items():
        indice, separador, campo = clave.partition("\\")
        if separador:
            entradas.setdefault(indice, {})[campo] = valor

    equipos = []
    for indice in sorted(entradas, key=lambda i: _entero(i) or 0):
        e = entradas[indice]
        if not e.get("uuid") or not e.get("hostname"):
            continue

        direcciones = []
        vistas = set()
        for clase in ("manual", "local", "remote"):
            host = e.get(f"{clase}address", "")
            if not host:
                continue
            direccion = (host, _puerto(e.get(f"{clase}port")))
            if direccion not in vistas:
                vistas.add(direccion)
                direcciones.append({"host": direccion[0], "port": direccion[1]})

        apps = {}
        for campo, valor in e.items():
            partes = campo.split("\\")
            if len(partes) == 3 and partes[0] == "apps":
                apps.setdefault(partes[1], {})[partes[2]] = valor
        lista = []
        for numero in sorted(apps, key=lambda i: _entero(i) or 0):
            app = apps[numero]
            ident = _entero(app.get("id"))
            if app.get("name") and ident is not None:
                lista.append({"id": ident, "name": app["name"], "hidden": app.get("hidden") == "true"})

        equipos.append({
            "uuid": e["uuid"],
            "name": e["hostname"],
            "mac": mac_legible(e.get("mac", "")),
            "addresses": direcciones,
            "apps": lista,
        })
    return equipos


def buscar_configuracion(home):
    for relativa in RUTAS:
        ruta = os.path.join(home, relativa)
        if os.path.isfile(ruta):
            return ruta
    return None


def leer_equipos(home):
    """Lista vacía si no hay Moonlight, no hay emparejados o no se puede leer."""
    ruta = buscar_configuracion(home)
    if ruta is None:
        return []
    try:
        with open(ruta, encoding="utf-8", errors="replace") as fichero:
            return equipos_de(leer_ini(fichero.read()))
    except OSError:
        return []
