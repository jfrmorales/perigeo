# Trampas de Steam, Decky y Moonlight

Lo marcado **(sin comprobar)** viene de leer código o tipos, no de una Deck. Comprobarlo y quitar la marca.

## Decky

- El backend se ejecuta con el Python empaquetado en Decky (PyInstaller): solo están los módulos que su
  empaquetado incluye. No hay paquete `xml`. `tests/python/test_plugin.py` limita las importaciones a una lista;
  **(sin comprobar)** que todas las de la lista estén en la Deck.
- Decky mete su `LD_LIBRARY_PATH` en el entorno y Steam su `LD_PRELOAD`; los procesos hijos se lanzan sin ellos
  (`perigeo/commands.py`).
- Sin el flag `root` en `plugin.json`, el backend corre como el usuario de la Deck.
- `@decky/ui` no se empaqueta: lo pone Decky (`DFL`). La versión de `package.json` es la del cargador 4.0.

- El instalador (código de Decky 4.0.0; comprobado en una Deck):
  `window.DeckyBackend.callable("utilities/install_plugin")(artifact, nombre, versión, huella, 2)` abre la
  confirmación de Decky; `2` es actualizar. Es interno de Decky, no de `@decky/api`: puede desaparecer.
- **Trampa**: Decky desinstala la versión vieja *antes* de comprobar la huella. Con una huella mala el plugin
  desaparece: nunca se llama sin una huella bien formada, ni se inventa.
- Al instalar desde una URL, Decky manda a su tienda el nombre y la versión.
- `fetch` a `api.github.com` funciona desde la interfaz de Steam. **(sin comprobar)**
  `Navigation.NavigateToExternalWeb`.

## VPN

- **Trampa de polkit** (comprobado el 28/12/2026, SteamOS 3.9.5, NetworkManager 1.58): el plugin corre en
  `plugin_loader.service`, fuera de la sesión, y `nmcli connection up` falla con «Not authorized to control
  networking» (código 4). Con `systemd-run --user --wait --pipe --quiet --collect nmcli …` sí puede, sin contraseña.
  Probado desde SSH con una conexión ficticia; **(sin comprobar)** desde el plugin.
- Leer (`nmcli -t … connection show`) no necesita permiso. `-t` escapa `:` y `\` con `\`. Se fuerza `LC_ALL=C`
  para que no traduzca `yes`.
- **(sin comprobar)** Tailscale entero: rutas del binario, `status --json` (`BackendState`), `up --timeout`, el
  mensaje sin `operator` y que `down` no pida nada.
- Wake-on-LAN no atraviesa WireGuard ni Tailscale.
- Un túnel WireGuard sin contacto sigue figurando activo: Perigeo no distingue eso de un PC apagado.

## Steam (comprobado en una Deck con SteamOS 3.9.5, salvo lo marcado)

- En modo juego gamescope solo pone delante lo que lanza Steam: Moonlight se lanza desde un acceso oculto.
- `SteamClient.Apps.AddShortcut` puede ignorar el nombre; se fija después con `SetShortcutName`.
- El acceso tarda un momento en aparecer en `appStore`; se espera antes de usarlo.
- `RunGame` recibe el `gameid` en texto, no el `appid`; el origen 100 es «desde la biblioteca».
- Las variables del guion van en las opciones de lanzamiento delante de `%command%`.
- Se da por hecho que `unAppID` de las notificaciones de vida coincide con el `appid` del acceso.
- El foco inicial de la pregunta se pide con `preferredFocus` en «Cancelar».
- SDL abre el teclado en pantalla al crear la ventana bajo Steam: `SDL_ENABLE_SCREEN_KEYBOARD=0` (observado por
  Moonrise).

## Moonlight y GameStream

- `Moonlight.conf` es un INI de QSettings. Dentro de `[hosts]` las claves son `1\uuid=…`. La MAC son 6 bytes en
  `@ByteArray(…)` con escapes `\xHH`. **Nunca se escribe.**
- La lista de juegos del fichero es la última que vio Moonlight.
- `/serverinfo` se pide por HTTP, sin certificado. **(sin comprobar)** Sunshine podría anunciar ahí
  `currentgame` 0 aunque haya partida; se vería «listo». La solución sería pedirlo por HTTPS con el certificado de
  Moonlight.
- Responder a `serverinfo` es la señal de «listo»: que el equipo responda a ping no basta.
