// Qué pasa al lanzar algo y al terminar de jugar. Sin Steam ni React: todo lo
// de fuera entra por `Deps`, para poder probarlo.

import type { App, Host, Operation, Status } from "./types";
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
  launch(host: Host, app: App | null, status: Status): Promise<void>;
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

  constructor(private deps: Deps) {}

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
      let status = await this.deps.status(host.uuid);
      let waited = false;
      if (!reachable(status)) {
        // Si ya está arrancando, el encendido se confirmó antes: solo se espera.
        if (status.state !== "booting") {
          const answer = await this.deps.ask({ kind: "on", host, game: app?.name });
          if (pending.cancelled || answer === "cancel") return;
          if (answer === "skip") {
            if (!app) await this.deps.launch(host, null, status);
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
      await this.deps.launch(host, app, status);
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

  /** Al cerrarse Moonlight. */
  async afterSession(host: Host): Promise<void> {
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
