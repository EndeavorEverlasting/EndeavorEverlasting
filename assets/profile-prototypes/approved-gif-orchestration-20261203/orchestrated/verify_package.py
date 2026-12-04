#!/usr/bin/env python3
"""Audit source-locked GIF orchestration artifacts after extracting the ZIP.

Usage from extracted archive root: python orchestrated/verify_package.py
"""
from pathlib import Path
from PIL import Image
import numpy as np, json, hashlib
P=Path(__file__).resolve().parent
SOURCE=P.parent/'approved_source'
M=json.loads((P/'manifest.json').read_text(encoding='utf8'))
checks=[]
for name,expected in M['approved_source_gif_sha256'].items():
    p=SOURCE/(name+'.gif')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==expected, f'Source altered: {p}'
for layout, entry in M['layouts'].items():
    folder=P/layout
    frames={}
    for name in entry['order']:
        spec=entry['assets'][name]
        gif=folder/spec['gif']; png=folder/spec['png']
        assert hashlib.sha256(gif.read_bytes()).hexdigest()==spec['gif_sha256']
        assert hashlib.sha256(png.read_bytes()).hexdigest()==spec['png_sha256']
        assert gif.stat().st_size < 250_000
        with Image.open(gif) as img:
            assert img.n_frames==6 and img.size==tuple(spec['size'])
            seq=[]; durations=[]
            for i in range(img.n_frames):
                img.seek(i);durations.append(img.info.get('duration'))
                seq.append(np.array(img.convert('RGB'),dtype=np.int16))
            assert durations==[220]*6, (layout,name,durations)
        frames[name]=np.stack(seq)
        with Image.open(png) as still:
            assert np.array_equal(np.array(still.convert('RGB')),seq[0])
    for left,right in zip(entry['order'],entry['order'][1:]):
        a=frames[left][:,-1,:,:]; b=frames[right][:,0,:,:]
        assert np.max(np.abs(a[:,None]-b[None,:]))==0, (layout,left,right)
        checks.append((layout,left,right))
assert len(checks)==4
print('PASS: all three approved source hashes, six animated GIFs, six PNGs, 144 independent-phase join comparisons, GIF frame sizes and durations.')
