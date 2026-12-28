import { describe, expect, it, vi } from "vitest";
import { Session } from "../../src/lib/session";
import type { Host, SessionPref } from "../../src/lib/types";

const host = (uuid: string): Host => ({
  uuid,
  name: uuid,
  moonlight_name: uuid,
  mac: "",
  addresses: [],
  apps: [],
});

/** Los ajustes sobreviven; cada `load()` es el plugin recién cargado. */
function setup() {
  const disk: { value: SessionPref | null } = { value: null };
  const deps = {
    load: async () => disk.value,
    save: async (value: SessionPref | null) => {
      disk.value = value;
    },
    hosts: async () => [host("a"), host("b")],
  };
  return { disk, deps, load: () => new Session(deps) };
}

describe("sesión abierta", () => {
  it("sobrevive a una recarga, con sus opciones, y se atiende una vez", async () => {
    const { disk, load } = setup();
    load().start(host("b"), "opciones");
    const after = load();
    await after.restore();
    expect(after.options).toBe("opciones");
    expect(after.take()?.uuid).toBe("b");
    expect(after.take()).toBeNull();
    expect(disk.value).toBeNull();
  });

  it("sin nada guardado, o con un equipo que ya no está, no hay sesión", async () => {
    const { disk, load } = setup();
    const empty = load();
    await empty.restore();
    expect(empty.take()).toBeNull();
    disk.value = { host: "z", options: "" };
    const gone = load();
    await gone.restore();
    expect(gone.take()).toBeNull();
  });

  it("un lanzamiento mientras se recupera manda sobre lo guardado", async () => {
    const { disk, load } = setup();
    disk.value = { host: "a", options: "vieja" };
    const session = load();
    const restoring = session.restore();
    session.start(host("b"), "nueva");
    await restoring;
    expect(session.options).toBe("nueva");
    expect(session.take()?.uuid).toBe("b");
  });

  it("si los ajustes fallan, funciona sin guardar", async () => {
    const log = vi.spyOn(console, "error").mockImplementation(() => {});
    const { deps } = setup();
    const broken = () => Promise.reject(new Error("no"));
    const session = new Session({ ...deps, load: broken, save: broken });
    await session.restore();
    session.start(host("a"), "");
    expect(session.take()?.uuid).toBe("a");
    await Promise.resolve();
    log.mockRestore();
  });
});
