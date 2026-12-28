# Historia

## 0.3.0 (diciembre de 2026, sin publicar)

Según [PLAN-0.3.0.md](PLAN-0.3.0.md). Sin probar en una Deck.

Decisiones al desarrollar:

- El backend tampoco abre la VPN si casa responde, aunque el estado de la pantalla fuera antiguo.
- «Conectar VPN» también pide confirmación.
- En «Abrir Moonlight» fuera de casa hay «Abrir sin VPN».
- Si el PC queda listo pero hay otro juego delante, la VPN se queda abierta.
- Si no se ve el PC al empezar a apagar, la VPN está cerrada y casa no responde, es un error.
- Una orden para subir la VPN que falla o caduca cuenta como buena si la VPN ha quedado arriba.
- «Probar» no puede saber el permiso de Tailscale sin cambiar nada: solo lo dice para NetworkManager.

## 0.2.0 (diciembre de 2026)

Según [PLAN-0.2.0.md](PLAN-0.2.0.md), más un nombre propio por equipo.

Probado el 28/12/2026 en la misma Deck que la 0.1.0:

- «Actualizar», con una compilación numerada 0.0.9 que ofreció e instaló la 0.1.0 publicada. Los ajustes se conservan.
- Guardar los ajustes, y el nombre propio en la pregunta al salir.
- La orden al terminar: espera a la respuesta y se ejecuta dejando el PC encendido.

Sin probar: la orden al terminar tras un apagado, «Ver novedades», y varios equipos a la vez.

Decisiones:


- La orden al terminar tampoco corre si el PC se está encendiendo, y espera a un apagado que esté en marcha: cerraría
  la VPN que necesitan.
- Lanzar o encender mientras la orden al terminar está en marcha espera a que acabe.
- La dirección de «Ver novedades» se forma a partir de la versión, no de la respuesta de GitHub.
- Una respuesta correcta de GitHub que no se entiende borra la versión recordada; un fallo de red la conserva.
- El botón «Actualizar» mira si hay operaciones de cualquier equipo (`is_busy` en el backend).
- En los ajustes, «Preguntar si apagar» pasa a la sección «Al terminar».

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

- Probar los métodos Wake-on-LAN y SSH propios, la VPN, otros servidores y otra Deck.
- Revisar lo que siga marcado en [HALLAZGOS.md](HALLAZGOS.md).
- Menú «Jugar desde» de la ficha de cada juego (fuera de la v1).
