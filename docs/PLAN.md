# Perigeo: plan de la primera versión

Plugin de [Decky Loader](https://decky.xyz) para encender y apagar un PC de juego desde la Steam Deck y jugar a lo
que tiene con Moonlight. Será público, así que nada de aquí ni del código puede llevar IP, MAC, nombres de equipo, usuarios
ni rutas de una casa concreta.

## Qué hace

En el menú de acceso rápido («···»):

1. **Estado** del PC: apagado o inalcanzable, arrancando, listo, con una partida abierta (y cuál).
2. **Encender** y **Apagar**. Apagar pide siempre confirmación, y avisa si hay una partida abierta.
3. **Juegos** del PC, para lanzarlos con Moonlight, y un botón para abrir Moonlight sin más.
4. Si se lanza algo con el PC apagado, **pregunta antes de encender**. Nunca enciende por un toque accidental:
   cancelar es la opción por defecto y no responder equivale a cancelar.
5. Al terminar de jugar, pregunta opcional de si apagar (por defecto, dejar encendido).
6. **Ajustes** en la propia interfaz, con varios equipos posibles.

Fuera de la v1: el menú «Jugar desde» de la ficha de cada juego. Lo hace `hgaiser/moonrise` (BSD-2) parcheando
la interfaz de Steam, que es lo que más se rompe. Se puede estudiar; si se copia código, conservar su aviso de licencia.

## Decisiones

- **Sin root**: `plugin.json` sin el flag `root`. El backend corre como el usuario de la Deck.
- **Frontend** TypeScript + React con `@decky/ui` y `@decky/api`, partiendo de la plantilla oficial
  (`SteamDeckHomebrew/decky-plugin-template`). **Backend** Python, solo biblioteca estándar.
- **Los equipos salen de Moonlight**: se leen de `Moonlight.conf` (Flatpak y nativo) los ya emparejados: nombre, uuid,
  direcciones, puerto, MAC y lista de aplicaciones. Ojo: es un INI de QSettings; dentro de `[hosts]` las claves son
  `1\uuid=…`, no `hosts\1\uuid`. **Nunca escribir** en ese fichero.
- **Estado**: `GET http://<equipo>:<puerto>/serverinfo` (`state`, `currentgame`), con tiempo de espera corto y sin bloquear
  la interfaz. `currentgame` 0 es que no hay partida.
- **Métodos configurables por equipo**, separados de la interfaz:
  - encender: `wol` (paquete mágico UDP por difusión; vale una MAC distinta de la de Moonlight) u `orden`;
  - apagar: `ssh` (usuario, clave y orden remota) u `orden`.
  - Una `orden` es una lista de argumentos ejecutada sin shell; su última línea de salida se enseña como progreso.
  Con `orden` caben los casos raros: un panel web, una VPN previa, Home Assistant.
- **Entorno limpio al lanzar procesos**: Decky va empaquetado con PyInstaller y mete su `LD_LIBRARY_PATH`; restaurar
  `LD_LIBRARY_PATH_ORIG` o quitarlo. Quitar también `LD_PRELOAD` (el overlay de Steam ensucia la salida).
- **Lanzar**: con un acceso de Steam oculto propio, uno solo y reutilizado, porque en modo juego gamescope solo pone
  delante lo que lanza Steam. Orden: `moonlight stream <equipo> <aplicación>`. Resolución, bitrate y HDR, los de Moonlight.
- **Encender no es estar listo**: tras responder el equipo hay que esperar al puerto de GameStream (~90 s como máximo).
- **Idiomas**: español e inglés en la interfaz, según el idioma de Steam; inglés si no es ninguno de los dos.
- **Secretos**: ninguno en los ajustes; la clave SSH se referencia por ruta. Los registros no llevan contraseñas ni claves.

## Repositorio

- `README.md` (español) y `README.en.md`: qué es, capturas, requisitos, instalación, configuración con un ejemplo por método,
  solución de problemas, comparación honesta con MoonDeck y Moonrise.
- `docs/ARQUITECTURA.md`, `docs/CONFIGURACION.md`, `docs/HALLAZGOS.md` (trampas de Steam y Decky), `docs/HISTORY.md`.
- `CLAUDE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CHANGELOG.md`, `LICENSE` (BSD-3-Clause, la de la plantilla de Decky).
- Todo se compila y se prueba **en contenedor**, con versiones fijadas y entrada única por `make`: `setup`, `check` (tipos, lint
  y pruebas), `build` (genera `perigeo-<versión>.zip`, instalable en Decky) y `deck` (copia a la Deck).
- CI de Forgejo en `.forgejo/workflows/`: `make check` y `make build` en cada push. Modelo: el repo `deckman`.
- `deck.local.env` (ignorado por git, con `.ejemplo`) para la dirección de la Deck.

## Pruebas

Backend, sin Deck ni PC: lectura de `Moonlight.conf` (varios equipos, nombres con comillas y acentos, `@ByteArray` de la
MAC, fichero ausente o a medias), `serverinfo` contra un servidor falso, paquete mágico byte a byte, órdenes (éxito, fallo,
tiempo agotado, entorno limpio), ajustes (valores por defecto, fichero corrupto) y las transiciones de estado. Frontend:
tipos y lint, más la lógica pura separada de los componentes.

## Orden

1. Esqueleto, contenedor, `make` y CI.
2. Backend con sus pruebas.
3. Menú de acceso rápido: estado, encender, apagar y ajustes.
4. Lanzar juegos y Moonlight; preguntas antes de encender y al salir.
5. Documentación y zip.
6. Prueba en la Deck.
