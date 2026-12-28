# Arquitectura

```
Interfaz (TypeScript, dentro de Steam)          Backend (Python, sin root)
  components/Panel          menú «···»            main.py          métodos RPC
  components/SettingsPage   /perigeo/settings       perigeo/moonlight    lee Moonlight.conf
  components/ConfirmDialog  preguntas               perigeo/serverinfo   GET /serverinfo
  lib/flow       qué pasa al lanzar y al salir      perigeo/power        operaciones y estados
  lib/steam      une flow con Steam y Decky  <-->   perigeo/commands     órdenes sin shell
  lib/shortcut   acceso oculto de Steam             perigeo/wol          paquete mágico
  lib/session    sesión abierta, sobrevive a recargas
  lib/update     versión nueva                     perigeo/settings     ajustes en JSON
  lib/updater    une update con Decky
                                                    perigeo/vpn          NetworkManager y Tailscale
  lib/{i18n,args,gate,base64}  lógica pura
                                                    perigeo/launcher     guion de Moonlight
```

`lib/flow`, `lib/session`, `lib/update`, `lib/i18n`, `lib/args`, `lib/gate` y `lib/base64` no importan Steam ni React: son lo que se prueba.

## Estados

| Estado | Cuándo |
|---|---|
| `away` | No responde, hay VPN configurada y cerrada, y casa no responde (o no hay dirección de casa) |
| `off` | No responde y no hay encendido en curso |
| `booting` | No responde y hay un encendido en curso |
| `ready` | Responde, `currentgame` = 0 |
| `playing` | Responde, `currentgame` ≠ 0 (el nombre sale de la lista de Moonlight) |
| `powering_off` | Hay un apagado en curso |

El backend guarda una operación por equipo (`{kind, done, ok, code, detail}`), así que sigue aunque se cierre el
menú. La interfaz la consulta. Los errores viajan como códigos que `lib/i18n` traduce.

## Lanzar

1. `flow.play` reserva el lanzamiento (dos toques no hacen dos preguntas) y consulta el estado.
2. Si no responde, pregunta; solo con un «sí» llama a `power_on`. Si ya arrancaba, espera sin preguntar.
3. Cuando responde, si mientras tanto has abierto otro juego, solo avisa.
4. `shortcut.launchShortcut` prepara el acceso oculto (nombre y `PERIGEO_HOST`/`PERIGEO_APP` en base64) y llama a
   `RunGame`. El guion hace `exec` de `moonlight stream <equipo> <aplicación>`.
5. Al cerrarse el acceso (`RegisterForAppLifetimeNotifications`), `flow.afterSession` pregunta si apagar y,
   después, llama a `run_after_session` (la orden «al terminar», aparte de las operaciones). El equipo de la sesión
   está en los ajustes (`session`), por si el plugin se recarga mientras juegas.

Resolución, bitrate y HDR son los de Moonlight.

## Versiones nuevas

Al abrir el panel, `lib/update.checkForUpdate` pide `releases/latest` a GitHub como mucho cada 24 h y guarda la
fecha y lo hallado en los ajustes (`check_updates`, `update_checked_at`, `update_found`). La versión instalada sale
de `package.json` al compilar. «Actualizar» llama al instalador interno de Decky (ver [HALLAZGOS](HALLAZGOS.md)).

## VPN

`perigeo/vpn` lee con `nmcli` y sube o baja en la sesión del usuario (`systemd-run --user`), o usa `tailscale`. Las
que abre se apuntan en `vpn.json`, en la carpeta de datos del plugin, con el `boot_id`. `lib/flow` decide cuándo se
abre (solo tras confirmar) y cuándo se cierra (fin de sesión, apagado, lanzamiento cancelado o fallido), y el backend
se niega a abrirla si casa responde. `power` no da por apagado un PC si lo que se ha caído es la VPN.
