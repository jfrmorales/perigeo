// Qué pasa al lanzar algo y al terminar de jugar. Sin Steam ni React: todo lo
// de fuera entra por `Deps`, para poder probarlo.

import type { App, Config, Host, Operation, Outcome, Status } from "./types";
import { errorText, t } from "./i18n";

export type Answer = "cancel" | "power" | "skip";

export interface Question {
  /** `on`: hace falta para lanzar algo; `wake`: encender sin más, desde el menú. */
  kind: "on" | "wake" | "off" | "after";
  host: Host;
  /** Nombre del juego que se quiere lanzar, o del que está abierto. */
  game?: string | null;
  playing?: boolean;
}

export interface Deps {
  status(uuid: string): Promise<Status>;
  powerOn(uuid: string): Promise<Operation>;
  powerOff(uuid: string): Promise<Operation>;
  cancel(uuid: string): Promise<void>;
  /** Debe resolver "cancel" si no se responde. */
  ask(question: Question): Promise<Answer>;
  /** `true` si ha abierto la sesión. */
  launch(host: Host, app: App | null, status: Status): Promise<boolean>;
  config(uuid: string): Promise<Config>;
  /** La orden «al terminar»; si no hay ninguna, no hace nada. */
  runAfterSession(uuid: string): Promise<Outcome>;
  notify(message: string): void;
  /** Hay un juego en marcha en la Deck: no se le pone nada delante. */
  busy(): boolean;
  sleep(ms: number): Promise<void>;
}

const POLL_MS = 2000;

const reachable = (s: Status) => s.state === "ready" || s.state === "playing";

export class Flows {
  private pending: { uuid: string; cancelled: boolean } | null = null;
  private listeners = new Set<() => void>();

  /** Sesiones abiertas desde que se cargó el plugin. */
  private launched = 0;
  /** Finales de sesión que aún se están atendiendo. */
  private ending = 0;
  /** La orden «al terminar» en curso: nada se abre ni se enciende mientras. */
  private closing: Promise<void> = Promise.resolve();

  constructor(private deps: Deps) {}

  /** Hay algo a medias. */
  get active(): boolean {
    return this.pending !== null || this.ending > 0;
  }

  private async launch(host: Host, app: App | null, status: Status): Promise<void> {
    if (await this.deps.launch(host, app, status)) this.launched++;
  }

  /** uuid del equipo por el que se está esperando para lanzar, si lo hay. */
  get waiting(): string | null {
    return this.pending?.uuid ?? null;
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private setPending(value: { uuid: string; cancelled: boolean } | null) {
    this.pending = value;
    this.listeners.forEach((l) => l());
  }

  async cancelLaunch(): Promise<void> {
    const pending = this.pending;
    if (!pending) return;
    pending.cancelled = true;
    this.setPending(null);
    await this.deps.cancel(pending.uuid);
  }

  /** Lanzar un juego (`app`) o Moonlight a secas (`null`). */
  async play(host: Host, app: App | null): Promise<void> {
    if (this.pending) {
      this.deps.notify(t("toast_busy"));
      return;
    }
    // Se reserva antes de cualquier espera: dos toques seguidos no abren dos preguntas.
    const pending = { uuid: host.uuid, cancelled: false };
    this.setPending(pending);
    try {
      await this.closing;
      let status = await this.deps.status(host.uuid);
      if (pending.cancelled) return;
      let waited = false;
      if (!reachable(status)) {
        // Si ya está arrancando, el encendido se confirmó antes: solo se espera.
        if (status.state !== "booting") {
          const answer = await this.deps.ask({ kind: "on", host, game: app?.name });
          if (pending.cancelled || answer === "cancel") return;
          if (answer === "skip") {
            if (!app) await this.launch(host, null, status);
            return;
          }
          const operation = await this.deps.powerOn(host.uuid);
          if (operation.done && !operation.ok) {
            this.deps.notify(errorText(operation.code, operation.detail));
            return;
          }
        }
        const result = await this.waitFor(host.uuid, () => pending.cancelled);
        if (!result) return;
        status = result;
        waited = true;
        if (!reachable(status)) {
          const operation = status.operation;
          this.deps.notify(errorText(operation?.code || "no_responde", operation?.detail));
          return;
        }
      }
      if (waited && this.deps.busy()) {
        this.deps.notify(t("toast_ready", { host: host.name }));
        return;
      }
      await this.launch(host, app, status);
    } finally {
      if (this.pending === pending) this.setPending(null);
    }
  }

  /** Espera a que acabe la operación. `null` si se ha cancelado. */
  private async waitFor(uuid: string, cancelled: () => boolean): Promise<Status | null> {
    for (;;) {
      const status = await this.deps.status(uuid);
      if (cancelled()) return null;
      if (reachable(status) || !status.operation || status.operation.done) {
        return status.operation?.code === "cancelado" ? null : status;
      }
      await this.deps.sleep(POLL_MS);
      if (cancelled()) return null;
    }
  }

  /** Encender desde el menú: también pregunta, por si el toque es accidental. */
  async powerOn(host: Host): Promise<void> {
    if ((await this.deps.ask({ kind: "wake", host })) !== "power") return;
    await this.closing;
    await this.run(host, () => this.deps.powerOn(host.uuid), "toast_on");
  }

  /** Apagar desde el menú: siempre pregunta. */
  async powerOff(host: Host): Promise<void> {
    const status = await this.deps.status(host.uuid);
    const answer = await this.deps.ask({
      kind: "off",
      host,
      game: status.game,
      playing: status.state === "playing",
    });
    if (answer !== "power") return;
    await this.run(host, () => this.deps.powerOff(host.uuid), "toast_off");
  }

  /** Al cerrarse Moonlight: la pregunta, el apagado y después la orden «al terminar». */
  async afterSession(host: Host): Promise<void> {
    const launched = this.launched;
    this.ending++;
    try {
      try {
        if ((await this.deps.config(host.uuid)).ask_off_after) await this.offerPowerOff(host);
      } finally {
        await this.finish(host, launched);
      }
    } finally {
      this.ending--;
    }
  }

  private async offerPowerOff(host: Host): Promise<void> {
    const status = await this.deps.status(host.uuid);
    if (!reachable(status)) return;
    const answer = await this.deps.ask({
      kind: "after",
      host,
      game: status.game,
      playing: status.state === "playing",
    });
    if (answer !== "power") return;
    await this.run(host, () => this.deps.powerOff(host.uuid), "toast_off");
  }

  private async finish(host: Host, launched: number): Promise<void> {
    // Un apagado en marcha (por ejemplo, desde el menú) tiene que acabar antes.
    for (;;) {
      const operation = await this.deps.status(host.uuid).then(
        (s) => s.operation,
        () => null,
      );
      if (!operation || operation.done) break;
      // Se está encendiendo otra vez: cerrar ahora la VPN lo estropearía.
      if (operation.kind === "on") return;
      await this.deps.sleep(POLL_MS);
    }
    if (this.pending || this.launched !== launched) return;
    const run = async () => {
      const outcome = await this.deps.runAfterSession(host.uuid);
      if (!outcome.ok && outcome.code !== "cancelado") {
        const reason = errorText(outcome.code, outcome.detail);
        this.deps.notify(t("toast_after_error", { reason }));
      }
    };
    const running = run();
    this.closing = running.catch(() => {});
    await running;
  }

  private async run(host: Host, start: () => Promise<Operation>, success: "toast_on" | "toast_off") {
    let operation: Operation | null = await start();
    while (operation && !operation.done) {
      await this.deps.sleep(POLL_MS);
      operation = (await this.deps.status(host.uuid)).operation;
    }
    if (!operation) return;
    if (operation.ok) this.deps.notify(t(success, { host: host.name }));
    else if (operation.code !== "cancelado") {
      this.deps.notify(errorText(operation.code, operation.detail));
    }
  }
}
