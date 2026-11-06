import assert from 'node:assert/strict';
import test from 'node:test';
import { formatPageViolations } from './verify-site.mjs';

const registry = { formats: [{ id: 'orca-hess', capabilities: [{ id: 'vib' }] }] };
function pages() {
  const result = new Map();
  for (const [lang, prefix, other] of [['zh-CN', '', 'en/'], ['en', 'en/', '']]) {
    const route = `/QCBlender/${prefix}formats/`;
    result.set(`${prefix}formats/index.html`, { content: `<!doctype html><html lang="${lang}"><head>
      <link rel="canonical" href="https://notes.psiqaq.cn${route}">
      <link rel="alternate" hreflang="zh-CN" href="https://notes.psiqaq.cn/QCBlender/formats/">
      <link rel="alternate" hreflang="en" href="https://notes.psiqaq.cn/QCBlender/en/formats/">
      <link rel="alternate" hreflang="x-default" href="https://notes.psiqaq.cn/QCBlender/formats/">
      </head><body><a href="/QCBlender/${other}formats/">Language</a><select data-qc-theme></select>
      <details class="format-card" id="orca-hess"><summary>HESS</summary><table><tbody>
      <tr data-capability-id="orca-hess.vib"><td>Modes</td></tr></tbody></table></details></body></html>` });
    for (const file of [`${prefix}index.html`, `${prefix}downloads/index.html`]) {
      result.set(file, { content: `<nav><a href="${route}">Formats</a></nav>` });
    }
  }
  return result;
}

test('bilingual format pages keep inventories, SEO, switches and incoming navigation', () => {
  assert.deepEqual(formatPageViolations(pages(), registry), []);
});
test('missing format route is rejected', () => {
  const html = pages(); html.delete('en/formats/index.html');
  assert.match(formatPageViolations(html, registry).join('\n'), /Missing format page/);
});
test('translated capability loss and duplication are rejected', () => {
  for (const replacement of ['', 'data-capability-id="unexpected"']) {
    const html = pages();
    html.get('en/formats/index.html').content = html.get('en/formats/index.html').content.replace('data-capability-id="orca-hess.vib"', replacement);
    assert.match(formatPageViolations(html, registry).join('\n'), /capability inventory/);
  }
  const html = pages(); html.get('formats/index.html').content += '<span data-capability-id="orca-hess.vib"></span>';
  assert.match(formatPageViolations(html, registry).join('\n'), /capability inventory/);
});
test('wrong language and SEO project base are rejected', () => {
  const html = pages();
  html.get('en/formats/index.html').content = html.get('en/formats/index.html').content.replace('lang="en"', 'lang="zh-CN"').replaceAll('https://notes.psiqaq.cn/QCBlender/', 'https://notes.psiqaq.cn/');
  const errors = formatPageViolations(html, registry).join('\n');
  for (const message of ['document language', 'canonical', 'hreflang']) assert.ok(errors.includes(message));
});
test('broken theme, language switch and home navigation are rejected', () => {
  const html = pages();
  html.get('en/formats/index.html').content = html.get('en/formats/index.html').content.replace('data-qc-theme', 'data-other').replace('href="/QCBlender/formats/"', 'href="/QCBlender/"');
  html.get('index.html').content = '<nav><a href="/QCBlender/en/formats/">Wrong language</a></nav>';
  const errors = formatPageViolations(html, registry).join('\n');
  for (const message of ['theme selector', 'language switch', 'format navigation']) assert.ok(errors.includes(message));
});
