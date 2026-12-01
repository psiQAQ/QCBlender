"""Verify the exact scene, Dataset, array, cache and source evidence members."""

import hashlib
import json
from pathlib import PurePosixPath
import re


def contained_path(value):
    if (not isinstance(value, str) or not value or '\\' in value or ':' in value or
            PurePosixPath(value).is_absolute() or any(part in ('', '.', '..') for part in value.split('/'))):
        raise ValueError('Public reproduction asset must use a contained relative path')
    return value


def source_evidence_member(open_file, names, prefix, records, source, public_inputs):
    # A reproduction may retain its own input, once per Dataset. Legacy projects omit it.
    if not isinstance(records, list) or len(records) > 1:
        raise ValueError('Public Dataset has unexpected source evidence records')
    if not records:
        return None
    record = records[0]
    if not isinstance(record, dict) or set(record) != {'filename', 'path', 'sha256', 'size_bytes'}:
        raise ValueError('Public source evidence metadata differs from the expected fields')
    filename, digest = record['filename'], source['sha256']
    if not isinstance(filename, str) or filename != source.get('filename') or record['sha256'] != digest:
        raise ValueError('Public source evidence must match its Dataset source')
    size = public_inputs.get((digest, filename))
    if size is None or type(record['size_bytes']) is not int or record['size_bytes'] != size:
        raise ValueError('Public source evidence filename or size differs from the licensed sample record')
    path = contained_path(record['path'])
    if path != 'evidence/' + digest + PurePosixPath(filename).suffix.lower():
        raise ValueError('Public source evidence identity path mismatch')
    member = prefix + path
    if member not in names:
        raise ValueError('Public source evidence file is missing')
    with open_file(member) as stream:
        raw = stream.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Public source evidence content differs from the licensed sample record')
    return member


def reproduction_members(open_file, names, input_records):
    def read_bytes(name):
        with open_file(name) as stream:
            return stream.read()

    public_inputs = {(record['sha256'], PurePosixPath(record['archive_path']).name): record['bytes']
                     for record in input_records
                     if record['distribution'] == 'included' and record['license'] == 'CC-BY-4.0'}
    allowed_sources = {digest for digest, _ in public_inputs}
    names = set(names)
    expected = {'example.blend', 'example.png', 'README.md', 'example.qcdata/manifest.json'}
    if not expected <= names:
        raise ValueError('Public reproduction is incomplete')
    scene = json.loads(read_bytes('example.qcdata/manifest.json'))
    if scene.get('format') != 'qcblender.scene' or scene.get('schema') != '0.1':
        raise ValueError('Unsupported public scene manifest')
    datasets = scene.get('datasets')
    if not isinstance(datasets, list) or not datasets or len(set(datasets)) != len(datasets):
        raise ValueError('Public reproduction has no unique scientific Datasets')
    for relative in datasets:
        if re.fullmatch(r'datasets/[0-9a-f]{64}', contained_path(relative)) is None:
            raise ValueError('Invalid public Dataset path')
        prefix = 'example.qcdata/' + relative + '/'
        name = prefix + 'manifest.json'
        raw = read_bytes(name)
        if hashlib.sha256(raw).hexdigest() != relative.split('/')[-1]:
            raise ValueError('Public Dataset identity mismatch')
        dataset = json.loads(raw)
        if dataset.get('format') != 'qcblender.project' or dataset.get('schema') != '0.1':
            raise ValueError('Unsupported public Dataset manifest')
        metadata = dataset.get('metadata', {})
        source = metadata.get('source', {})
        if source.get('sha256') not in allowed_sources:
            raise ValueError('Public reproduction contains an unverified scientific input')
        expected.add(name)
        evidence = source_evidence_member(open_file, names, prefix, metadata.get('evidence_assets', []),
                                          source, public_inputs)
        if evidence is not None:
            expected.add(evidence)
        if not isinstance(dataset.get('arrays'), dict) or not dataset['arrays']:
            raise ValueError('Public Dataset has no arrays')
        for entry in dataset['arrays'].values():
            path = contained_path(entry['path'])
            digest = entry['sha256']
            if not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None or path != 'arrays/' + digest + '.npy':
                raise ValueError('Public array identity path mismatch')
            with open_file(prefix + path) as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                    raise ValueError('Public array content digest mismatch')
            expected.add(prefix + path)
        for field in metadata.get('fields', []):
            path = contained_path(field.get('vdb', 'field.vdb'))
            if not path.endswith('.vdb'):
                raise ValueError('Unexpected public field cache path')
            if field.get('vdb_sha256'):
                with open_file(prefix + path) as stream:
                    if hashlib.file_digest(stream, 'sha256').hexdigest() != field['vdb_sha256']:
                        raise ValueError('Public field cache content digest mismatch')
            expected.add(prefix + path)
    if names != expected:
        raise ValueError('Public reproduction contains missing or unlisted material')
    return expected
