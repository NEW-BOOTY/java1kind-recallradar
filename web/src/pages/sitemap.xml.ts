// Copyright © 2026 Devin B. Royal. All Rights Reserved.
import recalls from '../data/recalls.json';
import categories from '../data/categories.json';

export function GET({ site }) {
  const base = site?.toString().replace(/\/$/, '') || '';
  const urls = ['/', '/search/', '/recent/', '/categories/', '/pricing/', '/how-it-works/', '/faq/', '/privacy/', '/terms/', '/disclaimer/', '/contact/'];
  for (const c of categories) urls.push(`/categories/${c.slug}/`);
  for (const r of recalls) urls.push(`/recalls/${r.id}/`);
  const body = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map(u => `  <url><loc>${base}${u}</loc></url>`).join('\n')}\n</urlset>\n`;
  return new Response(body, { headers: { 'Content-Type': 'application/xml' } });
}
// Copyright © 2026 Devin B. Royal. All Rights Reserved.
