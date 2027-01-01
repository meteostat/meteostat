/** Save a file from the browser */
export function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  // The download has started by then
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
