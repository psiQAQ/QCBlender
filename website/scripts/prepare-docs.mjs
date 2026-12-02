import { mkdir, readFile, writeFile, copyFile, readdir, unlink } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createMarkdownProcessor } from '@astrojs/markdown-remark';
import { parse } from 'smol-toml';
import { courseGroups, coursePages, generatedPath, mapping, repositoryRoot, rewriteTutorialUrl, routeFor, siteUrl, trackedFiles, tutorialImageSource, tutorialSourceRecords, walk, websiteRoot } from './tutorial-links.mjs';
import { loadPublicSamples } from './public-samples.mjs';
import { loadPublishedRelease } from './published-release.mjs';

export const sha256 = (data) => createHash('sha256').update(data).digest('hex');
export async function writeGenerated(target, value) {
  await mkdir(path.dirname(target), { recursive: true });
  await writeFile(target, value, 'utf8');
}

async function pruneGeneratedImages(allowed) {
  // Only generated image copies in these two fixed, ignored directories are removed.
  for (const kind of ['screenshots', 'renders']) {
    const directory = path.resolve(websiteRoot, 'public/tutorial-assets/human', kind);
    let entries;
    try { entries = await readdir(directory, { withFileTypes: true }); }
    catch (error) { if (error.code === 'ENOENT') continue; throw error; }
    for (const entry of entries) {
      const relative = `tutorial-assets/human/${kind}/${entry.name}`;
      if (allowed.has(relative)) continue;
      if (!entry.isFile() || !/\.(png|jpe?g|webp|svg)$/i.test(entry.name)) {
        throw new Error(`Unexpected object in generated image directory: ${relative}`);
      }
      await unlink(path.join(directory, entry.name));
    }
  }
}

export function tutorialBody(text, source) {
  const title = /^((?:<a id="[^"]+"\s*><\/a>[ \t]*\r?\n)*)# [^\r\n]+(?:\r?\n|$)/.exec(text);
  if (!title) throw new Error('Expected leading H1 or historical anchors before H1: ' + source);
  return title[1] + text.slice(title[0].length);
}

export function sourceMetrics(text) {
  return {
    steps: (text.match(/^### \d+\. /gm) ?? []).length,
    details: (text.match(/<details>/g) ?? []).length,
    appendices: (text.match(/^### A\d+\. /gm) ?? []).length,
    images: (text.match(/^[ \t]*!\[/gm) ?? []).length,
    explicitAnchors: [...text.matchAll(/<a id="([^"]+)"\s*><\/a>/g)].map((match) => match[1]),
  };
}

function courseDownload(published, episode) {
  if (published?.tutorial_entry) {
    const target = published.tutorial_entry + (episode ? '#' + episode : '');
    return `[下载 ${published.manifest.version} 版课程 ZIP](${published.tutorial_download})。完整解压后，在浏览器打开包根目录的 \`${target}\`，可播放中文字幕版和无字幕版，也可下载 SRT。请用同一课包里的图文和视频核对时间码。`;
  }
  if (published) {
    return `[查看安装包与课程材料](${siteUrl('downloads/#tutorial-materials')})。${published.manifest.version} 的公开附件提供该版本的图文教程和输入，18 集视频仍等待新版课程包发布。`;
  }
  return `[查看安装包与课程材料](${siteUrl('downloads/#tutorial-materials')})。此构建未连接公开发布渠道，可在线阅读图文教程。`;
}

export async function prepareDocs() {
  const published = await loadPublishedRelease();
  if (published) await writeGenerated(path.join(websiteRoot, 'public/index.json'), published.indexBytes);
  const tracked = trackedFiles();
  const selected = loadPublicSamples();
  const publicSamples = selected.archive;
  if (selected.delivery !== mapping.publicSamples.delivery) throw new Error('Tutorial delivery entry differs from the dataset reader');
  const archive = path.join(repositoryRoot, publicSamples.source);
  if (!tracked.has(publicSamples.source) || !tracked.has(selected.delivery)) throw new Error('Public samples ZIP and delivery record must be tracked');
  const zipBytes = await readFile(archive);
  if (sha256(zipBytes) !== publicSamples.sha256) throw new Error('Current public tutorial ZIP identity mismatch');
  const extraction = spawnSync(process.env.PYTHON ?? 'python', [
    path.join(websiteRoot, 'scripts/extract-public-samples.py'), '--root', repositoryRoot,
    '--destination', path.join(websiteRoot, 'public/tutorial-assets/shared/data/public'),
  ], { encoding: 'utf8' });
  if (extraction.error) throw extraction.error;
  if (extraction.status !== 0) throw new Error(extraction.stderr || 'Public samples extraction failed');
  const { samples, supplemental } = JSON.parse(extraction.stdout);
  const members = new Set([...samples, ...supplemental].map((entry) => entry.path));
  const download = path.join(websiteRoot, 'public/downloads', publicSamples.download);
  await mkdir(path.dirname(download), { recursive: true });
  await copyFile(archive, download);

  const manifest = { pages: [], images: [], sourceRecords: [], samples, supplemental, archive: publicSamples };
  for (const source of tutorialSourceRecords) {
    if (!tracked.has(source)) throw new Error(`Untracked tutorial source record: ${source}`);
    const relative = `tutorial-assets/${source.slice('validation/'.length)}`;
    const target = path.join(websiteRoot, 'public', relative);
    const bytes = await readFile(path.join(repositoryRoot, source));
    await mkdir(path.dirname(target), { recursive: true });
    await writeFile(target, bytes);
    manifest.sourceRecords.push({ source, path: relative, sha256: sha256(bytes) });
  }
  const copiedImages = new Set();
  for (const page of mapping.pages.filter((entry) => entry.source)) {
    const bytes = await readFile(path.join(repositoryRoot, page.source));
    const text = bytes.toString('utf8');
    const body = tutorialBody(text, page.source);
    const imageSources = [];
    const inspect = () => (tree) => {
      walk(tree, (node) => {
        if (['link', 'image', 'definition'].includes(node.type)) {
          rewriteTutorialUrl(node.url, page.source, { tracked, members });
          const image = tutorialImageSource(node.url, page.source);
          if (image) imageSources.push(image);
        }
      });
    };
    const renderer = await createMarkdownProcessor({ remarkPlugins: [inspect], syntaxHighlight: false, smartypants: false });
    const result = await renderer.render(text, { fileURL: pathToFileURL(path.join(repositoryRoot, page.source)) });
    const originalTitleAnchor = result.metadata.headings.find((heading) => heading.depth === 1)?.slug;
    if (!originalTitleAnchor) throw new Error(`Missing source H1 anchor: ${page.source}`);
    const frontmatter = `---\ntitle: ${JSON.stringify(page.title)}\nsidebar:\n  order: ${page.order}\neditUrl: ${JSON.stringify(`${mapping.repository}/edit/main/${page.source}`)}\n---\n`;
    const related = page.lessons?.map((id) => {
      const lesson = coursePages.find((entry) => entry.id === id);
      if (!lesson) throw new Error('Unknown related course lesson: ' + id);
      return `[${lesson.title}](${siteUrl(routeFor(lesson))})`;
    });
    const guidance = page.id
      ? courseDownload(published, page.id)
      : related && `新版课程的相关内容：${related.join('、')}。`;
    await writeGenerated(generatedPath(page), `${frontmatter}\n<a id="${originalTitleAnchor}"></a>\n\n${guidance ? guidance + '\n\n' : ''}${body}`);
    for (const source of imageSources) {
      if (copiedImages.has(source)) continue;
      const target = path.join(websiteRoot, 'public/tutorial-assets', source.slice('validation/'.length));
      await mkdir(path.dirname(target), { recursive: true });
      const imageBytes = await readFile(path.join(repositoryRoot, source));
      await writeFile(target, imageBytes);
      copiedImages.add(source);
      manifest.images.push({ source, path: `tutorial-assets/${source.slice('validation/'.length)}`, sha256: sha256(imageBytes) });
    }
    manifest.pages.push({ source: page.source, slug: page.slug, title: page.title, sha256: sha256(bytes), originalTitleAnchor, ...sourceMetrics(text) });
  }
  await pruneGeneratedImages(new Set(manifest.images.map((entry) => entry.path)));
  const navigation = mapping.pages.find((page) => page.slug === 'docs');
  const courseDirectory = courseGroups.map(({ label, pages }) => {
    const links = pages.map((page) => `- [${page.title}](${siteUrl(routeFor(page))})`).join('\n');
    return `## ${label}\n\n${links}`;
  }).join('\n\n');
  const index = `---
title: ${JSON.stringify(navigation.title)}
sidebar:
  order: ${navigation.order}
---

第一次使用 QCBlender，请从 [B01](${siteUrl(routeFor(coursePages[0]))}) 开始，依次完成安装、使用界面、导入数据、导出成果和重开工程。随后可以按科研作图任务或专题选择案例。

${courseDirectory}

## 跟做材料与视频

${courseDownload(published)}

每课列出跟做所需的公开输入，图下注明了对应成片的时间码。案例需要多个配套文件时，完整课程 ZIP 保留组内的文件路径。[公开样本 ZIP](${siteUrl('downloads/' + publicSamples.download)})包含 P01–P06 的数据与许可，可用于旧版案例。

<a id="local-data"></a>
## 本机限定数据

公开案例按逐文件许可清单提供输入。[本机限定案例说明](${mapping.repository}/blob/main/validation/agent/LOCAL-CASES.md)列出了其他数据的获取前提。
`;
  await writeGenerated(generatedPath(navigation), index);
  await writeGenerated(path.join(websiteRoot, 'src/content/docs/404.md'), `---
title: 页面未找到
template: splash
pagefind: false
editUrl: false
head:
  - tag: link
    attrs:
      rel: canonical
      href: https://notes.psiqaq.cn${mapping.base}/404.html
  - tag: meta
    attrs:
      property: og:url
      content: https://notes.psiqaq.cn${mapping.base}/404.html
  - tag: meta
    attrs:
      name: robots
      content: noindex
---

地址可能已变更。你可以从[首页](${siteUrl()})或[教程导航](${siteUrl('docs/')})继续。

Page not found. Continue from the [English home page](${siteUrl('en/')}).
`);

  const productManifest = parse(await readFile(path.join(repositoryRoot, 'qcblender/blender_manifest.toml'), 'utf8'));
  const currentInstall = JSON.parse(await readFile(path.join(repositoryRoot, 'validation/agent/current-install.json'), 'utf8'));
  const product = {
    version: published?.manifest.version ?? productManifest.version,
    blender_min: productManifest.blender_version_min,
    blender_max: productManifest.blender_version_max,
    platforms: productManifest.platforms,
    platform: 'Windows x64',
    channel: currentInstall.channel,
    public_release: Boolean(published),
    install_download: published?.install_download ?? null,
    tutorial_download: published?.tutorial_download ?? null,
    tutorial_entry: published?.tutorial_entry ?? null,
    checksums_download: published?.checksums_download ?? null,
    index_url: published?.index_url ?? null,
    index_sha256: published ? sha256(published.indexBytes) : null,
    release_url: published?.release_url ?? null,
    release_source_commit: published?.manifest.source_commit ?? null,
    release_candidate_run_id: published?.manifest.candidate_run_id ?? null,
    independent_human_review: currentInstall.independent_human_review,
    license_review: currentInstall.license_review,
    scientific_acceptance: currentInstall.scientific_acceptance,
    samples_download: siteUrl(`downloads/${publicSamples.download}`),
    samples_name: publicSamples.download,
    samples_bytes: publicSamples.bytes,
    samples_dataset_id: publicSamples.dataset_id,
    samples_sha256: publicSamples.sha256,
  };
  await writeGenerated(path.join(websiteRoot, 'src/data/generated-product.json'), JSON.stringify(product, null, 2) + '\n');
  await writeGenerated(path.join(websiteRoot, 'reports/tutorial-manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
  const totals = manifest.pages.reduce((sum, page) => ({ steps: sum.steps + page.steps, details: sum.details + page.details, images: sum.images + page.images }), { steps: 0, details: 0, images: 0 });
  console.log(`Prepared ${manifest.pages.length} source pages: ${totals.steps} steps, ${totals.images} images, ${totals.details} details; ${samples.length} licensed current sample members.`);
  return manifest;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await prepareDocs();
