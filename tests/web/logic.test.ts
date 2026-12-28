import { describe, expect, it } from "vitest";
import { joinArgs, splitArgs } from "../../src/lib/args";
import { base64, launchOptions, moonlightHost } from "../../src/lib/base64";
import { ARM_MS, TIMEOUT_S, armed, secondsLeft } from "../../src/lib/gate";
import { errorText, setLanguage, stateText, t, tables } from "../../src/lib/i18n";

describe("órdenes", () => {
  it("trocea con comillas y escapes", () => {
    expect(splitArgs(`a  "b c" 'd"e' f\\ g ""`)).toEqual(["a", "b c", 'd"e', "f g", ""]);
    expect(splitArgs("   ")).toEqual([]);
    expect(splitArgs('a "b')).toBeNull();
  });
  it("ida y vuelta", () => {
    const args = ["~/encender", "con espacio", 'com"illa', "barra\\", ""];
    expect(splitArgs(joinArgs(args))).toEqual(args);
  });
});

describe("idioma", () => {
  it("español, y si no inglés", () => {
    setLanguage("latam");
    expect(t("power_on")).toBe("Encender");
    setLanguage("french");
    expect(t("power_on")).toBe("Power on");
  });
  it("sustituye valores y tolera códigos desconocidos", () => {
    setLanguage("english");
    expect(stateText("playing", "X")).toBe("Playing X");
    expect(stateText("playing", "")).toBe("A game is running");
    expect(errorText("raro", "detalle")).toBe("Internal error: detalle");
  });
  it("mismos huecos en los dos idiomas", () => {
    const holes = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort();
    for (const key of Object.keys(tables.es) as (keyof typeof tables.es)[]) {
      expect(holes(tables.en[key]), key).toEqual(holes(tables.es[key]));
    }
  });
});

describe("lanzamiento", () => {
  it("opciones en base64, también con acentos", () => {
    expect(launchOptions(null)).toBe("");
    expect(launchOptions({ host: "h", app: "ñ" })).toBe(
      `PERIGEO_HOST=${base64("h")} PERIGEO_APP=w7E= %command%`,
    );
  });
  it("puerto solo si no es el normal", () => {
    expect(moonlightHost("pc-juegos", 47989)).toBe("pc-juegos");
    expect(moonlightHost("192.0.2.10", 48000)).toBe("192.0.2.10:48000");
  });
});

describe("protección de las preguntas", () => {
  it("la pulsación que abre no cuenta y el plazo acaba", () => {
    expect(armed(0, ARM_MS - 1)).toBe(false);
    expect(armed(0, ARM_MS)).toBe(true);
    expect(secondsLeft(0, 0)).toBe(TIMEOUT_S);
    expect(secondsLeft(0, TIMEOUT_S * 1000)).toBe(0);
  });
});
