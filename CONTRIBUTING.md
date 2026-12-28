# Contribuir

Todo en contenedor: solo hace falta `podman` o `docker`.

| Orden | Qué hace |
|---|---|
| `make setup` | crea `deck.local.env` e instala las dependencias |
| `make check` | ruff y pruebas de Python; tipos, lint y pruebas de la interfaz |
| `make build` | `dist/perigeo-<versión>.zip` |
| `make deck` | `build` y copia el zip a la Deck |

- Commits en español con [Conventional Commits](https://www.conventionalcommits.org/es/).
- Lo nuevo lleva prueba. La lógica de la interfaz va en `src/lib`, sin Steam ni React.
- El backend usa solo la biblioteca estándar y los módulos permitidos en `tests/python/test_plugin.py`.
- Textos nuevos: en los dos idiomas (`src/lib/i18n.ts`). Igual con el README y la guía de configuración.
- El icono se dibuja en `assets/logo.svg` y `src/components/Icon.tsx`; al cambiarlo, regenera `assets/logo.png`.
- Versiones fijadas (`package.json`, `Containerfile`, `scripts/contenedor.sh`, CI).
- Repositorio público: nada de IP, MAC, nombres de equipo, usuarios ni rutas reales. Ejemplos con `192.0.2.x` y
  `pc-juegos`.
- No copies código de MoonDeck (GPLv3). Si copias de un proyecto BSD, conserva su aviso.
