# Seguridad

Para informar de un fallo usa **Report a vulnerability** en la pestaña *Security* del repositorio en GitHub. Si no
está disponible, abre una incidencia pidiendo contacto, sin detalles.

## Qué hace y qué no

- El backend corre **sin root**, como el usuario de la Deck, y no abre ningún puerto.
- Las órdenes configuradas se ejecutan sin shell, con los permisos de ese usuario. Quien pueda escribir en los
  ajustes puede ejecutar programas como tú: es lo mismo que tener tu usuario.
- No guarda contraseñas ni claves; los registros anotan la operación, no la orden ni su salida. La última línea de
  salida se enseña en pantalla: no hagas que tus guiones escriban secretos.
- `Moonlight.conf` (que contiene la clave del cliente) solo se lee.
- `/serverinfo` va por HTTP sin cifrar; el identificador que devuelve evita confundir equipos, no autentica.
- La clave SSH no lleva contraseña: restríngela en el PC a la orden de apagado
  ([docs/CONFIGURACION.md](docs/CONFIGURACION.md)). La huella del PC se acepta la primera vez.
