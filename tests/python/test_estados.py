import asyncio
import unittest

import base
from perigeo import power, settings

ENCENDIDO = {"host": "192.0.2.10", "port": 47989, "currentgame": 0, "uuid": base.UUID, "state": ""}
RAPIDO = {"wol": 0.3, "tras_orden": 0.3, "reenvio_wol": 0.05, "apagado": 0.3, "sondeo": 0.01}


class Derivar(unittest.TestCase):
    def estado(self, info, operacion=None):
        return power.derivar_estado(info, operacion, base.equipo()["apps"])

    def test_estados(self):
        encendiendo = {"kind": "on", "done": False}
        apagando = {"kind": "off", "done": False}
        jugando = {**ENCENDIDO, "currentgame": 7}
        self.assertEqual(self.estado(None)["state"], "off")
        self.assertEqual(self.estado(ENCENDIDO)["state"], "ready")
        self.assertEqual(self.estado(None, encendiendo)["state"], "booting")
        self.assertEqual(self.estado(ENCENDIDO, encendiendo)["state"], "ready")
        self.assertEqual(self.estado(ENCENDIDO, apagando)["state"], "powering_off")
        self.assertEqual(self.estado(None, {"kind": "on", "done": True})["state"], "off")
        self.assertEqual(self.estado(jugando)["game"], "Juego de ejemplo")
        self.assertEqual(self.estado({**ENCENDIDO, "currentgame": 99})["game"], "")


class Operaciones(unittest.TestCase):
    """Un equipo falso: `self.encendido` es lo que responde serverinfo."""

    def setUp(self):
        self.encendido = False
        self.paquetes = []
        self.ordenes = []
        self.resultado = {"ok": True, "code": 0, "last": "hecho", "timed_out": False}
        self.efecto = lambda: None

    def controlador(self):
        async def consultar(equipo):
            return ENCENDIDO if self.encendido else None

        async def ejecutar(argv, home, progreso=None, espera=None):
            self.ordenes.append(argv)
            progreso("trabajando")
            self.efecto()
            return self.resultado

        def enviar(mac, difusion, puerto):
            self.paquetes.append((mac, difusion, puerto))
            self.efecto()

        return power.Controlador("/casa", consultar, ejecutar, enviar, RAPIDO)

    def llevar(self, clase, config=None, equipo=None):
        equipo = equipo or base.equipo()

        async def guion():
            c = self.controlador()
            c.iniciar(clase, equipo, settings.normalizar_equipo(config))
            await c.esperar(equipo["uuid"])
            return (await c.estado(equipo))

        return asyncio.run(guion())

    def encender(self):
        self.encendido = True

    def apagar(self):
        self.encendido = False

    def test_wol(self):
        self.efecto = self.encender
        estado = self.llevar("on")
        self.assertTrue(estado["operation"]["ok"])
        self.assertEqual(estado["state"], "ready")
        self.assertEqual(self.paquetes, [("02:00:00:00:00:01", "255.255.255.255", 9)])

    def test_wol_con_otra_mac(self):
        self.efecto = self.encender
        self.llevar("on", {"power_on": {"mac": "02:00:00:00:00:09", "broadcast": "192.0.2.255"}})
        self.assertEqual(self.paquetes[0][:2], ("02:00:00:00:00:09", "192.0.2.255"))

    def test_wol_reenvia_y_se_rinde(self):
        operacion = self.llevar("on")["operation"]
        self.assertEqual((operacion["ok"], operacion["code"]), (False, "no_responde"))
        self.assertGreater(len(self.paquetes), 1)

    def test_sin_mac(self):
        self.assertEqual(self.llevar("on", equipo=base.equipo(mac=""))["operation"]["code"],
                         "sin_mac")

    def test_ya_encendido_no_envia_nada(self):
        self.encendido = True
        self.assertTrue(self.llevar("on")["operation"]["ok"])
        self.assertEqual((self.paquetes, self.ordenes), ([], []))

    def test_orden(self):
        self.efecto = self.encender
        config = {"power_on": {"method": "orden", "command": ["encender"]}}
        self.assertTrue(self.llevar("on", config)["operation"]["ok"])
        self.assertEqual(self.ordenes, [["encender"]])

    def test_orden_que_falla(self):
        self.resultado = {"ok": False, "code": 1, "last": "sin VPN", "timed_out": False}
        config = {"power_on": {"method": "orden", "command": ["encender"]}}
        operacion = self.llevar("on", config)["operation"]
        self.assertEqual((operacion["code"], operacion["detail"]), ("orden_fallo", "sin VPN"))

    def test_orden_sin_configurar(self):
        operacion = self.llevar("on", {"power_on": {"method": "orden"}})["operation"]
        self.assertEqual(operacion["code"], "sin_orden")

    def test_apagar_por_ssh(self):
        self.encendido = True
        self.efecto = self.apagar
        estado = self.llevar("off", {"power_off": {"user": "jugador", "key": "~/.ssh/apagar"}})
        self.assertTrue(estado["operation"]["ok"])
        self.assertEqual(estado["state"], "off")
        argv = self.ordenes[0]
        self.assertEqual(argv[0], "ssh")
        self.assertIn("~/.ssh/apagar", argv)
        self.assertEqual(argv[-2:], ["jugador@192.0.2.10", settings.ORDEN_REMOTA])

    def test_ssh_cortado_pero_apagado(self):
        self.encendido = True
        self.efecto = self.apagar
        self.resultado = {"ok": False, "code": 255, "last": "closed", "timed_out": False}
        self.assertTrue(self.llevar("off", {"power_off": {"user": "u"}})["operation"]["ok"])

    def test_ssh_falla_y_sigue_encendido(self):
        self.encendido = True
        self.resultado = {"ok": False, "code": 255, "last": "denied", "timed_out": False}
        operacion = self.llevar("off", {"power_off": {"user": "u"}})["operation"]
        self.assertEqual((operacion["ok"], operacion["detail"]), (False, "denied"))

    def test_sigue_encendido(self):
        self.encendido = True
        operacion = self.llevar("off", {"power_off": {"user": "u"}})["operation"]
        self.assertEqual(operacion["code"], "sigue_encendido")

    def test_ssh_sin_usuario_o_inalcanzable(self):
        self.assertEqual(self.llevar("off")["operation"]["code"], "inalcanzable")
        self.encendido = True
        self.assertEqual(self.llevar("off")["operation"]["code"], "ssh_sin_usuario")

    def test_destino_que_parece_una_opcion(self):
        with self.assertRaises(power.Fallo):
            power.argumentos_ssh({**settings.equipo_por_defecto()["power_off"],
                                  "user": "-oProxyCommand=x"}, "192.0.2.10")

    def test_apagar_con_orden_aunque_no_responda(self):
        config = {"power_off": {"method": "orden", "command": ["apagar"]}}
        self.assertTrue(self.llevar("off", config)["operation"]["ok"])
        self.assertEqual(self.ordenes, [["apagar"]])

    def test_una_operacion_a_la_vez_y_cancelar(self):
        async def guion():
            c = self.controlador()
            c.tiempos["wol"] = 60
            config = settings.equipo_por_defecto()
            c.iniciar("on", base.equipo(), config)
            self.assertEqual(c.iniciar("on", base.equipo(), config)["kind"], "on")
            with self.assertRaises(power.Fallo):
                c.iniciar("off", base.equipo(), config)
            self.assertEqual((await c.estado(base.equipo()))["state"], "booting")
            c.cancelar(base.UUID)
            await c.cerrar()
            return await c.estado(base.equipo())

        estado = asyncio.run(guion())
        self.assertEqual((estado["state"], estado["operation"]["code"]), ("off", "cancelado"))


class AlTerminar(unittest.TestCase):
    def correr(self, argv, espera=60):
        async def guion():
            c = power.Controlador(base.RAIZ, tiempos={"al_terminar": espera})
            return await c.al_terminar(argv), c.ocupado()

        return asyncio.run(guion())

    def test_vacia(self):
        self.assertEqual(self.correr([]), ({"ok": True, "code": "", "detail": ""}, False))

    def test_bien(self):
        resultado, ocupado = self.correr(["true"])
        self.assertTrue(resultado["ok"])
        self.assertFalse(ocupado)

    def test_falla(self):
        resultado, _ = self.correr(["sh", "-c", "echo sin red; exit 3"])
        self.assertEqual(resultado, {"ok": False, "code": "orden_fallo", "detail": "sin red"})

    def test_tarda(self):
        resultado, _ = self.correr(["sleep", "5"], espera=0.1)
        self.assertEqual(resultado["code"], "orden_tiempo")

    def test_cerrar_la_mata(self):
        async def guion():
            c = power.Controlador(base.RAIZ)
            tarea = asyncio.ensure_future(c.al_terminar(["sleep", "30"]))
            await asyncio.sleep(0.1)
            self.assertTrue(c.ocupado())
            await asyncio.wait_for(c.cerrar(), 5)
            return await tarea

        self.assertEqual(asyncio.run(guion())["code"], "cancelado")


if __name__ == "__main__":
    unittest.main()
