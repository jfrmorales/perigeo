// Une los flujos con Decky y Steam.

import { toaster } from "@decky/api";
import { Navigation, Router } from "@decky/ui";
import { confirm } from "../components/ConfirmDialog";
import * as api from "./api";
import { moonlightHost } from "./base64";
import { Flows, Question } from "./flow";
import { t } from "./i18n";
import { isOurShortcut, launchShortcut, loadShortcutId, session } from "./shortcut";

export const notify = (message: string): void => {
  toaster.toast({ title: "Perigeo", body: message });
};

function ask({ kind, host, game, playing, launch }: Question) {
  Navigation.CloseSideMenus();
  if (kind === "vpn") {
    return confirm({
      title: t("ask_vpn_title"),
      lines: [game ? t("ask_vpn_game", { game }) : t("ask_vpn_body", { host: host.name })],
      cancelLabel: t("cancel"),
      options: [
        { answer: "power", label: launch ? t("vpn_connect_and_go") : t("vpn_connect") },
        ...(launch && !game ? [{ answer: "skip" as const, label: t("open_without_vpn") }] : []),
      ],
    });
  }
  if (kind === "on") {
    return confirm({
      title: t("ask_on_title", { host: host.name }),
      lines: [game ? t("ask_on_game", { game }) : t("ask_on_open")],
      cancelLabel: t("cancel"),
      options: [
        { answer: "power", label: t("power_on_and_go") },
        ...(game ? [] : [{ answer: "skip" as const, label: t("open_without") }]),
      ],
    });
  }
  if (kind === "wake") {
    return confirm({
      title: t("ask_on_title", { host: host.name }),
      lines: [],
      cancelLabel: t("cancel"),
      options: [{ answer: "power", label: t("power_on") }],
    });
  }
  const after = kind === "after";
  const lines = [playing ? t("ask_off_game") : t("ask_off_body")];
  if (after) lines.push(t("ask_off_after"));
  return confirm({
    title: t("ask_off_title", { host: host.name }),
    lines,
    cancelLabel: after ? t("leave_on") : t("cancel"),
    options: [{ answer: "power", label: t("power_off") }],
  });
}

export const flows = new Flows({
  status: (uuid) => api.getStatus(uuid),
  powerOn: (uuid) => api.powerOn(uuid),
  powerOff: (uuid) => api.powerOff(uuid),
  cancel: (uuid) => api.cancelOperation(uuid),
  ask,
  notify,
  sleep: (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
  busy: () => Router.RunningApps.some((app) => !isOurShortcut(Number(app.appid))),
  launch: async (host, app, status) => {
    // Sin respuesta (abrir sin encender) no hay dirección: Moonlight a secas.
    const address = status.host ?? host.addresses[0]?.host;
    const target =
      app && address ? { host: moonlightHost(address, status.port), app: app.name } : null;
    try {
      const title = app ? `${app.name} (Moonlight)` : "Moonlight";
      Navigation.CloseSideMenus();
      if (await launchShortcut(host, title, target)) return true;
      notify(t("toast_session"));
    } catch (error) {
      console.error("[Perigeo]", error);
      notify(t("toast_launch_error"));
    }
    return false;
  },
  config: (uuid) => api.getConfig(uuid),
  vpnOpen: (uuid) => api.vpnOpen(uuid),
  vpnClose: (uuid) => api.vpnClose(uuid),
  sessionOpen: () => ourSessionOpen(),
  runAfterSession: (uuid) => api.runAfterSession(uuid),
});

export const ourSessionOpen = (): boolean =>
  Router.RunningApps.some((app) => isOurShortcut(Number(app.appid)));

/** Atiende el final de la sesión cuando se cierra nuestro acceso. Devuelve cómo dejar de escuchar. */
export function watchSessionEnd(): () => void {
  // Tras una recarga, el final puede llegar antes de haber leído lo guardado.
  const ready = Promise.all([
    loadShortcutId().catch((error) => console.error("[Perigeo]", error)),
    session.restore(),
  ]);
  const ended = async (appId: number) => {
    await ready;
    if (!isOurShortcut(appId)) return;
    const host = session.take();
    if (host) await flows.afterSession(host);
  };
  const registration = SteamClient.GameSessions.RegisterForAppLifetimeNotifications(
    ({ unAppID, bRunning }) => {
      if (bRunning) return;
      ended(unAppID).catch((error) => console.error("[Perigeo]", error));
    },
  );
  return () => registration.unregister();
}
