import { callable } from "@decky/api";
import type {
  Config,
  Host,
  Operation,
  Outcome,
  Prefs,
  Status,
  VpnConnections,
  VpnReport,
} from "./types";

export const getHosts = callable<[], Host[]>("get_hosts");
export const getPrefs = callable<[], Prefs>("get_prefs");
export const setPref = callable<[key: keyof Prefs, value: Prefs[keyof Prefs]], void>("set_pref");
export const getConfig = callable<[uuid: string], Config>("get_config");
export const setConfig = callable<[uuid: string, config: Config], string>("set_config");
export const getStatus = callable<[uuid: string], Status>("get_status");
export const powerOn = callable<[uuid: string], Operation>("power_on");
export const powerOff = callable<[uuid: string], Operation>("power_off");
export const cancelOperation = callable<[uuid: string], void>("cancel");
export const runAfterSession = callable<[uuid: string], Outcome>("run_after_session");
export const vpnList = callable<[], VpnConnections>("vpn_list");
export const vpnTest = callable<[config: Config], VpnReport>("vpn_test");
export const vpnOpen = callable<[uuid: string], Outcome>("vpn_open");
export const vpnClose = callable<[uuid: string], Outcome>("vpn_close");
export const isBusy = callable<[], boolean>("is_busy");
export const getLauncher = callable<[], string>("get_launcher");
