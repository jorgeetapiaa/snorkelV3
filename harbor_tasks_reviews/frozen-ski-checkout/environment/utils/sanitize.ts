const HTML_ENTITIES: Record<string, string> = {
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
};

export function sanitize(input: string): string {
  return input.replace(/[&<>"']/g, (ch) => HTML_ENTITIES[ch] ?? ch);
}

export function stripTags(input: string): string {
  return input.replace(/<[^>]*>/g, '');
}

export function truncate(input: string, maxLength: number): string {
  return input.length <= maxLength ? input : input.slice(0, maxLength - 3) + '...';
}
