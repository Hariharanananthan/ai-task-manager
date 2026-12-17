import DOMPurify from 'dompurify';

/**
 * Sanitizes HTML content to prevent XSS attacks.
 * Only allows safe HTML tags and attributes.
 */
export function sanitizeHtml(html: string): string {
  return DOMPurify.sanitize(html, {
    ALLOWED_TAGS: [
      'p', 'br', 'strong', 'em', 'u', 's', 'code', 'pre', 'blockquote',
      'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
      'a', 'span', 'div', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
    ],
    ALLOWED_ATTR: ['href', 'target', 'rel', 'class'],
    ALLOW_DATA_ATTR: false,
  });
}

/**
 * Converts plain text to HTML with basic formatting.
 * Preserves line breaks and converts URLs to links.
 */
export function formatMessageContent(text: string): string {
  const safeText = typeof text === 'string' ? text : '';
  // Escape HTML first
  const escaped = safeText
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');

  // Convert line breaks to <br>
  const withBreaks = escaped.replace(/\n/g, '<br>');

  // Convert URLs to links (simple regex)
  const urlRegex = /(https?:\/\/[^\s<]+)/g;
  const withLinks = withBreaks.replace(urlRegex, '<a href="$1" target="_blank" rel="noopener noreferrer" class="text-indigo-600 hover:text-indigo-800 underline">$1</a>');

  // Convert **bold** to <strong>
  const withBold = withLinks.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

  // Convert *italic* to <em>
  const withItalic = withBold.replace(/\*(.+?)\*/g, '<em>$1</em>');

  // Convert `code` to <code>
  const withCode = withItalic.replace(/`(.+?)`/g, '<code class="bg-slate-100 px-1 rounded text-sm">$1</code>');

  return sanitizeHtml(withCode);
}