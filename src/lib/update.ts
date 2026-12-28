// Aviso de versión nueva. Sin Steam ni React: `fetch`, reloj y preferencias
// entran como dependencias.

import type { Release, UpdatePrefs } from "./types";

const REPOSITORY = "https://github.com/jfrmorales/perigeo";
export const LATEST_URL = "https://api.github.com/repos/jfrmorales/perigeo/releases/latest";
const DOWNLOADS = `${REPOSITORY}/releases/download/`;
/** Como mucho una petición en este plazo, también si falla. */
const PERIOD_S = 24 * 60 * 60;
const TIMEOUT_MS = 10_000;
/** `PluginInstallType.UPDATE` de Decky. */
const INSTALL_UPDATE = 2;

const VERSION = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/;
const HASH = /^[0-9a-f]{64}$/;

const releaseUrl = (version: string) => `${REPOSITORY}/releases/tag/v${version}`;

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

export function isNewer(a: string, b: string): boolean {
  const left = a.split(".").map(Number);
  const right = b.split(".").map(Number);
  for (let i = 0; i < 3; i++) {
    if (left[i] !== right[i]) return left[i] > right[i];
  }
  return false;
}

/** La respuesta de `releases/latest`. `artifact` y `hash` van juntos o no van. */
export function parseRelease(json: unknown): Release | null {
  if (!isObject(json) || json.draft === true || json.prerelease === true) return null;
  const tag = json.tag_name;
  if (typeof tag !== "string" || !tag.startsWith("v") || !VERSION.test(tag.slice(1))) return null;
  const version = tag.slice(1);
  const release: Release = { version, url: releaseUrl(version), artifact: null, hash: null };
  const assets: unknown[] = Array.isArray(json.assets) ? json.assets : [];
  const asset = assets.filter(isObject).find((a) => a.name === `perigeo-${version}.zip`);
  if (!asset) return release;
  const artifact = asset.browser_download_url;
  if (typeof artifact !== "string" || !artifact.startsWith(DOWNLOADS)) return null;
  const digest = asset.digest;
  if (typeof digest !== "string" || !digest.startsWith("sha256:")) return release;
  const hash = digest.slice("sha256:".length);
  return HASH.test(hash) ? { ...release, artifact, hash } : release;
}

/** Lo guardado se vuelve a comprobar: de ahí sale lo que se instala. */
function storedRelease(value: unknown): Release | null {
  if (!isObject(value)) return null;
  const { version, artifact, hash } = value;
  if (typeof version !== "string" || !VERSION.test(version)) return null;
  const release: Release = { version, url: releaseUrl(version), artifact: null, hash: null };
  if (typeof artifact !== "string" || !artifact.startsWith(DOWNLOADS)) return release;
  return typeof hash === "string" && HASH.test(hash) ? { ...release, artifact, hash } : release;
}

export interface UpdateDeps {
  installed: string;
  load(): Promise<UpdatePrefs>;
  save(key: "update_checked_at" | "update_found", value: number | Release | null): Promise<void>;
  fetch(url: string, init: { signal: AbortSignal }): Promise<{ ok: boolean; json(): Promise<unknown> }>;
  /** Segundos. */
  now(): number;
}

async function request(deps: UpdateDeps): Promise<unknown> {
  const controller = new AbortController();
  let timer: ReturnType<typeof setTimeout> | undefined;
  const timeout = new Promise<never>((_resolve, reject) => {
    timer = setTimeout(() => {
      controller.abort();
      reject(new Error("timeout"));
    }, TIMEOUT_MS);
  });
  const answer = async () => {
    const response = await deps.fetch(LATEST_URL, { signal: controller.signal });
    if (!response.ok) throw new Error("GitHub did not answer with a release");
    return response.json();
  };
  try {
    return await Promise.race([answer(), timeout]);
  } finally {
    clearTimeout(timer);
  }
}

/** La versión más nueva que la instalada, o `null`. Los fallos solo van a la consola. */
export async function checkForUpdate(deps: UpdateDeps): Promise<Release | null> {
  try {
    const prefs = await deps.load();
    if (!prefs.check_updates) return null;
    let found = storedRelease(prefs.update_found);
    const now = Math.floor(deps.now());
    const last = prefs.update_checked_at;
    // Una fecha en el futuro (reloj cambiado) cuenta como caducada.
    if (!(last <= now && now - last < PERIOD_S)) {
      // Antes de pedir: un fallo tampoco se repite hasta mañana.
      await deps.save("update_checked_at", now);
      try {
        found = parseRelease(await request(deps));
        await deps.save("update_found", found);
      } catch (error) {
        console.error("[Perigeo]", error);
      }
    }
    return found && isNewer(found.version, deps.installed) ? found : null;
  } catch (error) {
    console.error("[Perigeo]", error);
    return null;
  }
}

/** `window.DeckyBackend`: interno de Decky, puede no estar. */
export interface DeckyBackend {
  callable(route: string): (...args: unknown[]) => Promise<unknown>;
}

/**
 * Pide a Decky que instale la versión; Decky enseña su propia confirmación.
 * Sin huella válida no se llama: Decky desinstala antes de comprobarla.
 */
export async function installUpdate(release: Release, backend: DeckyBackend | undefined): Promise<boolean> {
  const { artifact, hash, version } = release;
  if (!backend || !artifact || !hash || !HASH.test(hash)) return false;
  try {
    const install = backend.callable("utilities/install_plugin");
    await install(artifact, "Perigeo", version, hash, INSTALL_UPDATE);
    return true;
  } catch (error) {
    console.error("[Perigeo]", error);
    return false;
  }
}
