// El menú de acceso rápido.

import { routerHook, useQuickAccessVisible } from "@decky/api";
import {
  ButtonItem,
  DropdownItem,
  Field,
  Navigation,
  PanelSection,
  PanelSectionRow,
} from "@decky/ui";
import { useEffect, useState } from "react";
import * as api from "../lib/api";
import { errorText, stateText, t } from "../lib/i18n";
import { flows, notify, ourSessionOpen } from "../lib/steam";
import type { Host, Status } from "../lib/types";
import { SETTINGS_ROUTE, SettingsPage } from "./SettingsPage";
import { UpdateSection } from "./UpdateSection";

export function registerSettingsRoute(): () => void {
  routerHook.addRoute(SETTINGS_ROUTE, SettingsPage, { exact: true });
  return () => routerHook.removeRoute(SETTINGS_ROUTE);
}

const failed = (error: unknown) => {
  console.error("[Perigeo]", error);
  notify(errorText("interno"));
};

export function Panel() {
  const visible = useQuickAccessVisible();
  const [hosts, setHosts] = useState<Host[] | null>(null);
  const [selected, setSelected] = useState("");
  const [status, setStatus] = useState<Status | null>(null);
  const [waiting, setWaiting] = useState(flows.waiting);

  useEffect(() => flows.subscribe(() => setWaiting(flows.waiting)), []);

  useEffect(() => {
    if (!visible) return;
    Promise.all([api.getHosts(), api.getPrefs()])
      .then(([found, prefs]) => {
        setHosts(found);
        const known = found.some((h) => h.uuid === prefs.selected);
        setSelected(known ? prefs.selected : (found[0]?.uuid ?? ""));
      })
      .catch(failed);
  }, [visible]);

  useEffect(() => {
    if (!visible || !selected) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    setStatus(null);
    const poll = async () => {
      try {
        const next = await api.getStatus(selected);
        if (!stopped) setStatus(next);
      } catch (error) {
        console.error("[Perigeo]", error);
      }
      if (!stopped) timer = setTimeout(poll, 3000);
    };
    void poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [visible, selected]);

  const openSettings = () => {
    Navigation.CloseSideMenus();
    Navigation.Navigate(SETTINGS_ROUTE);
  };

  if (hosts === null) return null;
  const host = hosts.find((h) => h.uuid === selected);
  if (!host) {
    return (
      <>
        <UpdateSection />
        <PanelSection>
          <PanelSectionRow>
            <Field focusable>{t("no_hosts")}</Field>
          </PanelSectionRow>
          <PanelSectionRow>
            <ButtonItem layout="below" onClick={openSettings}>
              {t("settings")}
            </ButtonItem>
          </PanelSectionRow>
        </PanelSection>
      </>
    );
  }

  const state = status?.state;
  const operation = status?.operation;
  const working = state === "booting" || state === "powering_off";
  let detail: string | undefined;
  if (working) detail = operation?.detail || undefined;
  else if (status?.vpn?.error) detail = errorText(status.vpn.error);
  else if (operation && !operation.ok && operation.done) {
    detail = errorText(operation.code, operation.detail);
  }
  const away = state === "away";
  // Sin dirección de casa no se puede afirmar que se esté fuera.
  const label = away && status?.vpn?.at_home === null ? t("state_vpn_closed") : undefined;
  const apps = host.apps.filter((a) => !a.hidden);

  return (
    <>
      <UpdateSection />
      <PanelSection>
        {hosts.length > 1 && (
          <PanelSectionRow>
            <DropdownItem
              label={t("host")}
              rgOptions={hosts.map((h) => ({ data: h.uuid, label: h.name }))}
              selectedOption={selected}
              onChange={(option) => {
                setSelected(option.data);
                api.setPref("selected", option.data).catch(failed);
              }}
            />
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <Field focusable label={t("status")} description={detail}>
            {label ?? stateText(state, status?.game)}
          </Field>
        </PanelSectionRow>
        <PanelSectionRow>
          {away ? (
            <ButtonItem layout="below" onClick={() => flows.connectVpn(host).catch(failed)}>
              {t("vpn_connect")}
            </ButtonItem>
          ) : (
            <ButtonItem
              layout="below"
              disabled={state !== "off"}
              onClick={() => flows.powerOn(host).catch(failed)}
            >
              {t("power_on")}
            </ButtonItem>
          )}
        </PanelSectionRow>
        {status?.vpn?.ours && status.vpn.active && (
          <PanelSectionRow>
            <ButtonItem
              layout="below"
              disabled={working || flows.active || ourSessionOpen()}
              onClick={() => flows.disconnectVpn(host).catch(failed)}
            >
              {t("vpn_disconnect")}
            </ButtonItem>
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          {/* También sin respuesta: una orden propia puede tener que abrir antes una VPN. */}
          <ButtonItem
            layout="below"
            disabled={working}
            onClick={() => flows.powerOff(host).catch(failed)}
          >
            {t("power_off")}
          </ButtonItem>
        </PanelSectionRow>
        {(waiting || state === "booting") && (
          <PanelSectionRow>
            <ButtonItem
              layout="below"
              onClick={() => {
                const done = waiting ? flows.cancelLaunch() : api.cancelOperation(host.uuid);
                done.catch(failed);
              }}
            >
              {t("cancel_launch")}
            </ButtonItem>
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={() => flows.play(host, null).catch(failed)}>
            {t("open_moonlight")}
          </ButtonItem>
        </PanelSectionRow>
      </PanelSection>
      <PanelSection title={t("games")}>
        {apps.length === 0 && (
          <PanelSectionRow>
            <Field focusable>{t("no_games")}</Field>
          </PanelSectionRow>
        )}
        {apps.map((app) => (
          <PanelSectionRow key={app.id}>
            <ButtonItem layout="below" onClick={() => flows.play(host, app).catch(failed)}>
              {app.name}
            </ButtonItem>
          </PanelSectionRow>
        ))}
      </PanelSection>
      <PanelSection>
        <PanelSectionRow>
          <ButtonItem layout="below" onClick={openSettings}>
            {t("settings")}
          </ButtonItem>
        </PanelSectionRow>
      </PanelSection>
    </>
  );
}
