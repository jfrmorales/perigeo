<p align="center"><img src="assets/logo.png" width="128" alt="Icono de Perigeo: un símbolo de encendido con la Luna en su órbita"></p>

# Perigeo

***Español** · [English](README.en.md)*

Plugin de [Decky Loader](https://decky.xyz) para **encender y apagar tu PC de juego desde la Steam Deck** y jugar a
lo que tiene con [Moonlight](https://moonlight-stream.org). Vale para cualquier servidor GameStream (Sunshine,
Apollo, Moonshine…) y no hay que instalar nada en el PC.

El perigeo es el punto de la órbita en el que la Luna está más cerca de la Tierra. Aquí, el PC es lo que se acerca.

> **Estado: 0.3.1. La 0.3.0 está probada en una sola Steam Deck** (OLED, SteamOS 3.9.5) con Moonshine y WireGuard, también fuera
> de casa. Falta comprobar **Tailscale**, otros servidores, varios equipos a la vez y el Wake-on-LAN directo (ver
> [docs/HISTORY.md](docs/HISTORY.md)).

<p align="center">
  <img src="assets/capturas/panel-es.png" height="300" alt="Panel de Perigeo en el menú «···»: estado, encender, apagar, abrir Moonlight y juegos">
  <img src="assets/capturas/encender-es.png" height="300" alt="Pregunta antes de encender el PC, con cuenta atrás">
</p>

<p align="center"><img src="assets/capturas/ajustes-es.png" width="720" alt="Ajustes: método de encendido y de apagado"></p>

*El panel, la pregunta antes de encender y los ajustes. «Moonshine» es el nombre del PC; la lista de juegos está recortada y las rutas son de ejemplo.*

## Qué hace

En el menú de acceso rápido («···»):

- **Estado** del PC: apagado o inalcanzable, arrancando, listo o con una partida abierta (y cuál).
- **Encender** y **Apagar**. Los dos piden siempre confirmación, y apagar avisa si hay una partida abierta.
- **Juegos** del PC (los que Moonlight tiene guardados) y un botón para abrir Moonlight.
- Si lanzas algo con el PC apagado, **pregunta antes de encender**. «Cancelar» es lo enfocado y lo que vale si no
  respondes en 20 segundos; la pulsación que abre la pregunta no cuenta.
- **Fuera de casa sin guiones**: conecta y cierra WireGuard o Tailscale, y enciende el PC a través de otro equipo de
  tu red.
- Al cerrar Moonlight pregunta si apagar (por defecto, dejarlo encendido; se puede desactivar).
- Opcional: ejecuta una orden tuya **al terminar de jugar** (por ejemplo, cerrar la VPN).
- **Avisa de versiones nuevas** con un botón para actualizar (se puede desactivar).
- **Ajustes** para cada equipo emparejado. Interfaz en español e inglés, según el idioma de Steam.

## Para qué sirve

Tienes un PC potente en otra habitación y juegas en la Deck con Moonlight. Sin Perigeo hay que levantarse a
encenderlo, esperar a ciegas, y acordarse de apagarlo después. Con Perigeo:

1. Pulsas «···», abres Perigeo y eliges un juego.
2. Si el PC está apagado, te pregunta si lo enciende. Dices que sí y puedes seguir usando la Deck mientras arranca.
3. Cuando responde, el juego se abre solo. Si entretanto has abierto otra cosa, solo te avisa.
4. Al salir, te pregunta si lo apagas.

Nada se enciende ni se apaga por un toque accidental: siempre hay una pregunta, y no responder nunca enciende ni
apaga nada.

## Cómo funciona

- **Estado**: pregunta al servidor GameStream del PC (`/serverinfo`) cada 3 segundos, solo con el panel abierto.
- **Encender**: envía un paquete Wake-on-LAN, se lo pide por SSH a otro equipo, o ejecuta la orden que tú digas.
- **Apagar**: se conecta por SSH y ejecuta la orden de apagado, o la que tú digas.
- **Jugar**: abre Moonlight mediante un acceso oculto en tu biblioteca, llamado como el último juego lanzado.
  Resolución, bitrate y HDR son los que tengas en Moonlight.

Corre sin permisos de administrador y no abre puertos. Fuera de tu red y de tus órdenes solo habla con GitHub, para
el [aviso de versiones](#actualizar), que se puede desactivar. Más en
[docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) y [SECURITY.md](SECURITY.md).

## Requisitos

- Steam Deck (o SteamOS en modo juego) con [Decky Loader](https://decky.xyz).
- Moonlight (Flatpak o nativo) con el PC **ya emparejado**. Perigeo lee los equipos de su configuración y nunca la
  modifica.
- Para encender: Wake-on-LAN activado en el PC (y, fuera de casa, un equipo siempre encendido), o una orden propia.
- Para apagar: SSH en el PC, o una orden propia.

## Instalación

1. En la Deck, en modo escritorio, descarga `perigeo-0.3.1.zip` de la
   [última versión](https://github.com/jfrmorales/perigeo/releases/latest).
2. Vuelve al modo juego.
3. En Decky: Ajustes → General → activa el modo desarrollador → Desarrollador → *Instalar plugin desde ZIP*.

### Actualizar

Decky solo avisa de versiones nuevas de los plugins de su tienda, y Perigeo no está en ella, así que lo hace él: al
abrir el panel, como mucho **una vez cada 24 horas**, consulta la última versión publicada en
`api.github.com/repos/jfrmorales/perigeo/releases/latest`. La petición no lleva datos tuyos (GitHub ve tu dirección
IP, como en cualquier visita). Si hay una nueva, sale arriba del panel con **Actualizar** y **Ver novedades**.

- **Actualizar** abre la confirmación de Decky: sin aceptarla no se instala nada. Al instalar desde una dirección,
  Decky envía a su tienda el nombre y la versión del plugin (un contador de instalaciones).
- El botón está desactivado mientras haya una operación, un lanzamiento o una sesión abierta.
- Para **desactivarlo**: Ajustes → General → *Avisar de versiones nuevas*. Desactivado no se hace ninguna petición.
- Desde la 0.1.0, o si el botón falla, descarga el zip nuevo e instálalo como arriba. Los ajustes se conservan.

## Primer uso

1. En Moonlight, empareja el PC y entra una vez en él, para que guarde su lista de juegos.
2. Abre «···» → Decky → Perigeo. El PC debería aparecer como «Listo».
3. En **Ajustes**, elige cómo encender y apagar. Wake-on-LAN suele funcionar sin tocar nada; para apagar hay que
   preparar una clave SSH una vez ([paso a paso](docs/CONFIGURACION.md#apagar-por-ssh)).
4. Prueba «Apagar», espera a «Apagado o inalcanzable» y prueba «Encender».

## Configuración

Los equipos aparecen solos. En **Ajustes** se elige, para cada uno, cómo encender y cómo apagar:

| Acción | Método | Para qué |
|---|---|---|
| Encender | Wake-on-LAN | Deck y PC en la misma red |
| Encender | A través de otro equipo (SSH) | Fuera de casa, u otra red |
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

## Preguntas frecuentes

**¿Funciona fuera de casa?** Sí, sin guiones: elige tu [VPN](docs/CONFIGURACION.md#vpn) (WireGuard o Tailscale) y,
como Wake-on-LAN no atraviesa la VPN, [un equipo de casa que encienda el PC](docs/CONFIGURACION.md#encender-a-través-de-otro-equipo).
Nada se conecta sin que lo confirmes.

**¿Qué es el acceso con el nombre de un juego y «(Moonlight)»?** El que usa Perigeo para lanzar. Está oculto; si lo
borras, se crea otro.

**¿Qué pasa si suspendo la Deck en mitad de una partida?** Lo decide el servidor. Moonshine, por ejemplo, cierra el
juego tras 60 segundos sin conexión: guarda antes.

**¿Por qué no salen todos mis juegos?** Salen los que da de alta el servidor del PC, tal como los guardó Moonlight.

**¿Puede encender varios PC?** Sí: con más de uno emparejado aparece un selector, y cada uno tiene sus ajustes.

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
