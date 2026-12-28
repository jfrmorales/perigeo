import { definePlugin } from "@decky/api";
import { staticClasses } from "@decky/ui";
import { Icon } from "./components/Icon";
import { Panel, registerSettingsRoute } from "./components/Panel";
import { setLanguage } from "./lib/i18n";
import { loadShortcutId } from "./lib/shortcut";
import { flows, watchSessionEnd } from "./lib/steam";

export default definePlugin(() => {
  SteamClient.Settings.GetCurrentLanguage()
    .then(setLanguage)
    .catch((error) => console.error("[Perigeo]", error));
  loadShortcutId().catch((error) => console.error("[Perigeo]", error));
  const removeRoute = registerSettingsRoute();
  const unwatch = watchSessionEnd();

  return {
    name: "Perigeo",
    titleView: <div className={staticClasses.Title}>Perigeo</div>,
    content: <Panel />,
    icon: <Icon />,
    onDismount() {
      flows.cancelLaunch().catch(() => {});
      unwatch();
      removeRoute();
    },
  };
});
