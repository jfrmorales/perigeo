# Plan de la 0.2.0

Dos cosas: avisar de versiones nuevas con un botón para instalarlas, y una orden opcional al terminar de jugar.
Lo demás no cambia.

## 1. Aviso de versión y botón «Actualizar»

### Hechos comprobados (28/12/2026, Decky 4.0.0)

- Decky solo busca actualizaciones en su tienda configurada; lo instalado desde ZIP no se actualiza.
- `GET https://api.github.com/repos/jfrmorales/perigeo/releases/latest` permite CORS (`*`), no necesita clave (límite
  de 60 por hora e IP) y da `tag_name`, `html_url` y, por fichero, `name`, `browser_download_url` y `digest`
  (`sha256:…`). `latest` ya excluye borradores y versiones preliminares.
- `window.DeckyBackend.callable("utilities/install_plugin")(artifact, name, version, hash, installType)` abre la
  **confirmación propia de Decky**; no instala hasta que se acepta. `hash` es SHA-256 en hexadecimal, sin prefijo.
  `UPDATE` = 2. Es interno de Decky, no parte de `@decky/api`: puede desaparecer.
- **Trampa**: Decky desinstala la versión vieja *antes* de comprobar la huella. Con una huella mala el plugin
  desaparece. Por eso solo se ofrece el botón con una huella bien formada, y nunca se inventa ni se omite.
- Al instalar desde una URL, Decky manda a su tienda el nombre y la versión (contador). Hay que documentarlo.

### Diseño

- `src/lib/update.ts`: lógica pura, sin Steam ni React; `fetch`, reloj y preferencias entran como dependencias.
  - `parseRelease(json)`: devuelve `{version, url, artifact, hash}` o `null`. Exige: etiqueta `vX.Y.Z` estricta; un
    fichero llamado exactamente `perigeo-X.Y.Z.zip`; `artifact` que empiece por
    `https://github.com/jfrmorales/perigeo/releases/download/`; `digest` con `sha256:` y 64 hexadecimales. Si faltan
    solo el fichero o la huella, `artifact` y `hash` son `null` y se avisa sin botón de instalar.
  - `isNewer(a, b)`: compara por números (0.10.0 > 0.9.0).
  - `checkForUpdate`: como mucho **una petición cada 24 h**, también si falla. Guarda la fecha y la última versión
    encontrada para seguir avisando sin volver a pedir. Límite de 10 s. Un fallo solo va a la consola: nunca un aviso.
    Una fecha guardada en el futuro (reloj cambiado) cuenta como caducada.
- Se comprueba al abrir el panel, no al cargar el plugin ni con temporizador.
- La versión instalada sale de `package.json` al compilar; que no se pueda desincronizar.
- **Panel**: si hay versión nueva, una sección arriba del todo: «Perigeo X.Y.Z disponible», botón «Actualizar» y
  botón «Ver novedades» (`Navigation.NavigateToExternalWeb`, o lo que exista en `@decky/ui`). Si no hay, nada.
- **«Actualizar»**: desactivado mientras haya una operación, un lanzamiento esperando o una sesión nuestra abierta
  (actualizar descarga el plugin y las cortaría). Si `DeckyBackend` no existe o falla, aviso con la dirección de la
  versión para instalarla a mano.
- **Ajuste** «Avisar de versiones nuevas», activado por defecto. Desactivado no se hace **ninguna** petición. Es
  global, no por equipo: va en su propia página «General» de los ajustes.

### Ajustes guardados

Preferencias globales nuevas en `settings.json`: `check_updates` (booleano, `true`), `update_checked_at` (número,
segundos) y `update_found` (objeto o `null`). Validadas en `fijar_preferencia` y al cargar, como las demás. Un
fichero de la 0.1.0 debe cargarse sin perder nada (prueba con uno de ejemplo). No se toca `version`.

## 2. Orden al terminar de jugar

Para, por ejemplo, cerrar la VPN que abrió la orden de encendido.

- Campo nuevo por equipo, `after_session: {"command": []}`; vacío = nada. Mismas reglas que las otras órdenes (sin
  shell, `commands.ejecutar`), con 60 s de límite.
- Se ejecuta al cerrarse la sesión que abrió Perigeo, **después** de la pregunta y, si se apaga, después de terminar
  el apagado. También si la pregunta está desactivada o el PC no responde.
- No se ejecuta si entretanto se ha abierto otra sesión nuestra o hay un lanzamiento esperando: cortaría la VPN.
- Va en el backend (`run_after_session(uuid)`), sin mezclarse con las operaciones de encender y apagar. Si falla, un
  aviso con la última línea; si va bien, nada.
- En los ajustes del equipo, sección «Al terminar» con la orden, junto a «Preguntar si apagar».

## 3. Pruebas

- Web: `parseRelease` (válida, sin fichero, sin huella, huella mal formada, otra URL, etiqueta rara, preliminar, JSON
  inesperado), `isNewer`, la espera de 24 h (también tras fallo y con el reloj cambiado), desactivado = cero
  peticiones; en `flow`, cuándo corre y cuándo no la orden final, y que va después del apagado.
- Python: preferencias nuevas, carga de un fichero de la 0.1.0, `run_after_session` (vacía, bien, falla, tarda).

## 4. Documentación

- README y README.en: actualizar (sustituye a la nota de la 0.1.0), qué se consulta en GitHub y cada cuánto, cómo
  desactivarlo; corregir «no envía datos a ningún servicio externo» y lo de que Perigeo no cierra la VPN.
- SECURITY, CONFIGURACION y CONFIGURATION.en (orden final, con ejemplo), ARQUITECTURA, HALLAZGOS (lo del instalador,
  marcado «sin comprobar» en una Deck), HISTORY y CHANGELOG (0.2.0 — sin publicar).
- Los textos nuevos, en los dos idiomas. `package.json` a 0.2.0.

## Hecho cuando

`make check` y `make build` pasan, sale `dist/perigeo-0.2.0.zip` y no hay datos personales en el repositorio.
