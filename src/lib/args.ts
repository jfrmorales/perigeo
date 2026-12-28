// Una «orden» se guarda como lista de argumentos; en la interfaz se escribe en una
// sola línea con comillas, como en una terminal (pero sin variables ni tuberías).

/** `null` si hay una comilla sin cerrar. */
export function splitArgs(line: string): string[] | null {
  const args: string[] = [];
  let current: string | null = null;
  let quote = "";
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (quote) {
      if (c === quote) {
        quote = "";
      } else if (c === "\\" && quote === '"' && (line[i + 1] === '"' || line[i + 1] === "\\")) {
        current += line[++i];
      } else {
        current += c;
      }
    } else if (c === '"' || c === "'") {
      quote = c;
      current ??= "";
    } else if (c === "\\" && i + 1 < line.length) {
      current = (current ?? "") + line[++i];
    } else if (/\s/.test(c)) {
      if (current !== null) args.push(current);
      current = null;
    } else {
      current = (current ?? "") + c;
    }
  }
  if (quote) return null;
  if (current !== null) args.push(current);
  return args;
}

export function joinArgs(args: string[]): string {
  return args
    .map((a) => (/^[^\s"'\\]+$/.test(a) ? a : `"${a.replace(/["\\]/g, "\\$&")}"`))
    .join(" ");
}
