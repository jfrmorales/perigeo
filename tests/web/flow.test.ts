import { describe, expect, it } from "vitest";
import { Answer, Deps, Flows, Question } from "../../src/lib/flow";
import type { Config, Host, Operation, State, Status } from "../../src/lib/types";

const host: Host = {
  uuid: "u",
  name: "pc-juegos",
  mac: "",
  moonlight_name: "pc-juegos",
  addresses: [{ host: "192.0.2.10", port: 47989 }],
  apps: [],
};
const app = { id: 1, name: "Juego", hidden: false };
const op = (change: Partial<Operation> = {}): Operation => ({
  kind: "on",
  done: false,
  ok: false,
  code: "",
  detail: "",
  ...change,
});
const status = (state: State, operation: Operation | null = null): Status => ({
  state,
  game: null,
  host: null,
  port: null,
  operation,
});

const config = (ask = true): Config => ({
  power_on: {
    method: "wol",
    mac: "",
    broadcast: "",
    port: 9,
    command: [],
    user: "",
    address: "",
    ssh_port: 22,
    key: "",
    remote_command: "",
  },
  vpn: { kind: "nm", connection: "", home: "" },
  power_off: { method: "ssh", user: "", address: "", port: 22, key: "", remote_command: "", command: [] },
  ask_off_after: ask,
  after_session: { command: ["cerrar-vpn"] },
});

/** `states` se consume en orden; el último se repite. */
function setup(states: Status[], answer: Answer = "cancel", change: Partial<Deps> = {}) {
  const log: string[] = [];
  const questions: Question[] = [];
  const vpn = { open: false };
  const ok = { ok: true, code: "", detail: "" };
  const flows = new Flows({
    status: async () => (states.length > 1 ? states.shift()! : states[0]),
    powerOn: async () => (log.push("on"), op()),
    powerOff: async () => (log.push("off"), op({ kind: "off", done: true, ok: true })),
    cancel: async () => void log.push("cancel"),
    ask: async (q) => (questions.push(q), answer),
    launch: async (_h, a) => (log.push(`launch:${a?.name ?? "-"}`), true),
    config: async () => config(),
    runAfterSession: async () => (log.push("after"), { ok: true, code: "", detail: "" }),
    vpnOpen: async () => (log.push("vpn:open"), (vpn.open = true), ok),
    vpnClose: async () => {
      if (vpn.open) log.push("vpn:close");
      vpn.open = false;
      return ok;
    },
    sessionOpen: () => false,
    notify: (m) => void log.push(`notify:${m}`),
    busy: () => false,
    sleep: async () => {},
    ...change,
  });
  return { flows, log, questions, vpn };
}

const booted = () => [status("off"), status("booting", op()), status("ready", op())];

describe("lanzar", () => {
  it("con el equipo listo no pregunta", async () => {
    const s = setup([status("ready")]);
    await s.flows.play(host, app);
    expect(s.questions).toEqual([]);
    expect(s.log).toEqual(["launch:Juego"]);
  });
  it("apagado y sin respuesta afirmativa no enciende nada", async () => {
    const s = setup([status("off")]);
    await s.flows.play(host, app);
    await s.flows.play(host, null);
    expect(s.questions).toHaveLength(2);
    expect(s.log).toEqual([]);
    expect(s.flows.waiting).toBeNull();
  });
  it("Moonlight sin encender", async () => {
    const s = setup([status("off")], "skip");
    await s.flows.play(host, null);
    expect(s.log).toEqual(["launch:-"]);
  });
  it("enciende, espera y lanza", async () => {
    const s = setup(booted(), "power");
    await s.flows.play(host, app);
    expect(s.log).toEqual(["on", "launch:Juego"]);
  });
  it("si ya está arrancando espera sin preguntar", async () => {
    const s = setup([status("booting", op()), status("ready", op())]);
    await s.flows.play(host, app);
    expect(s.log).toEqual(["launch:Juego"]);
    expect(s.questions).toEqual([]);
  });
  it("avisa si no llega a responder", async () => {
    const failed = status("off", op({ done: true, code: "no_responde" }));
    const s = setup([status("off"), failed], "power");
    await s.flows.play(host, app);
    expect(s.log).toEqual(["on", "notify:The PC is not responding"]);
  });
  it("no se mete delante de otro juego", async () => {
    const s = setup(booted(), "power", { busy: () => true });
    await s.flows.play(host, app);
    expect(s.log).toEqual(["on", "notify:pc-juegos is ready"]);
  });
  it("cancelar la espera no lanza nada", async () => {
    const ref: { flows?: Flows } = {};
    const s = setup([status("off"), status("booting", op())], "power", {
      sleep: async () => ref.flows!.cancelLaunch(),
    });
    ref.flows = s.flows;
    await s.flows.play(host, app);
    expect(s.log).toEqual(["on", "cancel"]);
  });
  it("dos toques seguidos hacen una sola pregunta", async () => {
    const s = setup([status("off")]);
    await Promise.all([s.flows.play(host, app), s.flows.play(host, app)]);
    expect(s.questions).toHaveLength(1);
  });
});

describe("encender desde el menú", () => {
  it("pregunta y por defecto no enciende", async () => {
    const s = setup([status("off")]);
    await s.flows.powerOn(host);
    expect(s.questions.map((q) => q.kind)).toEqual(["wake"]);
    expect(s.log).toEqual([]);
  });
  it("enciende si se confirma", async () => {
    const s = setup([status("ready", op({ done: true, ok: true }))], "power");
    await s.flows.powerOn(host);
    expect(s.log).toEqual(["on", "notify:pc-juegos is on"]);
  });
});

describe("apagar", () => {
  it("siempre pregunta y por defecto no apaga", async () => {
    const s = setup([status("playing")]);
    await s.flows.powerOff(host);
    await s.flows.afterSession(host);
    expect(s.questions.map((q) => [q.kind, q.playing])).toEqual([
      ["off", true],
      ["after", true],
    ]);
    expect(s.log).toEqual(["after"]);
  });
  it("apaga si se confirma", async () => {
    const s = setup([status("ready")], "power");
    await s.flows.powerOff(host);
    expect(s.log).toEqual(["off", "notify:pc-juegos is off"]);
  });
  it("tras jugar, si no responde no pregunta", async () => {
    const s = setup([status("off")], "power");
    await s.flows.afterSession(host);
    expect(s.questions).toEqual([]);
  });
});

describe("orden al terminar", () => {
  it("corre después del apagado", async () => {
    const running = op({ kind: "off" });
    const states = [
      status("ready"),
      status("powering_off", running),
      status("off", op({ kind: "off", done: true, ok: true })),
    ];
    const s = setup(states, "power", {
      powerOff: async () => (s.log.push("off"), running),
      sleep: async () => void s.log.push("sleep"),
    });
    await s.flows.afterSession(host);
    expect(s.log).toEqual(["off", "sleep", "sleep", "notify:pc-juegos is off", "after"]);
    expect(s.flows.active).toBe(false);
  });
  it("corre sin pregunta y con el PC sin responder", async () => {
    const quiet = setup([status("ready")], "power", { config: async () => config(false) });
    await quiet.flows.afterSession(host);
    expect(quiet.questions).toEqual([]);
    expect(quiet.log).toEqual(["after"]);
    const off = setup([status("off")]);
    await off.flows.afterSession(host);
    expect(off.log).toEqual(["after"]);
  });
  it("corre aunque falle el estado", async () => {
    const s = setup([], "cancel", { status: async () => Promise.reject(new Error("x")) });
    await expect(s.flows.afterSession(host)).rejects.toThrow("x");
    expect(s.log).toEqual(["after"]);
  });
  it("no corre si entretanto se ha abierto otra sesión", async () => {
    const s = setup([status("ready")], "cancel", {
      ask: async () => {
        await s.flows.play(host, app);
        return "cancel";
      },
    });
    await s.flows.afterSession(host);
    expect(s.log).toEqual(["launch:Juego"]);
  });
  it("no corre con un lanzamiento esperando", async () => {
    let release = () => {};
    const s = setup([status("off")], "cancel", {
      ask: async (q) => {
        if (q.kind === "on") await new Promise<void>((resolve) => (release = resolve));
        return "cancel";
      },
    });
    const playing = s.flows.play(host, app);
    await s.flows.afterSession(host);
    expect(s.log).toEqual([]);
    release();
    await playing;
  });
  it("no corre si se está encendiendo", async () => {
    const s = setup([status("booting", op())]);
    await s.flows.afterSession(host);
    expect(s.log).toEqual([]);
  });
  it("lanzar espera a que termine", async () => {
    let finish = () => {};
    const s = setup([status("ready")], "cancel", {
      config: async () => config(false),
      runAfterSession: () =>
        new Promise((resolve) => {
          finish = () => (s.log.push("after"), resolve({ ok: true, code: "", detail: "" }));
        }),
    });
    const ending = s.flows.afterSession(host);
    await new Promise((resolve) => setTimeout(resolve));
    const playing = s.flows.play(host, app);
    await new Promise((resolve) => setTimeout(resolve));
    expect(s.log).toEqual([]);
    finish();
    await Promise.all([ending, playing]);
    expect(s.log).toEqual(["after", "launch:Juego"]);
  });
  it("avisa si falla", async () => {
    const s = setup([status("off")], "cancel", {
      runAfterSession: async () => ({ ok: false, code: "orden_fallo", detail: "sin VPN" }),
    });
    await s.flows.afterSession(host);
    expect(s.log).toEqual(["notify:The command run when you finish failed. The command failed: sin VPN"]);
  });
});

describe("VPN", () => {
  const away = () => status("away");
  const done = op({ kind: "off", done: true, ok: true });

  it("sin confirmar no se conecta", async () => {
    const s = setup([away()]);
    await s.flows.play(host, app);
    await s.flows.connectVpn(host);
    expect(s.questions.map((q) => q.kind)).toEqual(["vpn", "vpn"]);
    expect(s.log).toEqual([]);
  });
  it("Moonlight sin VPN no conecta", async () => {
    const s = setup([away()], "skip");
    await s.flows.play(host, null);
    expect(s.log).toEqual(["launch:-"]);
  });
  it("conecta, enciende y lanza", async () => {
    const off = Array.from({ length: 8 }, () => status("off"));
    const s = setup([away(), ...off, status("ready", op())], "power");
    await s.flows.play(host, app);
    expect(s.questions.map((q) => q.kind)).toEqual(["vpn", "on"]);
    expect(s.log).toEqual(["vpn:open", "on", "launch:Juego"]);
  });
  it("si el PC ya responde no pregunta por el encendido", async () => {
    const s = setup([away(), status("off"), status("ready")], "power");
    await s.flows.play(host, app);
    expect(s.log).toEqual(["vpn:open", "launch:Juego"]);
  });
  it("cancelar el encendido cierra la VPN", async () => {
    const s = setup([away(), status("off")], "power", {
      ask: async (q) => (q.kind === "vpn" ? "power" : "cancel"),
    });
    await s.flows.play(host, app);
    expect(s.log).toEqual(["vpn:open", "vpn:close"]);
  });
  it("cancelar mientras se espera al PC cierra la VPN", async () => {
    const ref: { flows?: Flows } = {};
    const s = setup([away(), status("off")], "power", {
      sleep: async () => ref.flows!.cancelLaunch(),
    });
    ref.flows = s.flows;
    await s.flows.play(host, app);
    expect(s.log).toEqual(["vpn:open", "cancel", "vpn:close"]);
  });
  it("cancelar mientras se conecta la cierra", async () => {
    const s = setup([away()], "power", {
      vpnOpen: async () => {
        s.log.push("vpn:open");
        s.vpn.open = true;
        await s.flows.cancelLaunch();
        return { ok: true, code: "", detail: "" };
      },
    });
    await s.flows.play(host, app);
    expect(s.log).toEqual(["vpn:open", "cancel", "vpn:close"]);
  });
  it("si el encendido falla la cierra", async () => {
    const failed = status("off", op({ done: true, code: "no_responde" }));
    const s = setup([away(), status("booting", op()), failed], "power");
    await s.flows.play(host, app);
    expect(s.log).toEqual(["vpn:open", "notify:The PC is not responding", "vpn:close"]);
  });
  it("si no se puede conectar avisa y no sigue", async () => {
    const s = setup([away()], "power", {
      vpnOpen: async () => ({ ok: false, code: "vpn_sin_permiso", detail: "" }),
    });
    await s.flows.play(host, app);
    expect(s.log).toEqual(["notify:Not allowed to control the VPN"]);
  });
  it("con otro juego delante se queda abierta", async () => {
    const s = setup([away(), status("ready")], "power", { busy: () => true });
    await s.flows.play(host, app);
    expect(s.log).toEqual(["vpn:open", "notify:pc-juegos is ready"]);
  });
  it("conectada a mano se queda abierta", async () => {
    const s = setup([away()], "power");
    await s.flows.connectVpn(host);
    expect(s.log).toEqual(["vpn:open", "notify:VPN connected"]);
    expect(s.flows.active).toBe(false);
  });
  it("al terminar se cierra lo último", async () => {
    const s = setup([status("ready"), status("off", done)], "power");
    s.vpn.open = true;
    await s.flows.afterSession(host);
    expect(s.log).toEqual(["off", "notify:pc-juegos is off", "after", "vpn:close"]);
  });
  it("al terminar se cierra aunque falle la orden", async () => {
    const s = setup([status("off")], "cancel", {
      runAfterSession: async () => Promise.reject(new Error("x")),
    });
    s.vpn.open = true;
    await expect(s.flows.afterSession(host)).rejects.toThrow("x");
    expect(s.log).toEqual(["vpn:close"]);
  });
  it("al terminar no se cierra si se ha abierto otra sesión", async () => {
    const s = setup([status("ready")], "cancel", {
      ask: async () => {
        await s.flows.play(host, app);
        return "cancel";
      },
    });
    s.vpn.open = true;
    await s.flows.afterSession(host);
    expect(s.log).toEqual(["launch:Juego"]);
  });
  it("apagar desde el menú la cierra al acabar", async () => {
    const s = setup([status("ready")], "power");
    s.vpn.open = true;
    await s.flows.powerOff(host);
    expect(s.log).toEqual(["off", "notify:pc-juegos is off", "vpn:close"]);
  });
  it("un apagado fallido o una sesión abierta la dejan", async () => {
    const failed = setup([status("ready")], "power", {
      powerOff: async () => op({ kind: "off", done: true, code: "vpn_caida" }),
    });
    failed.vpn.open = true;
    await failed.flows.powerOff(host);
    expect(failed.log).toHaveLength(1);
    const session = setup([status("ready")], "power", { sessionOpen: () => true });
    session.vpn.open = true;
    await session.flows.powerOff(host);
    await session.flows.disconnectVpn(host);
    expect(session.log).not.toContain("vpn:close");
  });
  it("el botón desconecta", async () => {
    const s = setup([status("off")]);
    s.vpn.open = true;
    await s.flows.disconnectVpn(host);
    expect(s.log).toEqual(["vpn:close"]);
  });
});
