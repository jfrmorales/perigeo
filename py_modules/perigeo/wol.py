"""Paquete mágico de Wake-on-LAN."""

import re
import socket

DIFUSION = "255.255.255.255"
PUERTO = 9


def mac_a_bytes(mac):
    limpia = re.sub(r"[:\-.\s]", "", mac or "")
    if not re.fullmatch(r"[0-9a-fA-F]{12}", limpia):
        raise ValueError("MAC no válida")
    return bytes.fromhex(limpia)


def paquete_magico(mac):
    return b"\xff" * 6 + mac_a_bytes(mac) * 16


def enviar(mac, difusion=DIFUSION, puerto=PUERTO, repeticiones=3):
    paquete = paquete_magico(mac)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(repeticiones):
            s.sendto(paquete, (difusion, puerto))
