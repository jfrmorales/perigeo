// Lo que devuelve el backend (py_modules/perigeo).

export interface App {
  id: number;
  name: string;
  hidden: boolean;
}

export interface Host {
  uuid: string;
  /** El elegido en los ajustes o, si no hay, el de Moonlight. */
  name: string;
  moonlight_name: string;
  mac: string;
  addresses: { host: string; port: number }[];
  apps: App[];
}

export interface Operation {
  kind: "on" | "off";
  done: boolean;
  ok: boolean;
  code: string;
  detail: string;
}

export type State = "off" | "booting" | "ready" | "playing" | "powering_off";

export interface Status {
  state: State;
  game: string | null;
  host: string | null;
  port: number | null;
  operation: Operation | null;
}

export interface Config {
  /** Vacío: el de Moonlight. */
  name: string;
  power_on: {
    method: "wol" | "orden";
    mac: string;
    broadcast: string;
    port: number;
    command: string[];
  };
  power_off: {
    method: "ssh" | "orden";
    user: string;
    address: string;
    port: number;
    key: string;
    remote_command: string;
    command: string[];
  };
  ask_off_after: boolean;
  after_session: { command: string[] };
}

export interface Release {
  version: string;
  url: string;
  /** `null` sin fichero o sin huella válida: entonces no hay botón de instalar. */
  artifact: string | null;
  hash: string | null;
}

export interface UpdatePrefs {
  check_updates: boolean;
  update_checked_at: number;
  update_found: Release | null;
}

export interface Prefs extends UpdatePrefs {
  selected: string;
  shortcut: number | null;
}

export interface Outcome {
  ok: boolean;
  code: string;
  detail: string;
}
