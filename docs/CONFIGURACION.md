# Configuración

***Español** · [English](CONFIGURATION.en.md)*

Todos los datos son de ejemplo: un PC llamado `pc-juegos` en `192.0.2.10`.

Los ajustes se guardan en `~/homebrew/settings/Perigeo/settings.json`. No contienen secretos: la clave SSH se
referencia por su ruta. Si el fichero se estropea, se aparta como `settings.json.roto` y se empieza de cero.

## Los equipos

Salen de Moonlight (`Moonlight.conf`, Flatpak o nativo): nombre, direcciones, puerto, MAC y lista de juegos. Para
añadir uno, emparéjalo en Moonlight. Las direcciones se prueban a la vez y vale la primera (manual, local, remota)
que responda con el identificador del equipo.

El nombre es el que anuncia el servidor (Moonshine, por ejemplo, se anuncia así). En los ajustes puedes poner otro,
útil si tienes varios PC que se llaman igual. Solo cambia cómo se ve en Perigeo: Moonlight no se toca.

## Encender con Wake-on-LAN

| Ajuste | Ejemplo | Por defecto |
|---|---|---|
| MAC | `02:00:00:00:00:01` | vacía: la de Moonlight |
| Dirección de difusión | `192.0.2.255` | `255.255.255.255` |
| Puerto UDP | `9` | `9` |

El paquete se reenvía cada 15 s hasta que el PC responde o pasan 3 minutos. El PC necesita Wake-on-LAN activado en
la BIOS y en el sistema operativo.

## Encender con una orden

La orden es un programa con sus argumentos, escrita en una línea (`~/bin/encender-pc.sh --rapido`):

- Se ejecuta **sin shell**: no hay variables, tuberías ni `&&`. Para eso, un guion.
- Las comillas agrupan; `~/` al principio de un argumento es la carpeta del usuario de la Deck.
- Código de salida 0 es éxito. La última línea que escriba se enseña como progreso.
- Tiene 5 minutos. Después, Perigeo espera hasta 90 s a que responda GameStream.
- Se ejecuta como el usuario de la Deck, sin `sudo`, sin el entorno de Steam (`LD_PRELOAD`, `LD_LIBRARY_PATH`).
- El guion necesita permiso de ejecución (`chmod +x`).

Ejemplo: levantar una VPN y pedir el encendido a un panel web. La contraseña va en un fichero aparte con permisos
`600`, nunca en los ajustes ni en la orden.

```bash
#!/bin/sh
# ~/bin/encender-pc.sh
set -eu
echo "Abriendo la VPN"
nmcli connection up mi-vpn >/dev/null
echo "Pidiendo el encendido"
curl -fsS -m 15 --netrc-file "$HOME/.config/perigeo/panel.netrc" -X POST http://192.0.2.5/encender
echo "Petición enviada"
```

Con **Home Assistant**, lo mismo con su API y un testigo leído de un fichero:
`curl -fsS -H @"$HOME/.config/perigeo/ha-cabecera" -d '{"entity_id":"button.pc_juegos"}' http://192.0.2.5:8123/api/services/button/press`.

Si la VPN solo hace falta para jugar, ciérrala con la [orden al terminar](#orden-al-terminar). Sin la VPN
levantada el PC figura como «apagado o inalcanzable», y al lanzar un juego se te preguntará antes de ejecutar nada.

## Apagar por SSH

1. En una terminal de la Deck, crea una clave sin contraseña y solo para esto:

   ```bash
   ssh-keygen -t ed25519 -f ~/.ssh/perigeo_apagar -N ''
   ```

2. En el PC (Linux), permite al usuario apagar sin contraseña. En `/etc/sudoers.d/perigeo`, con `visudo`:

   ```
   jugador ALL=(root) NOPASSWD: /usr/bin/systemctl poweroff
   ```

3. En `~/.ssh/authorized_keys` del PC, limita la clave a esa única orden:

   ```
   command="sudo -n /usr/bin/systemctl poweroff",restrict ssh-ed25519 AAAA... perigeo
   ```

4. En Perigeo: usuario `jugador`, clave `~/.ssh/perigeo_apagar`. Dirección vacía (la que responda), puerto 22.

La primera conexión acepta la huella del PC; si después cambia, SSH se niega y el apagado falla. La orden remota por
defecto es `sudo -n systemctl poweroff`; con la clave restringida del paso 3 se ignora y manda la del PC. En un PC
con Windows y OpenSSH puede ser `shutdown /s /t 0` (no probado).

Perigeo da el apagado por hecho cuando el PC deja de responder (espera 60 s), aunque SSH se corte antes de terminar.

## Apagar con una orden

Mismas reglas que la de encendido. Se ejecuta aunque el PC no responda, por si tiene que abrir antes una VPN. Se da
por buena si sale con 0 y el PC deja de responder.

```bash
#!/bin/sh
# ~/bin/apagar-pc.sh
set -eu
nmcli connection up mi-vpn >/dev/null
ssh -i "$HOME/.ssh/perigeo_apagar" -o BatchMode=yes jugador@192.0.2.10 || true
echo "Orden de apagado enviada"
```

No cierres la VPN en este guion: Perigeo vería el PC inalcanzable antes de que se apague y lo daría por apagado. Para
eso está la orden al terminar.

## Preguntar si apagar al terminar

Activado por defecto. Solo pregunta cuando se cierra la sesión que abrió Perigeo y el PC responde. Sin respuesta, se
queda encendido.

## Orden al terminar

Opcional, por equipo (**Al terminar** en sus ajustes); vacía, no hace nada. Se ejecuta cuando se cierra la sesión
que abrió Perigeo, después de la pregunta y, si apagas, después del apagado. También con la pregunta desactivada o si
el PC no responde. Mismas reglas que las demás órdenes, con **60 segundos** de límite. Si falla, sale un aviso con su
última línea.

No se ejecuta si entretanto has abierto otra sesión con Perigeo, hay un lanzamiento esperando o el PC se está
encendiendo. Tampoco cubre lo que no pasa por esa sesión: un apagado desde el menú sin haber jugado, o una sesión
que termina con la Deck apagada o Decky reiniciado.

Ejemplo, para cerrar la VPN que abrió la orden de encendido: `~/bin/cerrar-vpn.sh`, o directamente
`nmcli connection down mi-vpn`.

```bash
#!/bin/sh
# ~/bin/cerrar-vpn.sh
nmcli connection down mi-vpn >/dev/null 2>&1 || true
echo "VPN cerrada"
```
