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

Pendiente:

- Probar en una Deck y revisar lo marcado en [HALLAZGOS.md](HALLAZGOS.md).
- Capturas para los README.
- Orden opcional «al terminar la sesión» (por ejemplo, para cerrar una VPN cuando se deja el PC encendido).
- Menú «Jugar desde» de la ficha de cada juego (fuera de la v1).
