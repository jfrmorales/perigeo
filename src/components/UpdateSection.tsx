// La sección «hay versión nueva» del menú de acceso rápido.

import { useQuickAccessVisible } from "@decky/api";
import { ButtonItem, Field, Navigation, PanelSection, PanelSectionRow } from "@decky/ui";
import { useEffect, useState } from "react";
import * as api from "../lib/api";
import { t } from "../lib/i18n";
import { flows, notify, ourSessionOpen } from "../lib/steam";
import type { Release } from "../lib/types";
import * as updater from "../lib/updater";

/** Actualizar recarga el plugin: cortaría lo que esté a medias. */
async function somethingRunning(): Promise<boolean> {
  return flows.active || ourSessionOpen() || (await api.isBusy());
}

export function UpdateSection() {
  const visible = useQuickAccessVisible();
  const [release, setRelease] = useState<Release | null>(null);
  const [busy, setBusy] = useState(true);
  const [installing, setInstalling] = useState(false);

  useEffect(() => {
    if (visible) void updater.check().then(setRelease);
  }, [visible]);

  useEffect(() => {
    if (!visible || !release) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try {
        const next = await somethingRunning();
        if (!stopped) setBusy(next);
      } catch (error) {
        console.error("[Perigeo]", error);
      }
      if (!stopped) timer = setTimeout(poll, 2000);
    };
    void poll();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [visible, release]);

  if (!release) return null;

  const update = async () => {
    setInstalling(true);
    try {
      // Se vuelve a mirar: el botón puede llevar un rato pintado.
      if (await somethingRunning()) setBusy(true);
      else if (!(await updater.install(release))) {
        notify(t("toast_update_manual", { url: release.url }));
      }
    } catch (error) {
      console.error("[Perigeo]", error);
      notify(t("toast_update_manual", { url: release.url }));
    } finally {
      setInstalling(false);
    }
  };

  return (
    <PanelSection>
      <PanelSectionRow>
        <Field focusable>{t("update_available", { version: release.version })}</Field>
      </PanelSectionRow>
      {release.artifact && release.hash && (
        <PanelSectionRow>
          <ButtonItem layout="below" disabled={busy || installing} onClick={update}>
            {t("update_button")}
          </ButtonItem>
        </PanelSectionRow>
      )}
      <PanelSectionRow>
        <ButtonItem
          layout="below"
          onClick={() => {
            Navigation.CloseSideMenus();
            Navigation.NavigateToExternalWeb(release.url);
          }}
        >
          {t("update_notes")}
        </ButtonItem>
      </PanelSectionRow>
    </PanelSection>
  );
}
