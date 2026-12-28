# Seguridad

Para informar de un fallo usa **Report a vulnerability** en la pestaña *Security* del repositorio en GitHub. Si no
está disponible, abre una incidencia pidiendo contacto, sin detalles.

## Qué hace y qué no

- El backend corre **sin root**, como el usuario de la Deck, y no abre ningún puerto.
- Las órdenes configuradas se ejecutan sin shell, con los permisos de ese usuario. Quien pueda escribir en los
  ajustes puede ejecutar programas como tú: es lo mismo que tener tu usuario.
- No guarda contraseñas ni claves; los registros anotan la operación, no la orden ni su salida. La última línea de
  salida se enseña en pantalla: no hagas que tus guiones escriban secretos.
- La interfaz consulta la última versión en `api.github.com` (como mucho una vez al día; desactivable en Ajustes →
  General). Solo ofrece instalar un fichero de las versiones de este repositorio con huella SHA-256 bien formada, y
  lo instala Decky tras su propia confirmación. La huella viene de la misma respuesta de GitHub: protege de una
  descarga corrupta, no de una cuenta comprometida.
- VPN: Perigeo ejecuta `nmcli` (subir y bajar, con `systemd-run --user`, solo por el UUID elegido) o `tailscale up` y
  `down`. No lee ni guarda claves de la VPN, no inicia sesión y no eleva permisos.
- Encendido por otro equipo: la clave no lleva contraseña. Restríngela con `command="…",restrict` al guion de
  [docs/ejemplos/perigeo-wol](docs/ejemplos/perigeo-wol): con ella solo se puede encender ese PC. La MAC que
  sustituye a `{mac}` se valida antes.
- La dirección de casa se comprueba con una conexión TCP sin autenticar: quien controle la red ajena puede hacer que
  Perigeo crea estar en casa (y no abra la VPN), no que la abra ni que encienda nada.
- `Moonlight.conf` (que contiene la clave del cliente) solo se lee.
- `/serverinfo` va por HTTP sin cifrar; el identificador que devuelve evita confundir equipos, no autentica.
- La clave SSH no lleva contraseña: restríngela en el PC a la orden de apagado
  ([docs/CONFIGURACION.md](docs/CONFIGURACION.md)). La huella del PC se acepta la primera vez.
