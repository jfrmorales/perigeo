// Español e inglés según el idioma de Steam; inglés para cualquier otro.

const es = {
  state_off: "Apagado o inalcanzable",
  state_booting: "Arrancando…",
  state_ready: "Listo",
  state_playing: "Con una partida abierta",
  state_playing_named: "Jugando a {game}",
  state_powering_off: "Apagando…",
  state_unknown: "Comprobando…",
  host: "Equipo",
  status: "Estado",
  power_on: "Encender",
  power_off: "Apagar",
  cancel: "Cancelar",
  open_moonlight: "Abrir Moonlight",
  games: "Juegos",
  no_games: "Moonlight no tiene guardada la lista de juegos de este equipo.",
  no_hosts: "No hay equipos. Abre Moonlight, empareja tu PC y vuelve aquí.",
  settings: "Ajustes",
  cancel_launch: "Dejar de esperar",
  ask_on_title: "¿Encender {host}?",
  ask_on_game: "No responde. Para jugar a {game} hay que encenderlo.",
  ask_on_open: "No responde. Puedes encenderlo antes de abrir Moonlight.",
  ask_off_title: "¿Apagar {host}?",
  ask_off_body: "Se apagará el equipo.",
  ask_off_game: "Hay una partida abierta: al apagar se cierra.",
  ask_off_after: "Si no respondes, se queda encendido.",
  leave_on: "Dejar encendido",
  open_without: "Abrir sin encender",
  power_on_and_go: "Encender y seguir",
  countdown: "Se cancela en {seconds} s",
  toast_ready: "{host} está listo",
  toast_on: "{host} encendido",
  toast_off: "{host} apagado",
  toast_busy: "Ya hay un lanzamiento esperando",
  toast_session: "Cierra primero la sesión de Moonlight que está abierta",
  toast_launch_error: "No se ha podido lanzar Moonlight",
  toast_saved: "Ajustes guardados",
  toast_bad_command: "Hay una comilla sin cerrar en la orden",
  err_sin_mac: "No hay MAC: ponla en los ajustes",
  err_mac_mala: "La MAC no es válida",
  err_wol_red: "No se ha podido enviar el paquete de encendido",
  err_sin_orden: "No hay ninguna orden configurada",
  err_orden_fallo: "La orden ha fallado",
  err_orden_tiempo: "La orden ha tardado demasiado",
  err_no_responde: "El equipo no responde",
  err_ssh_sin_usuario: "Falta el usuario de SSH en los ajustes",
  err_ssh_destino: "El usuario o la dirección de SSH no son válidos",
  err_inalcanzable: "El equipo no responde: no se sabe dónde conectar",
  err_sigue_encendido: "El equipo sigue respondiendo",
  err_ocupado: "Hay otra operación en curso",
  err_cancelado: "Cancelado",
  err_interno: "Error interno",
  set_on: "Encendido",
  set_off: "Apagado",
  set_method: "Método",
  set_wol: "Wake-on-LAN",
  set_ssh: "SSH",
  set_command: "Orden",
  set_command_help: "Programa y argumentos, sin shell. ~/ es la carpeta del usuario.",
  set_mac: "MAC (vacía: la de Moonlight, {mac})",
  set_broadcast: "Dirección de difusión",
  set_wol_port: "Puerto UDP",
  set_user: "Usuario",
  set_address: "Dirección (vacía: la que responda)",
  set_ssh_port: "Puerto SSH",
  set_key: "Ruta de la clave privada",
  set_remote: "Orden remota",
  set_ask_after: "Preguntar si apagar al terminar de jugar",
  save: "Guardar",
};

export type Key = keyof typeof es;

const en: Record<Key, string> = {
  state_off: "Off or unreachable",
  state_booting: "Booting…",
  state_ready: "Ready",
  state_playing: "A game is running",
  state_playing_named: "Playing {game}",
  state_powering_off: "Powering off…",
  state_unknown: "Checking…",
  host: "PC",
  status: "Status",
  power_on: "Power on",
  power_off: "Power off",
  cancel: "Cancel",
  open_moonlight: "Open Moonlight",
  games: "Games",
  no_games: "Moonlight has no saved game list for this PC.",
  no_hosts: "No PCs. Open Moonlight, pair your PC and come back.",
  settings: "Settings",
  cancel_launch: "Stop waiting",
  ask_on_title: "Power on {host}?",
  ask_on_game: "It is not responding. It must be powered on to play {game}.",
  ask_on_open: "It is not responding. You can power it on before opening Moonlight.",
  ask_off_title: "Power off {host}?",
  ask_off_body: "The PC will shut down.",
  ask_off_game: "A game is running: powering off will close it.",
  ask_off_after: "If you don't answer, it stays on.",
  leave_on: "Leave it on",
  open_without: "Open without powering on",
  power_on_and_go: "Power on and continue",
  countdown: "Cancels in {seconds} s",
  toast_ready: "{host} is ready",
  toast_on: "{host} is on",
  toast_off: "{host} is off",
  toast_busy: "A launch is already waiting",
  toast_session: "Close the running Moonlight session first",
  toast_launch_error: "Could not launch Moonlight",
  toast_saved: "Settings saved",
  toast_bad_command: "The command has an unclosed quote",
  err_sin_mac: "No MAC address: set one in settings",
  err_mac_mala: "Invalid MAC address",
  err_wol_red: "Could not send the wake-up packet",
  err_sin_orden: "No command configured",
  err_orden_fallo: "The command failed",
  err_orden_tiempo: "The command took too long",
  err_no_responde: "The PC is not responding",
  err_ssh_sin_usuario: "Set the SSH user in settings",
  err_ssh_destino: "Invalid SSH user or address",
  err_inalcanzable: "The PC is not responding: nowhere to connect to",
  err_sigue_encendido: "The PC is still responding",
  err_ocupado: "Another operation is in progress",
  err_cancelado: "Cancelled",
  err_interno: "Internal error",
  set_on: "Power on",
  set_off: "Power off",
  set_method: "Method",
  set_wol: "Wake-on-LAN",
  set_ssh: "SSH",
  set_command: "Command",
  set_command_help: "Program and arguments, no shell. ~/ is the user's home.",
  set_mac: "MAC (empty: Moonlight's, {mac})",
  set_broadcast: "Broadcast address",
  set_wol_port: "UDP port",
  set_user: "User",
  set_address: "Address (empty: whichever responds)",
  set_ssh_port: "SSH port",
  set_key: "Private key path",
  set_remote: "Remote command",
  set_ask_after: "Ask to power off after playing",
  save: "Save",
};

export const tables = { es, en };

let table: Record<Key, string> = en;

/** `language` es lo que devuelve SteamClient.Settings.GetCurrentLanguage(). */
export function setLanguage(language: string): void {
  table = language === "spanish" || language === "latam" ? es : en;
}

export function t(key: Key, values: Record<string, string | number> = {}): string {
  return table[key].replace(/\{(\w+)\}/g, (all, name) => String(values[name] ?? all));
}

export function errorText(code: string, detail = ""): string {
  const key = `err_${code}` as Key;
  const base = t(key in table ? key : "err_interno");
  return detail ? `${base}: ${detail}` : base;
}

export function stateText(state: string | undefined, game?: string | null): string {
  if (!state) return t("state_unknown");
  if (state === "playing" && game) return t("state_playing_named", { game });
  return t(`state_${state}` as Key);
}
