#!/usr/bin/env python3
"""Public asset-free regression tests for the art evolution build tool."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

HERE=Path(__file__).resolve().parent
SPEC=importlib.util.spec_from_file_location('build_compare',HERE/'build_compare.py')
builder=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
PNG=b'\x89PNG\r\n\x1a\n'+b'private-fixture-data'

class ComparatorBuildTests(unittest.TestCase):
    def make_zip(self, path: Path, entries):
        with zipfile.ZipFile(path,'w') as out:
            for name,data in entries:out.writestr(name,data)

    def test_successful_self_contained_build(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);z=root/'private.zip';self.make_zip(z,[('stitch-descent-dark.png',PNG)])
            output=root/'private-preview.html'
            r=builder.build(HERE/'compare.html',z,output,'V999')
            body=output.read_text()
            self.assertIn('data:image/png;base64,',body)
            self.assertIn('"version":"V999"',body)
            self.assertEqual(r['embedded_count'],1)
            self.assertIn('PRIVATE',r['privacy'])
            self.assertTrue(output.with_suffix('.receipt.json').exists())
            self.assertNotIn(PNG.decode('latin-1'),body)

    def test_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/'unsafe.zip';self.make_zip(z,[('../stitch-descent-dark.png',PNG)])
            with self.assertRaisesRegex(ValueError,'Unsafe ZIP'):builder.collect_assets(z)

    def test_duplicate_basename_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/'duplicate.zip';self.make_zip(z,[('a/stitch-descent-dark.png',PNG),('b/stitch-descent-dark.png',PNG)])
            with self.assertRaisesRegex(ValueError,'Duplicate'):builder.collect_assets(z)

    def test_fake_image_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/'fake.zip';self.make_zip(z,[('stitch-descent-dark.webp',b'not-an-image')])
            with self.assertRaisesRegex(ValueError,'Invalid image signature'):builder.collect_assets(z)

    def test_limits(self):
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/'oversize.zip';self.make_zip(z,[('stitch-descent-dark.png',PNG+b'X'*(builder.MAX_BYTES+1))])
            with self.assertRaisesRegex(ValueError,'size limits'):builder.collect_assets(z)

    def test_source_is_asset_free_and_has_live_controls(self):
        source=(HERE/'compare.html').read_text()
        for marker in ('embedded-baseline','DecompressionStream','compileReceipt','renderOverlay','copyHandoff'):
            self.assertIn(marker,source)
        self.assertNotIn('data:image/webp;base64,',source)
        self.assertIn('15 FPS',source)

if __name__=='__main__':unittest.main()
