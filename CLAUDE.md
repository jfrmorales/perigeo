# Perigeo — notas para trabajar en el proyecto

Plugin de Decky Loader: encender y apagar un PC de juego desde la Steam Deck y lanzar Moonlight.
Diseño en `docs/PLAN.md`; mapa del código en `docs/ARQUITECTURA.md`.

## Antes de tocar nada

Lee `docs/HALLAZGOS.md`. Lo marcado «sin comprobar» no se ha visto funcionar en una Deck.

## Compilar y probar: siempre en contenedor

`make check` y `make build`. No instales Node ni Python en el sistema.

## Reglas que no se saltan

- **Nada se enciende sin un sí explícito.** «Cancelar» enfocado, plazo de 20 s que cancela y primer toque ignorado.
- **Nunca escribir `Moonlight.conf`.**
- **Repositorio público**: ni IP, MAC, nombres, usuarios ni rutas reales. Ejemplos con `192.0.2.x` y `pc-juegos`.
- Sin flag `root`. Procesos sin shell y con el entorno limpio.
- Antes de importar un módulo nuevo en el backend, comprueba que el Python de Decky lo trae.
