import asyncio
import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
from unittest import mock

import base
from perigeo import power, settings, vpn

ID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
NM = {"kind": "nm", "connection": ID, "home": ""}
TS = {"kind": "tailscale", "connection": "", "home": ""}
ENCENDIDO = {"uuid": base.UUID, "state": "", "currentgame": 0, "host": "192.0.2.10", "port": 47989}


def bien(code=0, last="", timed_out=False):
    return {"ok": code == 0 and not timed_out, "code": code, "last": last, "timed_out": timed_out}


class Falso:
    """NetworkManager y tailscale de mentira."""

    def __init__(self):
        self.activa = False
        self.estado_ts = "Stopped"
        self.fallo = ""
        self.ordenes = []

    async def __call__(self, argv, home, espera=None, entorno=None, bruto=None):
        await asyncio.sleep(0)
        self.ordenes.append(argv)
        if "show" in argv:
            bruto(f"Casa\\: la mía:{ID}:wireguard:{'yes' if self.activa else 'no'}")
            bruto("Cable:11111111-1111-1111-1111-111111111111:802-3-ethernet:yes")
        elif "permissions" in argv:
            bruto("org.freedesktop.NetworkManager.network-control  yes")
        elif "status" in argv:
            bruto("{")
            bruto(f'  "BackendState": "{self.estado_ts}",')
        else:
            if self.fallo:
                bruto(self.fallo)
                return bien(4, self.fallo)
            self.activa = "up" in argv
            self.estado_ts = "Running" if self.activa else "Stopped"
        return bien()


class Caso(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = carpeta.name
        self.boot = os.path.join(self.carpeta, "boot_id")
        self.arrancar("uno")
        binario = os.path.join(self.carpeta, "tailscale")
        with open(binario, "w") as f:
            f.write("")
        os.chmod(binario, 0o755)
        self.binario = binario
        self.red = Falso()

    def arrancar(self, boot):
        with open(self.boot, "w") as f:
            f.write(boot)

    def nueva(self):
        marcas = os.path.join(self.carpeta, "datos", "vpn.json")
        return vpn.Vpn(self.carpeta, marcas, self.red, self.boot, [self.binario])

    def cambios(self):
        return [a for a in self.red.ordenes if "up" in a or "down" in a]


class Vpn(Caso):
    def test_lista_con_dos_puntos_en_el_nombre(self):
        self.assertEqual(asyncio.run(self.nueva().listar()), [{"uuid": ID, "name": "Casa: la mía"}])

    def test_abre_en_la_sesion_y_cierra_solo_lo_suyo(self):
        async def guion():
            v = self.nueva()
            await v.abrir(NM)
            # Sobrevive a una recarga.
            self.assertTrue(await self.nueva().cerrar(NM))
            self.assertFalse(await v.cerrar(NM))

        asyncio.run(guion())
        arriba, abajo = self.cambios()
        self.assertEqual(arriba[:2], ["systemd-run", "--user"])
        self.assertEqual(arriba[-4:], ["connection", "up", "uuid", ID])
        self.assertEqual(abajo[-3], "down")

    def test_ya_activa_no_se_marca(self):
        self.red.activa = True

        async def guion():
            v = self.nueva()
            await v.abrir(NM)
            return await v.cerrar(NM)

        self.assertFalse(asyncio.run(guion()))
        self.assertEqual(self.cambios(), [])

    def test_la_marca_no_sobrevive_a_un_reinicio_ni_a_una_caida(self):
        async def guion():
            v = self.nueva()
            await v.abrir(NM)
            self.arrancar("dos")
            self.assertFalse(v.marcada(NM))
            self.arrancar("uno")
            self.red.activa = False
            self.assertFalse(await v.activa(NM))
            self.assertFalse(v.marcada(NM))

        asyncio.run(guion())

    def test_simultaneas(self):
        async def guion():
            v = self.nueva()
            await asyncio.gather(v.abrir(NM), v.abrir(NM), v.activa(NM))
            self.assertTrue(v.marcada(NM))

        asyncio.run(guion())
        self.assertEqual(len(self.cambios()), 1)

    def codigo(self, corrutina):
        with self.assertRaises(vpn.Fallo) as fallo:
            asyncio.run(corrutina)
        return fallo.exception.code

    def test_errores(self):
        v = self.nueva()
        self.red.fallo = "Error: Connection activation failed: Not authorized to control networking."
        self.assertEqual(self.codigo(v.abrir(NM)), "vpn_sin_permiso")
        self.assertFalse(v.marcada(NM))
        self.assertEqual(self.codigo(self.nueva().abrir({**NM, "connection": ID.replace("a", "f")})),
                         "vpn_no_existe")
        self.red.fallo = "Access denied: use --operator"
        self.assertEqual(self.codigo(self.nueva().abrir(TS)), "vpn_operator")

    def test_tailscale(self):
        for estado in ("NeedsLogin", "NeedsMachineAuth"):
            self.red.estado_ts = estado
            self.assertEqual(self.codigo(self.nueva().abrir(TS)), "vpn_sin_sesion")
        self.assertEqual(self.cambios(), [])
        self.red.estado_ts = "Stopped"
        asyncio.run(self.nueva().abrir(TS))
        self.assertEqual(self.cambios()[-1][1:], ["up", "--timeout=25s"])
        self.assertTrue(asyncio.run(self.nueva().cerrar(TS)))
        self.binario = "/no/existe"
        self.assertEqual(self.codigo(self.nueva().abrir(TS)), "vpn_no_instalada")

    def test_tiempo_agotado(self):
        async def lento(argv, home, **_):
            return bien(timed_out=True)

        v = vpn.Vpn(self.carpeta, os.path.join(self.carpeta, "m"), lento, self.boot)
        self.assertEqual(self.codigo(v.listar()), "vpn_tiempo")

    def test_direccion_de_casa(self):
        self.assertEqual(vpn.direccion_de_casa("192.0.2.1:8006"), ("192.0.2.1", 8006))
        self.assertEqual(vpn.direccion_de_casa("[2001:db8::1]:22"), ("2001:db8::1", 22))
        for mala in ("", "192.0.2.1", "a:0", "a:70000", "2001:db8::1:22", "-x:22", "a b:22", None):
            self.assertIsNone(vpn.direccion_de_casa(mala), mala)


class ConElControlador(Caso):
    def setUp(self):
        super().setUp()
        self.encendido = False
        self.en_casa = False
        self.ssh = []
        self.resultados = []
        self.al_ordenar = lambda: None

    def controlador(self):
        async def consultar(equipo):
            return ENCENDIDO if self.encendido else None

        async def ejecutar(argv, home, progreso=None, espera=None):
            self.ssh.append(argv)
            self.al_ordenar()
            return self.resultados.pop(0) if self.resultados else bien()

        async def responde(direccion):
            self.sondeada = direccion
            return self.en_casa

        tiempos = {"wol": 0.2, "sondeo": 0.01, "reenvio_rele": 0.02, "apagado": 0.1}
        return power.Controlador("/casa", consultar, ejecutar, tiempos=tiempos, vpn=self.nueva(),
                                 responde=responde)

    def config(self, **cambios):
        return settings.normalizar_equipo({"vpn": NM, **cambios})

    def estado(self, config):
        async def guion():
            return await self.controlador().estado(base.equipo(), config)

        return asyncio.run(guion())

    def operar(self, clase, config):
        async def guion():
            c = self.controlador()
            c.iniciar(clase, base.equipo(), config)
            await c.esperar(base.UUID)
            return c.operaciones[base.UUID]

        return asyncio.run(guion())

    def test_estados(self):
        sin_casa = self.estado(self.config())
        self.assertEqual((sin_casa["state"], sin_casa["vpn"]["at_home"]), ("away", None))
        con_casa = self.config(vpn={**NM, "home": "192.0.2.1:8006"})
        self.assertEqual(self.estado(con_casa)["state"], "away")
        self.en_casa = True
        self.assertEqual(self.estado(con_casa)["state"], "off")
        self.en_casa = False
        self.red.activa = True
        self.assertEqual(self.estado(con_casa)["state"], "off")
        self.assertIsNone(self.estado(settings.equipo_por_defecto())["vpn"])

    def test_en_casa_no_se_abre(self):
        self.en_casa = True
        rele = {"method": "relay", "address": "192.0.2.5", "ssh_port": 2222}

        async def guion():
            return await self.controlador().abrir_vpn(self.config(power_on=rele))

        self.assertEqual(asyncio.run(guion())["code"], "vpn_en_casa")
        self.assertEqual(self.sondeada, ("192.0.2.5", 2222))
        self.assertEqual(self.red.ordenes, [])

    def rele(self, **cambios):
        return settings.normalizar_equipo({"power_on": {
            "method": "relay", "user": "jugador", "address": "192.0.2.5", **cambios}})

    def test_rele_sustituye_la_mac_y_repite(self):
        self.al_ordenar = lambda: setattr(self, "encendido", len(self.ssh) >= 3)
        self.resultados = [bien(), bien(255), bien()]
        operacion = self.operar("on", self.rele(mac="02-00-00-00-00-AB"))
        self.assertTrue(operacion["ok"], operacion)
        self.assertEqual(len(self.ssh), 3)
        self.assertEqual(self.ssh[0][-2:], ["jugador@192.0.2.5", "wakeonlan 02:00:00:00:00:ab"])

    def test_rele_falla(self):
        self.resultados = [bien(255, "sin ruta")]
        operacion = self.operar("on", self.rele())
        self.assertEqual((operacion["code"], operacion["detail"]), ("orden_fallo", "sin ruta"))
        self.assertEqual(self.operar("on", self.rele(mac="x; reboot"))["code"], "mac_mala")
        self.assertEqual(self.operar("on", self.rele(address=""))["code"], "rele_sin_direccion")

    def apagado(self):
        return self.config(power_off={"user": "jugador", "address": "192.0.2.10"})

    def test_vpn_caida_no_es_un_apagado(self):
        self.encendido = self.red.activa = True

        def caida():
            self.encendido = self.red.activa = False

        self.al_ordenar = caida
        self.assertEqual(self.operar("off", self.apagado())["code"], "vpn_caida")

    def test_apagado_con_la_vpn_en_pie_o_en_casa(self):
        for activa, en_casa in ((True, False), (False, False), (False, True)):
            self.encendido, self.red.activa, self.en_casa = True, activa, en_casa
            self.al_ordenar = lambda: setattr(self, "encendido", False)
            self.assertTrue(self.operar("off", self.apagado())["ok"], (activa, en_casa))

    def test_sin_ver_el_equipo_y_con_la_vpn_cerrada_no_se_da_por_apagado(self):
        config = self.config(power_off={"method": "orden", "command": ["apagar"]})
        self.assertEqual(self.operar("off", config)["code"], "vpn_caida")


class GuionDelRele(unittest.TestCase):
    def test_envia_el_paquete_de_su_mac(self):
        ruta = os.path.join(base.RAIZ, "docs", "ejemplos", "perigeo-wol")
        cargador = importlib.machinery.SourceFileLoader("perigeo_wol", ruta)
        modulo = importlib.util.module_from_spec(
            importlib.util.spec_from_loader("perigeo_wol", cargador))
        with mock.patch("sys.dont_write_bytecode", True):
            cargador.exec_module(modulo)
        with mock.patch("socket.socket") as enchufe, mock.patch("builtins.print"):
            modulo.main()
        paquete, destino = enchufe().__enter__().sendto.call_args[0]
        self.assertEqual(paquete, b"\xff" * 6 + bytes.fromhex("020000000001") * 16)
        self.assertEqual(destino, ("192.0.2.255", 9))


if __name__ == "__main__":
    unittest.main()
