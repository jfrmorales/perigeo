// Lo que devuelve el backend (py_modules/perigeo).

export interface App {
  id: number;
  name: string;
  hidden: boolean;
}

export interface Host {
  uuid: string;
  name: string;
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
}

export interface Prefs {
  selected: string;
  shortcut: number | null;
}
