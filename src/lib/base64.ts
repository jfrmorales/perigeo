export function base64(text: string): string {
  let binary = "";
  for (const byte of new TextEncoder().encode(text)) binary += String.fromCharCode(byte);
  return btoa(binary);
}

/** Opciones de lanzamiento del acceso. Sin destino, abre Moonlight. */
export function launchOptions(target: { host: string; app: string } | null): string {
  if (!target) return "";
  return `PERIGEO_HOST=${base64(target.host)} PERIGEO_APP=${base64(target.app)} %command%`;
}

/** `host` tal como lo entiende `moonlight stream`: con puerto solo si no es el normal. */
export function moonlightHost(host: string, port: number | null): string {
  if (!port || port === 47989) return host;
  return host.includes(":") ? `[${host}]:${port}` : `${host}:${port}`;
}
