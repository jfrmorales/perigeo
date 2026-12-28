# Historia

## 0.3.1 (diciembre de 2026)

- La sesión abierta (equipo y opciones de lanzamiento) se guarda en los ajustes (`session`) y se recupera al cargar.
  Al cargar no se mira si sigue abierta, porque Steam puede tardar en decirlo: solo se usa cuando llega su final.
- Límite: si la sesión termina justo mientras el plugin está descargado, ese final se pierde.

Probado el 28/12/2026 en la misma Deck, con Moonshine, pulsando los botones por CEF:

- Encender desde un lanzamiento, recargar el plugin con la sesión abierta y cerrar Moonlight: sale la pregunta, con
  «Dejar encendido» enfocado, y «Apagar» apaga el PC.
- Lo mismo con «Abrir sin encender»: el final se atiende y la sesión guardada se borra.

Sin probar: el cierre de la VPN y la orden «al terminar» después de una recarga, y la recarga de la interfaz de Steam
entera.

## 0.3.0 (diciembre de 2026)

Según [PLAN-0.3.0.md](PLAN-0.3.0.md).

Probado el 28/12/2026 en la misma Deck, con Moonshine y WireGuard:

- En casa: se niega a abrir la VPN, apaga por SSH y enciende a través de otro equipo (listo en 44 s).
- Abre y cierra una conexión de NetworkManager desde el plugin, y no cierra la que se abrió a mano.
- Fuera de casa, con los datos de un móvil: conectar, encender, jugar 5 minutos, apagar desde el panel con la sesión
  abierta y cierre de la VPN. Latencia media de 63 ms.
- **Al probar**: un móvil puede compartir el wifi de casa en vez de sus datos. Entonces la Deck sigue llegando a casa
  y no sale «Fuera de casa». Hay que apagar el wifi del móvil.

Sin probar: Tailscale, la pregunta al salir con la VPN abierta, el cierre al cancelar un lanzamiento y el guion de
ejemplo con otra distribución.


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
