/** decodeURIComponent that returns the input instead of throwing on malformed sequences (e.g. a stray %) */
export function safeDecode(value: string): string {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}
