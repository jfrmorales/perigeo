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

Para la VPN no hace falta un guion: ver [VPN](#vpn). Ejemplo: levantar una VPN y pedir el encendido a un panel web. La contraseña va en un fichero aparte con permisos
`600`, nunca en los ajustes ni en la orden.

```bash
#!/bin/sh
# ~/bin/encender-pc.sh
set -eu
echo "Abriendo la VPN"
systemd-run --user --wait --pipe --quiet --collect nmcli connection up mi-vpn >/dev/null
echo "Pidiendo el encendido"
curl -fsS -m 15 --netrc-file "$HOME/.config/perigeo/panel.netrc" -X POST http://192.0.2.5/encender
echo "Petición enviada"
```

Con **Home Assistant**, lo mismo con su API y un testigo leído de un fichero:
`curl -fsS -H @"$HOME/.config/perigeo/ha-cabecera" -d '{"entity_id":"button.pc_juegos"}' http://192.0.2.5:8123/api/services/button/press`.

**Ojo con `nmcli`**: lanzado desde Perigeo, `nmcli connection up` a secas falla con «Not authorized to control
networking», porque el plugin corre fuera de tu sesión. Hay que anteponer `systemd-run --user --wait --pipe --quiet
--collect`, como en el ejemplo.

## Encender a través de otro equipo

Un paquete Wake-on-LAN no sale de tu red ni atraviesa WireGuard o Tailscale. Si tienes un equipo siempre encendido
en casa (una Raspberry Pi, un NAS, un servidor), Perigeo puede entrar en él por SSH para que envíe el paquete.

| Ajuste | Ejemplo | Por defecto |
|---|---|---|
| Usuario | `jugador` | obligatorio |
| Dirección del equipo intermedio | `192.0.2.5` | obligatoria |
| Puerto SSH | `22` | `22` |
| Ruta de la clave privada | `~/.ssh/perigeo_encender` | la de SSH |
| Orden remota | `wakeonlan {mac}` | `wakeonlan {mac}` |

`{mac}` se sustituye por la MAC del PC (la de los ajustes o la de Moonlight). La orden se repite cada 30 s hasta que
el PC responde o pasan 3 minutos. Si falla la primera vez, se avisa enseguida.

Lo recomendable es una clave que solo sirva para eso, con [el guion de ejemplo](ejemplos/perigeo-wol), que lleva la
MAC fija y no lee argumentos (solo necesita Python 3 en el equipo intermedio):

1. En la Deck: `ssh-keygen -t ed25519 -f ~/.ssh/perigeo_encender -N ''`
2. En el equipo intermedio: copia `perigeo-wol` a `~/bin/`, pon tu MAC y la difusión de tu red, y `chmod +x`.
3. En su `~/.ssh/authorized_keys`:

   ```
   command="/home/jugador/bin/perigeo-wol",restrict ssh-ed25519 AAAA... perigeo
   ```

Con la clave así, la orden remota de los ajustes se ignora.

## VPN

Para jugar fuera de casa. En los ajustes del equipo, sección **VPN**: tipo, conexión y dirección de casa. **Probar**
solo mira (si existe, si hay permiso, si está conectada y si responde casa); no conecta nada.

Cómo se comporta:

- Si la **dirección de casa** responde, estás en casa y la VPN no se abre.
- Si el PC no responde, la VPN está cerrada y casa no responde, el panel dice «Fuera de casa: VPN cerrada» y ofrece
  **Conectar VPN**. Al elegir un juego pregunta antes de conectarla. Nada se conecta sin confirmar.
- Perigeo **solo cierra la VPN que abrió él**: al terminar la sesión (después del apagado y de la orden al terminar),
  al apagar desde el menú o si cancelas o falla el lanzamiento. Si la conectaste con el botón, se queda hasta
  entonces o hasta **Desconectar VPN**. Si ya estaba conectada, no la toca.
- Si la bajas y la vuelves a subir por fuera mientras Perigeo la tiene apuntada como suya, no puede distinguirlo y
  la cerrará.
- Actualizar o recargar el plugin no la cierra.

### Dirección de casa

`equipo:puerto` (con IPv6, `[dirección]:puerto`) de algo que acepte conexiones TCP **solo estando en casa**: la
página del router, el equipo intermedio… Vacía, se usa el equipo intermedio si lo tienes configurado; si no, no se
puede saber dónde estás y el panel solo dice «VPN cerrada».

**Límite conocido**: en una red ajena con las mismas direcciones que la tuya, otro equipo puede contestar en esa
dirección y Perigeo creerá que estás en casa. Elige un puerto poco común.

### WireGuard

1. En modo escritorio, importa el fichero de tu VPN en NetworkManager y evita que se conecte sola:

   ```bash
   sudo nmcli connection import type wireguard file mi-vpn.conf
   ```

   ```bash
   sudo nmcli connection modify mi-vpn connection.autoconnect no
   ```

2. En Perigeo: tipo «WireGuard u otra», elige la conexión y pon la dirección de casa. No hace falta contraseña: la
   sube tu usuario. **Probar** debe decir «con permiso».

Sirve igual para otras VPN de NetworkManager (OpenVPN…) que no pidan contraseña al conectar.

### Tailscale

**Sin comprobar en una Deck.**

1. Instala Tailscale (es aparte: no viene en SteamOS) e inicia sesión desde el modo escritorio.
2. Permite que tu usuario lo maneje, una sola vez:

   ```bash
   sudo tailscale set --operator=deck
   ```

3. Para llegar al PC: instala Tailscale también en él y **añade su dirección de Tailscale en Moonlight** (Perigeo
   prueba las direcciones que Moonlight tenga), o configura en casa un *subnet router*.
4. En Perigeo: tipo «Tailscale» y la dirección de casa.

Perigeo solo hace `tailscale up` y `tailscale down`; no inicia sesión ni cambia ajustes.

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
systemd-run --user --wait --pipe --quiet --collect nmcli connection up mi-vpn >/dev/null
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
`systemd-run --user --wait --pipe --quiet --collect nmcli connection down mi-vpn`.

```bash
#!/bin/sh
# ~/bin/cerrar-vpn.sh
systemd-run --user --wait --pipe --quiet --collect nmcli connection down mi-vpn >/dev/null 2>&1 || true
echo "VPN cerrada"
```
