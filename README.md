# Perigeo

***Español** · [English](README.en.md)*

Plugin de [Decky Loader](https://decky.xyz) para **encender y apagar tu PC de juego desde la Steam Deck** y jugar a
lo que tiene con [Moonlight](https://moonlight-stream.org). Vale para cualquier servidor GameStream (Sunshine,
Apollo, Moonshine…) y no hay que instalar nada en el PC.

> **Estado: 0.1.0, probado en una sola Steam Deck** (OLED, SteamOS 3.9.5) con Moonshine: encender, apagar, lanzar y
> preguntar al salir. Falta comprobar el mando, los ajustes y otros servidores (ver [docs/HISTORY.md](docs/HISTORY.md)).

<!-- Capturas pendientes: menú de acceso rápido, pregunta de encendido y ajustes. Se añaden tras probarlo en la Deck. -->
*Capturas pendientes.*

## Qué hace

En el menú de acceso rápido («···»):

- **Estado** del PC: apagado o inalcanzable, arrancando, listo o con una partida abierta (y cuál).
- **Encender** y **Apagar**. Los dos piden siempre confirmación, y apagar avisa si hay una partida abierta.
- **Juegos** del PC (los que Moonlight tiene guardados) y un botón para abrir Moonlight.
- Si lanzas algo con el PC apagado, **pregunta antes de encender**. «Cancelar» es lo enfocado y lo que vale si no
  respondes en 20 segundos; la pulsación que abre la pregunta no cuenta.
- Al cerrar Moonlight pregunta si apagar (por defecto, dejarlo encendido; se puede desactivar).
- **Ajustes** para cada equipo emparejado. Interfaz en español e inglés, según el idioma de Steam.

## Requisitos

- Steam Deck (o SteamOS en modo juego) con [Decky Loader](https://decky.xyz).
- Moonlight (Flatpak o nativo) con el PC **ya emparejado**. Perigeo lee los equipos de su configuración y nunca la
  modifica.
- Para encender: Wake-on-LAN activado en el PC, o una orden propia.
- Para apagar: SSH en el PC, o una orden propia.

## Instalación

1. Consigue `perigeo-0.1.0.zip` (ver [Compilar](#compilar)).
2. Cópialo a la Deck.
3. En Decky: Ajustes → General → activa el modo desarrollador → Desarrollador → *Instalar plugin desde ZIP*.

## Configuración

Los equipos aparecen solos. En **Ajustes** se elige, para cada uno, cómo encender y cómo apagar:

| Acción | Método | Para qué |
|---|---|---|
| Encender | Wake-on-LAN | Deck y PC en la misma red |
| Encender | Orden | Panel web, VPN previa, Home Assistant… |
| Apagar | SSH | Lo normal |
| Apagar | Orden | Cualquier otra cosa |

Un ejemplo de cada método, paso a paso, en [docs/CONFIGURACION.md](docs/CONFIGURACION.md).

## Solución de problemas

| Síntoma | Qué mirar |
|---|---|
| No aparece ningún equipo | Empareja el PC en Moonlight y abre el menú otra vez |
| La lista de juegos está vacía o antigua | Entra en el equipo desde Moonlight: eso la actualiza |
| Siempre «apagado o inalcanzable» | El PC debe responder en el puerto de GameStream (47989) desde la Deck; revisa el cortafuegos, o la VPN si estás fuera |
| Wake-on-LAN no enciende | Actívalo en la BIOS y en el sistema; la MAC de los ajustes debe ser la de la tarjeta **con cable**; no cruza redes sin ayuda |
| No apaga por SSH | Prueba la misma orden desde una terminal de la Deck; la clave no puede tener contraseña |
| Con una partida abierta dice «listo» | Algunos servidores no anuncian la partida sin emparejar (ver [HALLAZGOS](docs/HALLAZGOS.md)) |
| Otra cosa | Los registros están en `~/homebrew/logs/Perigeo/` |

## Comparación

- **[MoonDeck](https://github.com/FrogTheFrog/moondeck)** lanza tus juegos de Steam en el PC aunque no estén dados de
  alta en el servidor, y está mucho más maduro. A cambio necesita instalar MoonDeck Buddy en el PC.
- **[Moonrise](https://github.com/hgaiser/moonrise)** añade el PC al menú «Jugar desde» de la ficha de cada juego,
  empareja los nombres con tu biblioteca y pide al servidor la lista de juegos al momento. Perigeo no hace nada de
  eso. No documenta encendido ni apagado.
- **Perigeo** se centra en el PC: encenderlo, apagarlo y no hacerlo por accidente, con métodos configurables. La
  lista de juegos es la que guarda Moonlight.

## Compilar

Solo hace falta `podman` o `docker`; Node y Python van en contenedor.

```sh
make setup
```

```sh
make check
```

```sh
make build
```

El zip queda en `dist/`. Más en [CONTRIBUTING.md](CONTRIBUTING.md).

## Licencia

[BSD-3-Clause](LICENSE), la de la plantilla de Decky.
