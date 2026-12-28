// El acceso oculto de Steam, uno y reutilizado. Todo lo que toca las entrañas de
// Steam está aquí; ver docs/HALLAZGOS.md.

import { Router } from "@decky/ui";
import { getLauncher, getPrefs, setPref } from "./api";
import { launchOptions } from "./base64";

const NAME = "Perigeo";
/** ELaunchSource de «lanzado desde la biblioteca». */
const LAUNCH_SOURCE = 100;

let shortcutId: number | null = null;
let currentOptions = "";

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function waitForOverview(appId: number) {
  for (let i = 0; i < 50; i++) {
    const overview = appStore.GetAppOverviewByAppID(appId);
    if (overview) return overview;
    await sleep(100);
  }
  return null;
}

export async function loadShortcutId(): Promise<void> {
  shortcutId = (await getPrefs()).shortcut;
}

export const isOurShortcut = (appId: number): boolean =>
  shortcutId !== null && appId >>> 0 === shortcutId >>> 0;

async function ensureShortcut(): Promise<number> {
  const exe = await getLauncher();
  await loadShortcutId();
  let id = shortcutId;
  if (id === null || !appStore.GetAppOverviewByAppID(id)) {
    id = await SteamClient.Apps.AddShortcut(NAME, exe, "", "");
    if (typeof id !== "number" || !(await waitForOverview(id))) {
      throw new Error("Steam did not create the shortcut");
    }
    shortcutId = id;
    await setPref("shortcut", id);
  }
  SteamClient.Apps.SetShortcutExe(id, `"${exe}"`);
  SteamClient.Apps.SetShortcutStartDir(id, `"${exe.slice(0, exe.lastIndexOf("/"))}"`);
  collectionStore.SetAppsAsHidden([id], true);
  return id;
}

/** `false` si hay otra sesión nuestra abierta con un destino distinto. */
export async function launchShortcut(
  title: string,
  target: { host: string; app: string } | null,
): Promise<boolean> {
  const id = await ensureShortcut();
  const options = launchOptions(target);
  const running = Router.RunningApps.some((app) => isOurShortcut(Number(app.appid)));
  if (running && options !== currentOptions) return false;
  if (!running) {
    SteamClient.Apps.SetShortcutName(id, title);
    SteamClient.Apps.SetAppLaunchOptions(id, options);
    currentOptions = options;
  }
  const overview = await waitForOverview(id);
  if (!overview) throw new Error("shortcut not found");
  const gameId = (overview as { m_gameid?: string }).m_gameid ?? overview.gameid;
  // Si ya está en marcha, RunGame solo lo trae delante.
  SteamClient.Apps.RunGame(gameId, "", -1, LAUNCH_SOURCE);
  return true;
}
