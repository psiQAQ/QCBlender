"""Preserve original analysis evidence inside relocatable datasets."""
from copy import deepcopy
import hashlib
from pathlib import Path
import shutil

from .data import filesystem_path, resolve_asset, DATASET_MAX_BYTES


def evidence_assets(data, directory):
    total = 0
    result = {}
    for record in data.metadata.get('evidence_assets', []):
        path = resolve_asset(directory, record['path'])
        total += filesystem_path(path).stat().st_size
        if total > DATASET_MAX_BYTES:
            raise MemoryError('Evidence assets exceed the dataset size budget')
        with filesystem_path(path).open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest != record['sha256']:
            raise ValueError('Evidence asset checksum mismatch: ' + record['filename'])
        result[record['path']] = path
    return result


def preserve_evidence(data, sources, directory, *, inherited_directory=None):
    """Copy verified originals before publishing a manifest; never edit originals."""
    root = filesystem_path(directory)
    root.mkdir(parents=True, exist_ok=True)
    records = deepcopy(data.metadata.get('evidence_assets', []))
    if records:
        if inherited_directory is None:
            evidence_assets(data, root)
        else:
            for relative, original in evidence_assets(data, inherited_directory).items():
                target = root / relative
                if not target.resolve().is_relative_to(root.resolve()):
                    raise ValueError('Evidence destination escapes the dataset')
                target.parent.mkdir(parents=True, exist_ok=True)
                if filesystem_path(original).resolve() != target.resolve():
                    shutil.copy2(filesystem_path(original), target)
    existing = {r['sha256'] for r in records}
    total = sum((root / r['path']).stat().st_size for r in records)
    for source in sources:
        source = filesystem_path(source).resolve(strict=True)
        size = source.stat().st_size
        if size > DATASET_MAX_BYTES:
            raise MemoryError('Original evidence exceeds the dataset size budget')
        with source.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest in existing:
            continue
        total += size
        if total > DATASET_MAX_BYTES:
            raise MemoryError('Evidence assets exceed the dataset size budget')
        relative = 'evidence/' + digest + source.suffix.lower()
        target = root / relative
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(source, target)
        with target.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('Original evidence changed while copying')
        records.append(dict(filename=source.name, path=relative, sha256=digest, size_bytes=size))
        existing.add(digest)
    data.metadata['evidence_assets'] = records
    return records
