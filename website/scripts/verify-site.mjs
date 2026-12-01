import { readFile, readdir } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parse } from 'parse5';
import { coursePages, generatedPath, mapping, repositoryRoot, routeFor, siteUrl, websiteRoot } from './tutorial-links.mjs';
import { sha256, sourceMetrics, tutorialBody } from './prepare-docs.mjs';
import { deploymentViolations, loadPublicSamples } from './public-samples.mjs';
export { deploymentViolations } from './public-samples.mjs';

const origin = 'https://notes.psiqaq.cn';
export function internalTarget(value, fromRoute) {
  if (!value || /^(?:data:|mailto:|tel:|javascript:)/i.test(value)) return null;
  const url = new URL(value, origin + fromRoute);
  if (url.origin !== origin) return null;
  if (!(url.pathname === mapping.base || url.pathname.startsWith(mapping.base + '/'))) {
    throw new Error(`Internal URL drops project base: ${value} (from ${fromRoute})`);
  }
  const relative = decodeURIComponent(url.pathname.slice(mapping.base.length)).replace(/^\//, '');
  if (relative.split('/').includes('..')) throw new Error(`Internal URL escapes dist: ${value}`);
  return { relative, hash: decodeURIComponent(url.hash.slice(1)) };
}

export async function filesBelow(directory, prefix = '') {
  const entries = await readdir(directory, { withFileTypes: true });
  const result = [];
  for (const entry of entries) {
    if (entry.isSymbolicLink()) throw new Error(`Symlink in deployed output: ${prefix}${entry.name}`);
    const relative = prefix + entry.name;
    if (entry.isDirectory()) result.push(...await filesBelow(path.join(directory, entry.name), relative + '/'));
    else result.push(relative);
  }
  return result.sort();
}

function visit(node, callback) {
  callback(node);
  for (const child of node.childNodes ?? []) visit(child, callback);
}
const attributes = (node) => Object.fromEntries((node.attrs ?? []).map(({ name, value }) => [name, value]));
function textOf(node) {
  return (node.value ?? '') + (node.childNodes ?? []).map(textOf).join('');
}

export function formatPageViolations(html, registry) {
  const errors = [];
  const expectedFormats = registry.formats.map(format => format.id).sort();
  const expectedCapabilities = registry.formats.flatMap(format => format.capabilities.map(capability => `${format.id}.${capability.id}`)).sort();
  const routes = { 'zh-CN': `${mapping.base}/formats/`, en: `${mapping.base}/en/formats/` };
  const same = (actual, expected) => JSON.stringify(actual.sort()) === JSON.stringify(expected);
  for (const [lang, route] of Object.entries(routes)) {
    const file = route.slice(mapping.base.length + 1) + 'index.html';
    const document = html.get(file);
    if (!document) { errors.push(`Missing format page: ${file}`); continue; }
    const tree = parse(document.content);
    const formats = [], capabilities = [], links = [], alternates = [];
    let language, canonical, hasTheme = false;
    visit(tree, node => {
      const attrs = attributes(node);
      if (node.tagName === 'html') language = attrs.lang;
      if ((attrs.class ?? '').split(/\s+/).includes('format-card')) formats.push(attrs.id);
      if (attrs['data-capability-id']) capabilities.push(attrs['data-capability-id']);
      if (node.tagName === 'a') links.push(attrs.href);
      if (node.tagName === 'select' && Object.hasOwn(attrs, 'data-qc-theme')) hasTheme = true;
      if (node.tagName === 'link' && attrs.rel === 'canonical') canonical = attrs.href;
      if (node.tagName === 'link' && attrs.rel === 'alternate') alternates.push(`${attrs.hreflang}:${attrs.href}`);
    });
    if (language !== lang) errors.push(`${file}: incorrect document language`);
    if (canonical !== origin + route) errors.push(`${file}: incorrect canonical`);
    if (!same(alternates, Object.entries({ ...routes, 'x-default': routes['zh-CN'] }).map(([locale, target]) => `${locale}:${origin}${target}`).sort())) errors.push(`${file}: incorrect hreflang alternates`);
    if (!same(formats, expectedFormats)) errors.push(`${file}: format inventory differs from registry`);
    if (!same(capabilities, expectedCapabilities)) errors.push(`${file}: capability inventory differs from registry`);
    if (!links.includes(lang === 'en' ? routes['zh-CN'] : routes.en)) errors.push(`${file}: missing language switch`);
    if (!hasTheme) errors.push(`${file}: missing theme selector`);
    const prefix = lang === 'en' ? 'en/' : '';
    for (const source of [`${prefix}index.html`, `${prefix}downloads/index.html`]) {
      const landing = html.get(source);
      let navigable = false;
      if (landing) visit(parse(landing.content), node => {
        if (node.tagName === 'nav') visit(node, link => {
          if (link.tagName === 'a' && attributes(link).href === route) navigable = true;
        });
      });
      if (!navigable) errors.push(`${source}: missing ${lang} format navigation`);
    }
  }
  return errors;
}

export async function verifySite(dist = path.join(websiteRoot, 'dist')) {
  const files = await filesBelow(dist);
  const fileSet = new Set(files);
  const report = JSON.parse(await readFile(path.join(websiteRoot, 'reports/tutorial-manifest.json'), 'utf8'));
  const selected = loadPublicSamples();
  const publicSamples = selected.archive;
  const errors = [];
  const require = (condition, message) => { if (!condition) errors.push(message); };
  const html = new Map();
  for (const file of files.filter((entry) => entry.endsWith('.html'))) {
    const content = await readFile(path.join(dist, file), 'utf8');
    const tree = parse(content);
    const ids = new Set();
    const references = [];
    let article;
    visit(tree, (node) => {
      const attrs = attributes(node);
      if (attrs.id) ids.add(attrs.id);
      if ((attrs.class ?? '').split(/\s+/).includes('sl-markdown-content')) article = node;
      for (const key of ['href', 'src', 'poster']) if (attrs[key]) references.push(attrs[key]);
      if (attrs.srcset) references.push(...attrs.srcset.split(',').map((part) => part.trim().split(/\s+/)[0]));
    });
    html.set(file, { ids, references, article, content });
  }
  let links = 0;
  for (const [file, document] of html) {
    const route = `${mapping.base}/${file.replace(/index\.html$/, '')}`;
    for (const reference of document.references) {
      try {
        const target = internalTarget(reference, route);
        if (!target) continue;
        links++;
        const candidates = [target.relative, target.relative.replace(/\/$/, '') + '/index.html'];
        if (!target.relative) candidates.push('index.html');
        const found = candidates.find((entry) => fileSet.has(entry));
        require(found, `${file}: missing internal target ${reference}`);
        if (found && target.hash && html.has(found)) require(html.get(found).ids.has(target.hash), `${file}: missing anchor ${reference}`);
      } catch (error) { errors.push(`${file}: ${error.message}`); }
    }
  }
  require(JSON.stringify(report.samples) === JSON.stringify(selected.samples), 'Prepared sample allowlist differs from the active licensed package');
  require(JSON.stringify(report.supplemental) === JSON.stringify(selected.supplemental), 'Prepared supplemental inputs differ from the reviewed allowlist');
  require(JSON.stringify(report.archive) === JSON.stringify(publicSamples), 'Prepared archive differs from the active delivery');
  const expectedSources = mapping.pages.filter((page) => page.source).map((page) => page.source).sort();
  require(JSON.stringify(report.pages.map((page) => page.source).sort()) === JSON.stringify(expectedSources), 'Prepared tutorial page inventory differs from mapping');
  const totals = { steps: 0, details: 0, images: 0, appendices: 0 };
  const sourceTotals = { ...totals };
  for (const page of report.pages) {
    const source = await readFile(path.join(repositoryRoot, page.source));
    require(sha256(source) === page.sha256, `Source changed after prepare: ${page.source}`);
    const expected = sourceMetrics(source.toString('utf8'));
    const pageMapping = mapping.pages.find((entry) => entry.source === page.source);
    const generated = await readFile(generatedPath(pageMapping), 'utf8');
    const originalBody = tutorialBody(source.toString('utf8'), page.source);
    require(generated.endsWith(originalBody), `Generated tutorial body differs from canonical source: ${page.source}`);
    const document = html.get(`${page.slug}/index.html`);
    require(document, `Missing tutorial page ${page.slug}`);
    if (!document) continue;
    require(document.article, `Missing tutorial content container: ${page.slug}`);
    const counts = { steps: 0, details: 0, images: 0, appendices: 0 };
    if (document.article) visit(document.article, (node) => {
      if (node.tagName === 'details') counts.details++;
      if (node.tagName === 'img') counts.images++;
      if (node.tagName === 'h3' && /^\d+\.\s/.test(textOf(node))) counts.steps++;
      if (node.tagName === 'h3' && /^A\d+\.\s/.test(textOf(node))) counts.appendices++;
    });
    for (const key of Object.keys(totals)) {
      require(counts[key] === expected[key], `${page.slug}: ${key} ${counts[key]} != source ${expected[key]}`);
      totals[key] += counts[key];
      sourceTotals[key] += expected[key];
    }
    for (const anchor of [page.originalTitleAnchor, ...expected.explicitAnchors]) {
      require(document.ids.has(anchor), `${page.slug}: lost source anchor ${anchor}`);
    }
    const h1Count = (document.content.match(/<h1(?:\s|>)/g) ?? []).length;
    require(h1Count === 1, `${page.slug}: expected one page H1, got ${h1Count}`);
  }
  require(Object.keys(totals).every((key) => totals[key] === sourceTotals[key]),
    `Tutorial inventory differs from current sources: ${JSON.stringify(totals)} != ${JSON.stringify(sourceTotals)}`);

  const permittedAssets = new Map([...report.images, ...report.sourceRecords]
    .map((entry) => [entry.path, entry.sha256]));
  for (const sample of report.samples) permittedAssets.set(`tutorial-assets/shared/data/public/${sample.path}`, sample.sha256);
  for (const sample of report.supplemental) permittedAssets.set(`tutorial-assets/shared/data/public/${sample.path}`, sample.sha256);
  permittedAssets.set(`downloads/${publicSamples.download}`, publicSamples.sha256);
  for (const [relative, expectedHash] of permittedAssets) {
    require(fileSet.has(relative), `Missing reviewed public asset ${relative}`);
    if (fileSet.has(relative)) require(sha256(await readFile(path.join(dist, relative))) === expectedHash, `Public asset bytes changed: ${relative}`);
  }
  errors.push(...deploymentViolations(files, permittedAssets, selected));
  const product = JSON.parse(await readFile(path.join(websiteRoot, 'src/data/generated-product.json'), 'utf8'));
  if (product.public_release) {
    require(product.install_download === `https://github.com/psiQAQ/QCBlender/releases/download/v${product.version}/qcblender-${product.version}.zip`, 'Published extension URL mismatch');
    require(product.tutorial_download === `https://github.com/psiQAQ/QCBlender/releases/download/v${product.version}/qcblender-tutorial-${product.version}.zip`, 'Published tutorial URL mismatch');
    require(fileSet.has('index.json'), 'Published extension index is missing');
    if (fileSet.has('index.json')) require(sha256(await readFile(path.join(dist, 'index.json'))) === product.index_sha256, 'Deployed repository index differs from public release');
  } else {
    require(product.install_download === null && product.tutorial_download === null && !fileSet.has('index.json'), 'Unpublished candidate must not become a public download');
  }
  const firstLesson = siteUrl(routeFor(coursePages[0]));
  for (const route of ['index.html', 'en/index.html', 'downloads/index.html', 'en/downloads/index.html']) {
    const document = html.get(route);
    require(document?.references.includes(firstLesson), 'Missing B01 entry point: ' + route);
  }
  const lessonRoutes = coursePages.map((page) => siteUrl(routeFor(page)));
  const directory = html.get('docs/index.html');
  const directoryLessons = [];
  if (directory?.article) visit(directory.article, (node) => {
    const href = attributes(node).href;
    if (lessonRoutes.includes(href) && !directoryLessons.includes(href)) directoryLessons.push(href);
  });
  require(JSON.stringify(directoryLessons) === JSON.stringify(lessonRoutes), 'Course directory is missing lessons or starts out of order');
  const download = product.tutorial_entry ? product.tutorial_download : siteUrl('downloads/#tutorial-materials');
  for (const page of coursePages) {
    const document = html.get(page.slug + '/index.html');
    require(document?.references.includes(download), 'Missing course download or status entry: ' + page.slug);
    if (product.tutorial_entry) {
      require(document?.content.includes(product.tutorial_entry + '#' + page.id),
        'Missing offline playback location: ' + page.slug);
    }
  }
  for (const page of mapping.pages.filter((entry) => entry.lessons)) {
    const document = html.get(page.slug + '/index.html');
    const links = new Set();
    if (document?.article) visit(document.article, (node) => links.add(attributes(node).href));
    for (const id of page.lessons) {
      require(links.has(siteUrl(routeFor(coursePages.find((lesson) => lesson.id === id)))),
        'Missing related course link in legacy tutorial: ' + page.slug + ' → ' + id);
    }
  }
  require(product.samples_sha256 === publicSamples.sha256 && product.samples_name === publicSamples.download
    && product.samples_bytes === publicSamples.bytes && product.samples_dataset_id === publicSamples.dataset_id, 'Public samples identity drift');
  for (const route of ['downloads/index.html', 'en/downloads/index.html']) {
    require(html.has(route), `Missing download status page: ${route}`);
  }
  const formats = JSON.parse(await readFile(path.join(repositoryRoot, 'docs/formats/formats.json'), 'utf8'));
  errors.push(...formatPageViolations(html, formats));
  if (errors.length) throw new Error(`Site verification failed (${errors.length}):\n${errors.join('\n')}`);
  console.log(`Passed: ${html.size} HTML pages, ${links} internal links/assets; ${totals.steps} steps, ${totals.images} images, ${totals.details} details, ${totals.appendices} appendix sections; ${permittedAssets.size} reviewed public files with matching SHA-256. Chinese search and visual interaction require browser verification.`);
  return { pages: html.size, links, ...totals };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await verifySite(process.argv[2]);
