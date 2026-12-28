// Protección de las preguntas: la pulsación con la que se abren no cuenta, y
// pasado el plazo sin respuesta valen como «cancelar».

export const ARM_MS = 700;
export const TIMEOUT_S = 20;

export const armed = (openedAt: number, now: number): boolean => now - openedAt >= ARM_MS;

export const secondsLeft = (openedAt: number, now: number): number =>
  Math.max(0, Math.ceil(TIMEOUT_S - (now - openedAt) / 1000));
