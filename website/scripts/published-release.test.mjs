import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { loadPublishedRelease, releaseTag, validatePublishedRelease } from './published-release.mjs';

const sha = (bytes) => createHash('sha256').update(bytes).digest('hex');
function fixture(version = '0.1.0', tutorialEntry) {
  const url = `https://github.com/psiQAQ/QCBlender/releases/download/v${version}/`;
  const extensionName = `qcblender-${version}.zip`;
  const tutorialName = `qcblender-tutorial-${version}.zip`;
  const extension = Buffer.from('synthetic extension'), tutorial = Buffer.from('synthetic tutorial');
  const index = Buffer.from(JSON.stringify({ version: 'v1', blocklist: [], data: [{
    id: 'qcblender', type: 'add-on', version, platforms: ['windows-x64'],
    blender_version_min: '5.1.1', blender_version_max: '5.2.0', archive_size: extension.length,
    archive_hash: `sha256:${sha(extension)}`, archive_url: url + extensionName,
  }] }));
  const files = {};
  for (const [role, path, bytes] of [['extension', extensionName, extension],
    ['tutorial', tutorialName, tutorial], ['repository_index', 'index.json', index]]) {
    files[role] = { path, bytes: bytes.length, sha256: sha(bytes) };
  }
  const manifest = Buffer.from(JSON.stringify({ schema: 'qcblender.release.v1', version,
    source_commit: 'a'.repeat(40), candidate_run_id: 42, platform: { os: 'windows', architecture: 'x64', blender: '5.1.1' },
    files, tutorial_entry: tutorialEntry }));
  const contents = { [extensionName]: extension, [tutorialName]: tutorial,
    'index.json': index, 'release-manifest.json': manifest };
  const sums = Buffer.from(Object.entries(contents).map(([name, bytes]) => `${sha(bytes)}  ${name}\n`).join(''));
  contents['SHA256SUMS.txt'] = sums;
  const release = { tag_name: `v${version}`, draft: false, prerelease: true,
    assets: Object.entries(contents).map(([name, bytes]) => ({ name, size: bytes.length, digest: `sha256:${sha(bytes)}`,
      browser_download_url: url + name, state: 'uploaded' })) };
  return { release, manifest, index, sums, contents };
}

test('public release validates exact metadata and fixed URLs', () => {
  const f = fixture();
  const result = validatePublishedRelease(f.release, f.manifest, f.index, f.sums, 'v0.1.0');
  assert.equal(result.index_url, 'https://notes.psiqaq.cn/QCBlender/index.json');
  assert.match(result.tutorial_download, /v0\.1\.0\/qcblender-tutorial-0\.1\.0\.zip$/);
  assert.equal(result.tutorial_entry, null);
});

test('offline instructions require the verified root entry in a newer public release', () => {
  const validated = (f) => validatePublishedRelease(f.release, f.manifest, f.index, f.sums, f.release.tag_name);
  assert.equal(validated(fixture('0.1.1', 'index.html')).tutorial_entry, 'index.html');
  assert.equal(validated(fixture('0.1.1')).tutorial_entry, null);
  assert.throws(() => validated(fixture('0.1.0', 'index.html')), /Invalid public offline tutorial entry/);
  assert.throws(() => validated(fixture('0.1.1', 'media/index.html')), /Invalid public offline tutorial entry/);
});

test('draft, extra attachments and changed index bytes cannot become downloads', () => {
  for (const mutation of [
    (f) => { f.release.draft = true; },
    (f) => { f.release.assets.push({ name: 'private-report.zip' }); },
    (f) => { f.index = Buffer.from('{}'); },
    (f) => { f.release.assets[0].browser_download_url = 'https://example.com/latest.zip'; },
  ]) {
    const f = fixture(); mutation(f);
    assert.throws(() => validatePublishedRelease(f.release, f.manifest, f.index, f.sums, 'v0.1.0'));
  }
});

test('unpublished release is allowed only if no public index exists', async () => {
  const missing = async () => new Response('', { status: 404 });
  assert.equal(await loadPublishedRelease({ fetcher: missing, offline: false, requiredTag: '' }), null);
  await assert.rejects(loadPublishedRelease({ fetcher: missing, offline: false, requiredTag: 'v0.1.0' }), /Cannot resolve/);
  let count = 0;
  const deployed = async () => new Response('', { status: ++count === 1 ? 404 : 200 });
  await assert.rejects(loadPublishedRelease({ fetcher: deployed, offline: false, requiredTag: '' }), /refusing to erase/);
});

test('normal deployments retrieve the same versioned public index', async () => {
  const f = fixture(releaseTag.slice(1));
  const fetcher = async (url) => url.includes('api.github.com')
    ? Response.json(f.release) : new Response(f.contents[url.split('/').at(-1)]);
  const result = await loadPublishedRelease({ fetcher, offline: false, requiredTag: '' });
  assert.deepEqual(result.indexBytes, f.index);
});

test('explicit patch selection retrieves and checks every file under the exact tag', async () => {
  const f = fixture('0.1.1'), urls = [];
  const result = await loadPublishedRelease({ requiredTag: 'v0.1.1', offline: false, fetcher: async (url) => {
    urls.push(url);
    return url.includes('api.github.com') ? Response.json(f.release) : new Response(f.contents[url.split('/').at(-1)]);
  } });
  assert.equal(urls.length, 4);
  assert.match(urls[0], /\/tags\/v0\.1\.1$/);
  assert.ok(urls.slice(1).every((url) => url.includes('/download/v0.1.1/')));
  assert.deepEqual(result.indexBytes, f.index);
  assert.match(result.install_download, /v0\.1\.1\/qcblender-0\.1\.1\.zip$/);
});

test('unsupported tags and incompatible patch releases stop before metadata downloads', async () => {
  for (const requiredTag of ['v1.0.0', 'v0.2.0', 'v0.1.01', 'v0.1.1/extra']) {
    await assert.rejects(loadPublishedRelease({ requiredTag, offline: false,
      fetcher: async () => assert.fail('Unsupported tag reached the remote API') }), /Unexpected requested release tag/);
  }
  for (const release of [{ tag_name: 'v0.1.0' }, { prerelease: false }, { draft: true }]) {
    let calls = 0;
    await assert.rejects(loadPublishedRelease({ requiredTag: 'v0.1.1', offline: false,
      fetcher: async () => {
        assert.equal(++calls, 1);
        return Response.json({ ...fixture('0.1.1').release, ...release });
      } }), /not the requested public preview|Draft releases/);
  }
});
