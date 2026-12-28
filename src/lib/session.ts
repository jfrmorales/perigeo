// La sesión de Moonlight que ha abierto Perigeo. Se guarda en los ajustes para
// que recargar el plugin o la interfaz de Steam a mitad de partida no la pierda.

import type { Host, SessionPref } from "./types";

export interface SessionDeps {
  load(): Promise<SessionPref | null>;
  save(value: SessionPref | null): Promise<void>;
  hosts(): Promise<Host[]>;
}

export class Session {
  private host: Host | null = null;
  /** Opciones del último lanzamiento; siguen valiendo tras `take`. */
  options = "";
  private started = false;
  private restoring: Promise<void> | null = null;

  constructor(private deps: SessionDeps) {}

  /**
   * Recupera lo guardado, una sola vez. No comprueba que la sesión siga abierta,
   * porque Steam puede tardar en decirlo: solo se usa si llega su final.
   */
  restore(): Promise<void> {
    this.restoring ??= this.read().catch((error) => console.error("[Perigeo]", error));
    return this.restoring;
  }

  private async read(): Promise<void> {
    const saved = await this.deps.load();
    if (!saved || this.started) return;
    this.options = saved.options;
    const host = (await this.deps.hosts()).find((h) => h.uuid === saved.host);
    // Un lanzamiento mientras se leía manda sobre lo guardado.
    if (host && !this.started) this.host = host;
  }

  start(host: Host, options: string): void {
    this.started = true;
    this.host = host;
    this.options = options;
    this.save({ host: host.uuid, options });
  }

  /** El equipo de la sesión que acaba de cerrarse, una sola vez. */
  take(): Host | null {
    const host = this.host;
    if (!host) return null;
    this.host = null;
    this.save(null);
    return host;
  }

  /** No poder guardarla no debe estropear el lanzamiento ni el final. */
  private save(value: SessionPref | null): void {
    this.deps.save(value).catch((error) => console.error("[Perigeo]", error));
  }
}
