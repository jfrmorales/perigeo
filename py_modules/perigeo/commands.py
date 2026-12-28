"""Ejecución de órdenes: lista de argumentos, sin shell y con el entorno limpio."""

import asyncio
import os
import re
import signal

ESPERA = 300
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_FECHA = re.compile(r"^\[?\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d\]?\s*")
# Lo que Decky (PyInstaller) y Steam meten en el entorno y estropea a otros programas.
_FUERA = ("LD_PRELOAD", "LD_LIBRARY_PATH", "LD_LIBRARY_PATH_ORIG", "PYTHONHOME", "PYTHONPATH")


def entorno_limpio(base, home):
    entorno = {k: v for k, v in base.items() if k not in _FUERA}
    if base.get("LD_LIBRARY_PATH_ORIG"):
        entorno["LD_LIBRARY_PATH"] = base["LD_LIBRARY_PATH_ORIG"]
    entorno["HOME"] = home
    entorno.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
    entorno.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    return entorno


def expandir(argumento, home):
    """`~` y `~/…` apuntan al home del usuario de la Deck (no hay shell que lo haga)."""
    if argumento == "~" or argumento.startswith("~/"):
        return home + argumento[1:]
    return argumento


def limpiar_linea(linea):
    return _FECHA.sub("", _ANSI.sub("", linea).strip()).strip()[:200]


def _matar(proceso):
    """Mata el grupo entero: un script deja hijos (ssh, curl, sleep)."""
    try:
        os.killpg(proceso.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


async def ejecutar(argv, home, progreso=None, espera=ESPERA, entorno=None, bruto=None):
    """Devuelve {ok, code, last, timed_out}. No lanza excepciones por fallos de la orden."""
    if not argv:
        return {"ok": False, "code": None, "last": "", "timed_out": False}
    argumentos = [expandir(a, home) for a in argv]
    try:
        proceso = await asyncio.create_subprocess_exec(
            *argumentos,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            env=entorno_limpio(os.environ if entorno is None else entorno, home),
            cwd=home if os.path.isdir(home) else None,
            start_new_session=True,
        )
    except (OSError, ValueError) as error:
        motivo = getattr(error, "strerror", None) or str(error)
        return {"ok": False, "code": None, "last": motivo, "timed_out": False}

    ultima = ""

    async def leer():
        nonlocal ultima
        resto = b""
        while True:
            trozo = await proceso.stdout.read(4096)
            if not trozo:
                break
            # `\r` también separa: las barras de progreso reescriben la línea.
            *lineas, resto = re.split(rb"[\r\n]", resto + trozo)
            resto = resto[-4096:]
            for cruda in lineas:
                if bruto and cruda:
                    bruto(cruda.decode("utf-8", "replace"))
                linea = limpiar_linea(cruda.decode("utf-8", "replace"))
                if linea:
                    ultima = linea
                    if progreso:
                        progreso(linea)
        if bruto and resto:
            bruto(resto.decode("utf-8", "replace"))
        linea = limpiar_linea(resto.decode("utf-8", "replace"))
        if linea:
            ultima = linea
            if progreso:
                progreso(linea)

    lectura = asyncio.ensure_future(leer())
    agotado = False
    try:
        try:
            await asyncio.wait_for(proceso.wait(), espera)
        except TimeoutError:
            agotado = True
            _matar(proceso)
            await proceso.wait()
        # Un hijo que se queda con la tubería abierta (un demonio) no debe colgarnos.
        try:
            await asyncio.wait_for(asyncio.shield(lectura), 1)
        except TimeoutError:
            lectura.cancel()
    except asyncio.CancelledError:
        _matar(proceso)
        lectura.cancel()
        raise
    return {
        "ok": not agotado and proceso.returncode == 0,
        "code": proceso.returncode,
        "last": ultima,
        "timed_out": agotado,
    }
