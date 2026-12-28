// Ajustes a pantalla completa, con una página por equipo.

import {
  ButtonItem,
  DialogBody,
  DialogControlsSection,
  DialogControlsSectionHeader,
  DropdownItem,
  Field,
  SidebarNavigation,
  TextField,
  ToggleField,
} from "@decky/ui";
import { useEffect, useState } from "react";
import * as api from "../lib/api";
import { joinArgs, splitArgs } from "../lib/args";
import { errorText, t } from "../lib/i18n";
import { notify } from "../lib/steam";
import type { Config, Host } from "../lib/types";

export const SETTINGS_ROUTE = "/perigeo/settings";

function Text(props: { label: string; description?: string; value: string; onChange(v: string): void }) {
  return (
    <TextField
      label={props.label}
      description={props.description}
      value={props.value}
      onChange={(event) => props.onChange(event.target.value)}
    />
  );
}

function HostSettings({ host, onSaved }: { host: Host; onSaved(): void }) {
  const [config, setConfig] = useState<Config | null>(null);
  // Las órdenes se editan como texto y se trocean al guardar.
  const [onCommand, setOnCommand] = useState("");
  const [offCommand, setOffCommand] = useState("");
  const [afterCommand, setAfterCommand] = useState("");

  useEffect(() => {
    api
      .getConfig(host.uuid)
      .then((loaded) => {
        setConfig(loaded);
        setOnCommand(joinArgs(loaded.power_on.command));
        setOffCommand(joinArgs(loaded.power_off.command));
        setAfterCommand(joinArgs(loaded.after_session.command));
      })
      .catch((error) => notify(errorText("interno", String(error))));
  }, [host.uuid]);

  if (!config) return null;
  const on = config.power_on;
  const off = config.power_off;
  const setOn = (change: Partial<Config["power_on"]>) =>
    setConfig({ ...config, power_on: { ...on, ...change } });
  const setOff = (change: Partial<Config["power_off"]>) =>
    setConfig({ ...config, power_off: { ...off, ...change } });
  const port = (value: string) => Number(value.replace(/\D/g, "")) || 0;

  const save = async () => {
    const onArgs = splitArgs(onCommand);
    const offArgs = splitArgs(offCommand);
    const afterArgs = splitArgs(afterCommand);
    if (!onArgs || !offArgs || !afterArgs) {
      notify(t("toast_bad_command"));
      return;
    }
    try {
      await api.setConfig(host.uuid, {
        ...config,
        power_on: { ...on, command: onArgs },
        power_off: { ...off, command: offArgs },
        after_session: { command: afterArgs },
      });
      notify(t("toast_saved"));
      onSaved();
    } catch (error) {
      notify(errorText("interno", String(error)));
    }
  };

  const command = (value: string, onChange: (v: string) => void, help = t("set_command_help")) => (
    <Text label={t("set_command")} description={help} value={value} onChange={onChange} />
  );

  return (
    <DialogBody>
      <DialogControlsSection>
        <Text
          label={t("set_name", { name: host.moonlight_name })}
          description={t("set_name_help")}
          value={config.name}
          onChange={(name) => setConfig({ ...config, name })}
        />
      </DialogControlsSection>
      <DialogControlsSection>
        <DialogControlsSectionHeader>{t("set_on")}</DialogControlsSectionHeader>
        <DropdownItem
          label={t("set_method")}
          rgOptions={[
            { data: "wol", label: t("set_wol") },
            { data: "orden", label: t("set_command") },
          ]}
          selectedOption={on.method}
          onChange={(option) => setOn({ method: option.data })}
        />
        {on.method === "wol" ? (
          <>
            <Text
              label={t("set_mac", { mac: host.mac || "—" })}
              value={on.mac}
              onChange={(mac) => setOn({ mac })}
            />
            <Text
              label={t("set_broadcast")}
              value={on.broadcast}
              onChange={(broadcast) => setOn({ broadcast })}
            />
            <Text
              label={t("set_wol_port")}
              value={String(on.port || "")}
              onChange={(value) => setOn({ port: port(value) })}
            />
          </>
        ) : (
          command(onCommand, setOnCommand)
        )}
      </DialogControlsSection>
      <DialogControlsSection>
        <DialogControlsSectionHeader>{t("set_off")}</DialogControlsSectionHeader>
        <DropdownItem
          label={t("set_method")}
          rgOptions={[
            { data: "ssh", label: t("set_ssh") },
            { data: "orden", label: t("set_command") },
          ]}
          selectedOption={off.method}
          onChange={(option) => setOff({ method: option.data })}
        />
        {off.method === "ssh" ? (
          <>
            <Text label={t("set_user")} value={off.user} onChange={(user) => setOff({ user })} />
            <Text
              label={t("set_address")}
              value={off.address}
              onChange={(address) => setOff({ address })}
            />
            <Text
              label={t("set_ssh_port")}
              value={String(off.port || "")}
              onChange={(value) => setOff({ port: port(value) })}
            />
            <Text label={t("set_key")} value={off.key} onChange={(key) => setOff({ key })} />
            <Text
              label={t("set_remote")}
              value={off.remote_command}
              onChange={(remote_command) => setOff({ remote_command })}
            />
          </>
        ) : (
          command(offCommand, setOffCommand)
        )}
      </DialogControlsSection>
      <DialogControlsSection>
        <DialogControlsSectionHeader>{t("set_after")}</DialogControlsSectionHeader>
        {command(afterCommand, setAfterCommand, t("set_after_help"))}
        <ToggleField
          label={t("set_ask_after")}
          checked={config.ask_off_after}
          onChange={(ask_off_after) => setConfig({ ...config, ask_off_after })}
        />
        <ButtonItem layout="below" onClick={save}>
          {t("save")}
        </ButtonItem>
      </DialogControlsSection>
    </DialogBody>
  );
}

/** Ajustes que no son de un equipo. */
function GeneralSettings() {
  const [check, setCheck] = useState<boolean | null>(null);

  useEffect(() => {
    api
      .getPrefs()
      .then((prefs) => setCheck(prefs.check_updates))
      .catch((error) => notify(errorText("interno", String(error))));
  }, []);

  if (check === null) return null;
  return (
    <DialogBody>
      <DialogControlsSection>
        <ToggleField
          label={t("set_check_updates")}
          description={t("set_check_updates_help")}
          checked={check}
          onChange={(value) => {
            setCheck(value);
            api
              .setPref("check_updates", value)
              .catch((error) => notify(errorText("interno", String(error))));
          }}
        />
      </DialogControlsSection>
    </DialogBody>
  );
}

export function SettingsPage() {
  const [hosts, setHosts] = useState<Host[] | null>(null);

  const load = () => {
    api
      .getHosts()
      .then(setHosts)
      .catch((error) => notify(errorText("interno", String(error))));
  };
  useEffect(load, []);

  if (hosts === null) return null;
  return (
    <div style={{ marginTop: "40px", height: "calc(100% - 40px)" }}>
      <SidebarNavigation
        title="Perigeo"
        showTitle
        pages={[
          ...(hosts.length
            ? hosts.map((host) => ({
                title: host.name,
                identifier: host.uuid,
                content: <HostSettings host={host} onSaved={load} />,
              }))
            : [{ title: t("host"), identifier: "none", content: <Field focusable>{t("no_hosts")}</Field> }]),
          {
            title: t("set_general"),
            identifier: "general",
            content: <GeneralSettings />,
          },
        ]}
      />
    </div>
  );
}
