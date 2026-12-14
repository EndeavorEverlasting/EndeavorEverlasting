#!/usr/bin/env python3
"""Build an offline Art Evolution Lab HTML with private review assets embedded.

The public engine is intentionally asset-free. Run this generator outside a
public checkout and keep its standalone output and private input ZIP private.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

PATTERN = re.compile(r"^stitch-(descent|resume|pulse)-(dark|light)(-smooth)?\\.(webp|png|gif)$", re.I)
MIMES = {'.webp': 'image/webp', '.png': 'image/png', '.gif': 'image/gif'}
MAX_BYTES = 12 * 1024 * 1024
MAX_TOTAL = 72 * 1024 * 1024
DEFAULT_ENGINE = Path(__file__).with_name('compare.html')
MARKER = '<script id="embedded-baseline" type="application/json">'
END = '</script>'

def check_magic(data: bytes, suffix: str) -> bool:
    if suffix == '.webp':
        return len(data) > 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP'
    if suffix == '.png':
        return data.startswith(b'\\x89PNG\\r\\n\\x1a\\n')
    if suffix == '.gif':
        return data[:6] in (b'GIF87a', b'GIF89a')
    return False

def collect_assets(path: Path):
    if not path.is_file():
        raise ValueError(f'Not a file: {path}')
    if not zipfile.is_zipfile(path):
        raise ValueError('Baseline must be a ZIP with stitch-{scene}-{theme} images')
    assets = {}
    summary = []
    total = 0
    with zipfile.ZipFile(path) as archive:
        if len(archive.infolist()) > 500:
            raise ValueError('Archive has too many entries')
        for entry in archive.infolist():
            name = entry.filename
            if name.startswith('/') or '\\\\' in name or '..' in name.split('/'):
                raise ValueError(f'Unsafe ZIP path: {name}')
            leaf = name.rsplit('/', 1)[-1].lower()
            if not PATTERN.fullmatch(leaf):
                continue
            suffix = Path(leaf).suffix
            if leaf in assets:
                raise ValueError(f'Duplicate image basename: {leaf}')
            total += entry.file_size
            if entry.file_size > MAX_BYTES or total > MAX_TOTAL:
                raise ValueError('Archive size limits exceeded')
            data = archive.read(entry)
            if not check_magic(data, suffix):
                raise ValueError(f'Invalid image signature: {leaf}')
            digest = hashlib.sha256(data).hexdigest()
            assets[leaf] = f'data:{MIMES[suffix]};base64,' + base64.b64encode(data).decode('ascii')
            summary.append({'file': leaf, 'bytes': len(data), 'sha256': digest})
    if not assets:
        raise ValueError('Archive has no recognized artwork images')
    return assets, sorted(summary, key=lambda x: x['file'])

def build(engine: Path, archive: Path, output: Path, version: str = 'V14'):
    source = engine.read_text(encoding='utf-8')
    if source.count(MARKER) != 1:
        raise ValueError('Expected exactly one baseline manifest marker in engine')
    assets, summary = collect_assets(archive)
    old = source.index(MARKER) + len(MARKER)
    close = source.index(END, old)
    manifest = json.dumps({'schema_version': 'art-evolution-embedded/v1', 'version': version, 'assets': assets}, separators=(',', ':'))
    html = source[:old] + manifest + source[close:]
    if '<script' not in html or len(html) < len(source):
        raise ValueError('Output validation failed')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding='utf-8')
    receipt = {'schema_version': 'art-evolution-build/v1', 'public_engine_sha256': hashlib.sha256(source.encode()).hexdigest(),
               'input_archive_name': archive.name, 'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
               'version': version, 'embedded_count': len(assets), 'assets': summary,
               'output_file': output.name, 'output_sha256': hashlib.sha256(html.encode()).hexdigest(),
               'privacy': 'PRIVATE REVIEW OUTPUT; DO NOT PUSH TO PUBLIC GIT', 'publication': 'NOT_PUBLISHED'}
    output.with_suffix('.receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--engine', type=Path, default=DEFAULT_ENGINE)
    ap.add_argument('--baseline', required=True, type=Path)
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument('--version', default='V14')
    a = ap.parse_args(argv)
    try:
        receipt = build(a.engine, a.baseline, a.output, a.version)
    except (OSError, ValueError, zipfile.BadZipFile) as ex:
        ap.error(str(ex))
    print(json.dumps({'output': str(a.output), 'embedded_count': receipt['embedded_count'], 'sha256': receipt['output_sha256']}, indent=2))
    return 0

if __name__ == '__main__':
    sys.exit(main())
