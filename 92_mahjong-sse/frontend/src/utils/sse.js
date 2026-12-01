export function parseSseData(event) {
  try {
    return JSON.parse(event.data || '{}');
  } catch {
    return null;
  }
}
