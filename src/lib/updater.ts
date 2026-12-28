// Une update.ts con Decky.

import { version } from "../../package.json";
import * as api from "./api";
import { checkForUpdate, DeckyBackend, installUpdate } from "./update";
import type { Release } from "./types";

let running: Promise<Release | null> | null = null;

/** Dos aperturas seguidas del panel comparten la misma comprobación. */
export function check(): Promise<Release | null> {
  running ??= checkForUpdate({
    installed: version,
    load: api.getPrefs,
    save: api.setPref,
    fetch: (url, init) => fetch(url, init),
    now: () => Date.now() / 1000,
  }).finally(() => {
    running = null;
  });
  return running;
}

export const install = (release: Release): Promise<boolean> =>
  installUpdate(release, (window as unknown as { DeckyBackend?: DeckyBackend }).DeckyBackend);
