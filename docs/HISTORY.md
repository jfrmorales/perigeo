# Historia

## 0.1.0 (diciembre de 2026)

Primera versión, según [PLAN.md](PLAN.md).

Decisiones tomadas al desarrollar:

- **Espera tras encender**: 3 minutos con Wake-on-LAN (incluye el arranque) y 90 s tras una orden (que se supone que
  deja el PC en pie).
- **Abrir Moonlight con el PC apagado** también pregunta, con una tercera opción: abrir sin encender.
- **El botón «Encender» también pregunta**: nada se enciende con un solo toque.
- **`make deck` copia el zip** a `~/Downloads`; la carpeta de plugins es de root y así no hace falta `sudo`.
- **Zip** con carpeta `Perigeo/` (el nombre de `plugin.json`).

Probado el 28/12/2026 en una Deck OLED (SteamOS 3.9.5, Decky 4.0.0) con Moonshine 0.22.0, pulsando los botones por CEF:

- Instalación desde ZIP, estado, lista de aplicaciones y «Abrir Moonlight».
- Lanzar una aplicación directamente y la pregunta al salir; sin respuesta, el PC sigue encendido.
- Apagar y encender con órdenes propias, con confirmación. Sin confirmar no pasa nada. El servidor vuelve en 45 s.
- Manejo con el mando del panel y las preguntas (confirmado por el autor).

Pendiente:

- Probar guardar cambios en los ajustes, los métodos Wake-on-LAN y SSH propios, la VPN, otros servidores y otra Deck.
- Revisar lo que siga marcado en [HALLAZGOS.md](HALLAZGOS.md).
- Orden opcional «al terminar la sesión» (por ejemplo, para cerrar una VPN cuando se deja el PC encendido).
- Menú «Jugar desde» de la ficha de cada juego (fuera de la v1).
