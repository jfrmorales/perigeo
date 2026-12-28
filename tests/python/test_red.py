import asyncio
import socket
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import base
from perigeo import serverinfo, wol

XML = """<?xml version="1.0" encoding="utf-8"?>
<root status_code="200"><hostname>pc-juegos</hostname><uniqueid>{uuid}</uniqueid>
<currentgame>{juego}</currentgame><state>SUNSHINE_SERVER_FREE</state></root>"""


class Falso(BaseHTTPRequestHandler):
    cuerpo = ""
    codigo = 200

    def do_GET(self):
        self.send_response(self.codigo if self.path == "/serverinfo" else 404)
        self.end_headers()
        self.wfile.write(self.cuerpo.encode())

    def log_message(self, *args):
        pass


class ServerInfo(unittest.TestCase):
    def setUp(self):
        Falso.cuerpo = XML.format(uuid=base.UUID, juego=7)
        Falso.codigo = 200
        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Falso)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.addCleanup(self.servidor.server_close)
        self.addCleanup(self.servidor.shutdown)
        self.equipo = base.equipo(
            addresses=[{"host": "127.0.0.1", "port": self.servidor.server_address[1]}])

    def consultar(self, equipo=None):
        return asyncio.run(serverinfo.consultar(equipo or self.equipo, espera=1))

    def test_partida_abierta(self):
        info = self.consultar()
        self.assertEqual((info["currentgame"], info["host"]), (7, "127.0.0.1"))

    def test_sin_partida(self):
        Falso.cuerpo = XML.format(uuid=base.UUID, juego=0)
        self.assertEqual(self.consultar()["currentgame"], 0)

    def test_otro_equipo_en_la_misma_direccion(self):
        Falso.cuerpo = XML.format(uuid="otro", juego=0)
        self.assertIsNone(self.consultar())

    def test_respuestas_malas(self):
        for cuerpo, codigo in (("basura", 200), ('<root status_code="401"/>', 200), ("", 500)):
            Falso.cuerpo, Falso.codigo = cuerpo, codigo
            self.assertIsNone(self.consultar())

    def test_apagado(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]
        self.assertIsNone(self.consultar(base.equipo(
            addresses=[{"host": "127.0.0.1", "port": puerto}])))
        self.assertIsNone(self.consultar(base.equipo(addresses=[])))


class PaqueteMagico(unittest.TestCase):
    def test_byte_a_byte(self):
        esperado = bytes([0xFF] * 6 + [0x02, 0x00, 0x11, 0x22, 0x33, 0xAB] * 16)
        for mac in ("02:00:11:22:33:ab", "02-00-11-22-33-AB", "0200112233ab"):
            self.assertEqual(wol.paquete_magico(mac), esperado)
        self.assertEqual(len(esperado), 102)

    def test_mac_no_valida(self):
        for mac in ("", "02:00", "zz:00:11:22:33:44", None):
            with self.assertRaises(ValueError):
                wol.paquete_magico(mac)

    def test_enviar(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind(("127.0.0.1", 0))
            s.settimeout(2)
            wol.enviar("02:00:00:00:00:01", "127.0.0.1", s.getsockname()[1], repeticiones=1)
            self.assertEqual(s.recv(200), wol.paquete_magico("02:00:00:00:00:01"))


if __name__ == "__main__":
    unittest.main()
