import { afterEach, describe, expect, it, vi } from "vitest";
import type { Release, UpdatePrefs } from "../../src/lib/types";
import {
  checkForUpdate,
  installUpdate,
  isNewer,
  LATEST_URL,
  parseRelease,
  UpdateDeps,
} from "../../src/lib/update";

const HASH = "ab".repeat(32);
const DOWNLOAD = "https://github.com/jfrmorales/perigeo/releases/download/v0.3.0/perigeo-0.3.0.zip";
const asset = { name: "perigeo-0.3.0.zip", browser_download_url: DOWNLOAD, digest: `sha256:${HASH}` };
const json = (change: object = {}, assetChange: object = {}) => ({
  tag_name: "v0.3.0",
  prerelease: false,
  assets: [{ ...asset, ...assetChange }],
  ...change,
});
const found: Release = {
  version: "0.3.0",
  url: "https://github.com/jfrmorales/perigeo/releases/tag/v0.3.0",
  artifact: DOWNLOAD,
  hash: HASH,
};
const noButton = { ...found, artifact: null, hash: null };

afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe("parseRelease", () => {
  it("válida", () => expect(parseRelease(json())).toEqual(found));
  it("sin fichero o sin huella válida avisa sin instalar", () => {
    expect(parseRelease(json({ assets: [] }))).toEqual(noButton);
    expect(parseRelease(json({}, { name: "otro.zip" }))).toEqual(noButton);
    for (const digest of [undefined, null, HASH, "sha256:abc", `sha256:${HASH}0`, `md5:${HASH}`]) {
      expect(parseRelease(json({}, { digest }))).toEqual(noButton);
    }
  });
  it("rechaza lo demás", () => {
    expect(parseRelease(json({}, { browser_download_url: "https://example.org/p.zip" }))).toBeNull();
    for (const tag_name of ["0.3.0", "v0.3", "v0.3.0-rc1", "v00.3.0", 3]) {
      expect(parseRelease(json({ tag_name }))).toBeNull();
    }
    expect(parseRelease(json({ prerelease: true }))).toBeNull();
    expect(parseRelease(json({ draft: true }))).toBeNull();
    for (const other of [null, "x", [], {}, { message: "rate limit" }]) {
      expect(parseRelease(other)).toBeNull();
    }
  });
});

it("isNewer compara números", () => {
  expect(isNewer("0.10.0", "0.9.0")).toBe(true);
  expect(isNewer("1.0.0", "0.9.9")).toBe(true);
  expect(isNewer("0.2.0", "0.2.0")).toBe(false);
  expect(isNewer("0.1.9", "0.2.0")).toBe(false);
});

const DAY = 24 * 60 * 60;

function setup(change: Partial<UpdatePrefs> = {}, response: unknown = json()) {
  const prefs: UpdatePrefs = {
    check_updates: true,
    update_checked_at: 0,
    update_found: null,
    ...change,
  };
  const clock = { now: 10 * DAY };
  const fetch = vi.fn<UpdateDeps["fetch"]>(async () => ({ ok: true, json: async () => response }));
  const deps: UpdateDeps = {
    installed: "0.2.0",
    load: async () => ({ ...prefs }),
    save: async (key, value) => void Object.assign(prefs, { [key]: value }),
    fetch,
    now: () => clock.now,
  };
  return { deps, prefs, clock, fetch };
}

describe("checkForUpdate", () => {
  it("pide una vez al día y sigue avisando con lo guardado", async () => {
    const s = setup();
    expect(await checkForUpdate(s.deps)).toEqual(found);
    s.clock.now += DAY - 1;
    expect(await checkForUpdate(s.deps)).toEqual(found);
    expect(s.fetch).toHaveBeenCalledTimes(1);
    expect(s.fetch.mock.calls[0][0]).toBe(LATEST_URL);
    s.clock.now += 1;
    await checkForUpdate(s.deps);
    expect(s.fetch).toHaveBeenCalledTimes(2);
  });
  it("un fallo también espera al día siguiente y no borra lo hallado", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const s = setup({ update_found: found });
    s.fetch.mockRejectedValue(new Error("sin red"));
    expect(await checkForUpdate(s.deps)).toEqual(found);
    await checkForUpdate(s.deps);
    s.clock.now += DAY;
    s.fetch.mockResolvedValue({ ok: false, json: async () => ({}) });
    expect(await checkForUpdate(s.deps)).toEqual(found);
    expect(s.fetch).toHaveBeenCalledTimes(2);
  });
  it("una fecha futura cuenta como caducada", async () => {
    const s = setup({ update_checked_at: 100 * DAY });
    await checkForUpdate(s.deps);
    expect(s.fetch).toHaveBeenCalledTimes(1);
    expect(s.prefs.update_checked_at).toBe(10 * DAY);
  });
  it("se rinde a los 10 s", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    vi.useFakeTimers();
    const s = setup();
    s.fetch.mockReturnValue(new Promise(() => {}));
    const result = checkForUpdate(s.deps);
    await vi.advanceTimersByTimeAsync(10_000);
    expect(await result).toBeNull();
    expect(s.fetch.mock.calls[0][1].signal.aborted).toBe(true);
  });
  it("desactivado no hace ninguna petición", async () => {
    const s = setup({ check_updates: false, update_found: found });
    expect(await checkForUpdate(s.deps)).toBeNull();
    expect(s.fetch).not.toHaveBeenCalled();
  });
  it("no avisa de la instalada ni se fía de lo guardado", async () => {
    const now = { update_checked_at: 10 * DAY };
    const same = setup({ ...now, update_found: { ...found, version: "0.2.0" } });
    expect(await checkForUpdate(same.deps)).toBeNull();
    const bad = setup({ ...now, update_found: { ...found, artifact: "https://example.org/p.zip" } });
    expect(await checkForUpdate(bad.deps)).toEqual(noButton);
  });
});

describe("installUpdate", () => {
  it("llama al instalador de Decky con la huella", async () => {
    const install = vi.fn(async () => {});
    const callable = vi.fn(() => install);
    expect(await installUpdate(found, { callable })).toBe(true);
    expect(callable).toHaveBeenCalledWith("utilities/install_plugin");
    expect(install).toHaveBeenCalledWith(DOWNLOAD, "Perigeo", "0.3.0", HASH, 2);
  });
  it("sin huella, sin Decky o si falla, no instala", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const callable = vi.fn(() => async () => Promise.reject(new Error("x")));
    expect(await installUpdate(noButton, { callable })).toBe(false);
    expect(callable).not.toHaveBeenCalled();
    expect(await installUpdate(found, undefined)).toBe(false);
    expect(await installUpdate(found, { callable })).toBe(false);
  });
});
