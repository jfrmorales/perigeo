# Plan de la 0.3.0

Que nadie necesite guiones propios para jugar fuera de casa: Perigeo abre y cierra la VPN (WireGuard o Tailscale) y
enciende el PC a través de otro equipo de la red. El método «Orden» y la orden al terminar siguen igual.

## Hechos comprobados (28/12/2026, SteamOS 3.9.5, Decky 4.0.0, NetworkManager 1.58)

- **Trampa**: el proceso del plugin corre en `plugin_loader.service`, fuera de la sesión del usuario, y polkit le
  niega `network-control`: `nmcli connection up` falla con «Not authorized to control networking» (código 4).
- Con `systemd-run --user --wait --pipe --quiet --collect nmcli …` sí puede, sin contraseña, y el código de salida se
  propaga. Probado desde SSH (que tampoco tiene permiso) con una conexión ficticia, **no** desde el plugin. Necesita
  `XDG_RUNTIME_DIR`, que `entorno_limpio` ya pone.
- Leer (`nmcli -t -f NAME,UUID,TYPE,ACTIVE connection show`) no necesita permiso. `-t` escapa `:` y `\` con `\`.
- `tailscale up` sin argumentos levanta la red sin cambiar ajustes; `tailscale down` la baja. `BackendState` de
  `tailscale status --json`: `NoState`, `InUseOtherUser`, `NeedsLogin`, `NeedsMachineAuth`, `Stopped`, `Starting`,
  `Running`. `up` espera sin límite por defecto: usar `--timeout`. Sin root exige haber hecho una vez
  `sudo tailscale set --operator=deck`. (De la documentación y el código de Tailscale; **no probado en una Deck**.)
- Un paquete Wake-on-LAN no atraviesa WireGuard ni Tailscale: de ahí el encendido a través de otro equipo.

## 1. VPN por equipo

Ajuste nuevo por equipo: `vpn: {"kind": "", "connection": "", "home": ""}`.

- `kind`: `""` (ninguna, por defecto), `"nm"` o `"tailscale"`.
- `connection`: UUID de la conexión de NetworkManager (solo `nm`). En los ajustes se elige de una lista (tipos
  `wireguard` y `vpn`) con su nombre; si la guardada ya no existe, se ve y se dice.
- `home`: `equipo:puerto` que solo responde por TCP estando en casa. Vacío: el equipo intermedio del apartado 2, si
  está configurado; si no, nada. Admite IPv6 entre corchetes. Si el valor no es válido, no se guarda.

`py_modules/perigeo/vpn.py`, con la ejecución de órdenes inyectable como en `power.py`:

- `listar()`, `activa(config)`, `abrir(config)` y `cerrar(config)`. Todo con límite de tiempo (30 s) y códigos de
  error propios: sin permiso, no existe, tiempo agotado, no instalada, sin sesión iniciada, falta `operator`.
- `nm`: leer con `nmcli` directo; subir y bajar con `systemd-run --user`, siempre por UUID validado.
- `tailscale`: buscar el binario en `PATH`, `/opt/tailscale/tailscale`, `/usr/bin`, `~/.local/bin`. Si pide iniciar
  sesión, **no** intentarlo: error que lo explique.
- **Solo se cierra lo que abrió Perigeo.** Se apunta en un fichero de la carpeta de ejecución del plugin (tipo, UUID
  y `boot_id`), para que sobreviva a una recarga. Si la VPN ya estaba activa, no se apunta. Si al mirar está cerrada
  o cambia el `boot_id`, se borra la marca. Bajar y volver a subir a mano por fuera con la marca puesta es
  indistinguible: documentarlo.
- Dos llamadas simultáneas no se pisan (`asyncio.Lock`).

### Estado y flujo

- Estado nuevo **`away`**, «Fuera de casa: VPN cerrada»: el PC no responde, hay VPN configurada, está cerrada y
  `home` no responde. Con `home` sin valor, también `away`, pero el texto no afirma que estés fuera («VPN cerrada»).
  Si `home` responde: es `off`, como hasta ahora, y **la VPN no se abre nunca** (en casa puede no funcionar).
  Que el sondeo del panel no se alargue: `home` y la VPN se miran a la vez que `serverinfo`.
- **Nada se conecta sin un gesto confirmado.** En `away`, el panel enseña «Conectar VPN» en lugar de «Encender».
  Elegir un juego pregunta «¿Conectar la VPN para jugar a X?»; al abrirse se mira de nuevo el PC y, si está apagado,
  sale la pregunta de encender de siempre. Tras conectar se espera hasta 15 s a que el PC responda antes de darlo por
  apagado.
- Con la VPN abierta por Perigeo, el panel enseña «Desconectar VPN» (desactivado con sesión u operación en marcha).
- Se cierra sola, si la abrió Perigeo: (a) al terminar la sesión, después de la pregunta, del apagado y de la orden al
  terminar; (b) al completarse un apagado desde el menú sin sesión abierta; (c) si se cancela o falla un lanzamiento
  que la había abierto. No se cierra con otra sesión nuestra, un lanzamiento o un encendido en marcha: las mismas
  reglas que `finish` en `flow.ts`. Tras «Conectar VPN» a mano se queda abierta hasta (a), (b) o el botón.
- Un apagado se da por hecho cuando el PC deja de responder: la VPN no puede cerrarse antes, ni una VPN caída
  contarse como apagado. Si al dejar de responder la VPN configurada se ha caído, error en vez de éxito.
- `_unload` no cierra la VPN (actualizar el plugin no debe cortar nada); la marca permite cerrarla después.

## 2. Encender a través de otro equipo

Método de encendido nuevo, `"relay"`: Perigeo entra por SSH en un equipo siempre encendido y este manda el paquete.

- Campos en `power_on`: `user`, `address` (obligatoria), `ssh_port` (22), `key`, `remote_command` (por defecto
  `wakeonlan {mac}`). `port` sigue siendo el UDP de Wake-on-LAN. Reutiliza `argumentos_ssh`.
- `{mac}` se sustituye por la MAC validada y normalizada (`aa:bb:…`), nunca por texto libre. Con una clave limitada la
  orden remota se ignora y manda la del servidor.
- Se repite cada 30 s hasta que el PC responda, con el límite de Wake-on-LAN (3 min). Si la **primera** ejecución
  falla, error inmediato con la última línea; los fallos posteriores no cortan la espera.
- `docs/ejemplos/perigeo-wol`: guion para el equipo intermedio, solo Python estándar, con la MAC fija dentro (sin leer
  argumentos ni `SSH_ORIGINAL_COMMAND`), más la línea de `authorized_keys` con `command="…",restrict`. Con prueba.

## 3. Ajustes

- Sección «VPN» en la página del equipo: tipo, conexión (lista) y dirección de casa, y un botón «Probar» que **solo
  mira** (¿existe?, ¿permiso?, ¿está activa?, ¿responde `home`?) y no conecta nada.
- Método «A través de otro equipo (SSH)» en Encendido.
- Un fichero de la 0.2.0 se carga sin perder nada y sin cambiar de comportamiento (prueba). No se toca `version`.

## 4. Pruebas

- Python: `vpn.py` con ejecutor falso (nombres con `:`, permiso denegado, sin sesión de Tailscale, ya activa = no se
  marca, marca tras recarga y tras reinicio, simultáneas), estados con y sin `home`, relé (sustitución de la MAC, MAC
  mala, primera ejecución fallida, repetición), apagado con la VPN caída, ajustes.
- Web, en `flow`: preguntas en `away`, encadenar conectar → encender → lanzar, cancelar en cada paso, cuándo se cierra
  y cuándo no, y el orden respecto al apagado y a la orden al terminar.

## 5. Documentación

- README y README.en (fuera de casa sin guiones), CONFIGURACION y CONFIGURATION.en con recetas de **WireGuard**
  (importar en NetworkManager, permisos, dirección de casa) y **Tailscale** (instalación aparte, `operator`, añadir la
  dirección de Tailscale del PC en Moonlight, o un *subnet router*), y del equipo intermedio.
- Límite conocido: en una red ajena con las mismas direcciones que la de casa, `home` puede responder y dar un falso
  «en casa»; recomendar un puerto poco común.
- ARQUITECTURA, SECURITY (qué puede hacer la clave limitada, qué se ejecuta), HALLAZGOS (la trampa de polkit), HISTORY
  y CHANGELOG (0.3.0 — sin publicar). Corregir los ejemplos de CONFIGURACION que hacen `nmcli connection up` a secas:
  **fallan** lanzados desde Perigeo. Tailscale y lo demás no visto en una Deck, marcado como sin comprobar.
- Textos en los dos idiomas. `package.json` a 0.3.0.

## Hecho cuando

`make check` y `make build` pasan, sale `dist/perigeo-0.3.0.zip` y no hay datos personales en el repositorio.
