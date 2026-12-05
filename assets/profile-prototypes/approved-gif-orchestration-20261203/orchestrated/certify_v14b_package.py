#!/usr/bin/env python3
"""Independent, safe ZIP-only dual-theme GIF motion check for V14B review.

Does not execute ZIP members, modify GitHub, or confer aesthetic approval.
Requires Pillow and NumPy. Provenance SHA locks the exact operator ZIP.
"""
import argparse, hashlib, io, json, tempfile, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageSequence

EXPECTED_SHA='75c807713e5442a72cab0c77978de6309452605ec6e36d64524a77e74d025ce7'
SOURCE_SHA='9c3c28ccd3931a2802e378033060b46bb1eb2b6b139f3f3d9b16e121f32cb38e'
SCENES=('stitch-descent','stitch-resume','stitch-pulse')
THEMES=('light','dark')

def locate(path):
    if path is not None:return path.expanduser().resolve()
    for directory in (Path.cwd(),Path.home()/'Downloads',Path.home()/'Desktop'):
        candidate=directory/'celestial_gifs_v14_review.zip'
        if candidate.is_file():return candidate
    raise FileNotFoundError('celestial_gifs_v14_review.zip: pass --package with its path')

def verify(path):
    data=path.read_bytes()
    actual_sha=hashlib.sha256(data).hexdigest()
    receipt={'package':str(path),'package_sha256':actual_sha,'expected_sha256':EXPECTED_SHA,
             'motion_gate':'NOT_RUN','budget_gate':'NOT_RUN','visual_approval':'NOT_GIVEN',
             'github_release':'NOT_PUBLISHED','errors':[],'panels':{}}
    if actual_sha!=EXPECTED_SHA:
        receipt['errors'].append('Unexpected package SHA: refuse unpinned input')
        receipt['motion_gate']='HOLD_SOURCE_MISMATCH'
        return receipt
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info={item.filename:item for item in archive.infolist()}
        if any(name.startswith('/') or '..' in Path(name).parts for name in info):
            receipt['errors'].append('Unsafe archive path')
            receipt['motion_gate']='HOLD_UNSAFE_ARCHIVE'
            return receipt
        manifest=json.loads(archive.read('visual-certification.json'))
        if hashlib.sha256(archive.read('celestial-source.gif')).hexdigest()!=SOURCE_SHA:
            receipt['errors'].append('Source sprite SHA mismatch')
        if manifest.get('frames')!=45 or manifest.get('frame_ms')!=40:
            receipt['errors'].append('Expected 45 genuine frames at 40 ms')
        decoded={}
        total_budget=0
        for theme in THEMES:
            decoded[theme]=[]
            for scene in SCENES:
                key=f'{scene}-{theme}.gif'
                blob=archive.read(key)
                meta=manifest['themes'][theme][scene]
                if hashlib.sha256(blob).hexdigest()!=meta.get('gif_sha256'):
                    receipt['errors'].append(f'{key}: SHA mismatch')
                with Image.open(io.BytesIO(blob)) as gif:
                    frames=[np.asarray(frame.convert('RGB')).copy().astype(np.int16)
                            for frame in ImageSequence.Iterator(gif)]
                    duration=[]
                    gif.seek(0)
                    for i in range(gif.n_frames):
                        gif.seek(i);duration.append(gif.info.get('duration'))
                    if gif.info.get('loop')!=0:receipt['errors'].append(f'{key}: non-infinite loop')
                if len(frames)!=45 or duration!=[40]*45:
                    receipt['errors'].append(f'{key}: incorrect decoded cadence')
                    continue
                unique=len({hashlib.sha256(frame.tobytes()).hexdigest() for frame in frames})
                diffs=[float(np.abs(frames[i]-frames[(i+1)%45]).mean()) for i in range(45)]
                if unique!=45 or min(diffs)<=0:
                    receipt['errors'].append(f'{key}: held or repeated source frames')
                if diffs[-1]>2.5*np.median(diffs):
                    receipt['errors'].append(f'{key}: abrupt final-to-initial frame jump')
                receipt['panels'][f'{scene}/{theme}']={'unique':unique,'frames':len(frames),
                    'ms':duration[0], 'bytes':len(blob),
                    'min_delta':round(min(diffs),3),'loop_ratio':round(diffs[-1]/float(np.median(diffs)),2)}
                total_budget+=int(len(blob)>250000)
                decoded[theme].append(frames)
            if len(decoded[theme])==3:
                for seam in (0,1):
                    if any(np.max(np.abs(decoded[theme][seam][i][-1]-decoded[theme][seam+1][i][0]))!=0
                           for i in range(45)):
                        receipt['errors'].append(f'{theme}: decoded seam {seam} mismatch')
        if len(decoded['light'])==3 and len(decoded['dark'])==3:
            glow=float(np.mean(decoded['light'][0][0])-np.mean(decoded['dark'][0][0]))
            receipt['theme_luminance_difference']=round(glow,1)
            if glow<70:receipt['errors'].append('Insufficient light/dark difference')
        receipt['motion_gate']='PASS_DECODED_REVIEW' if not receipt['errors'] else 'HOLD_TEST_FAILURE'
        receipt['budget_gate']='HOLD_OVER_250KB' if total_budget else 'PASS'
        receipt['oversize_gif_count']=total_budget
    return receipt

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package',type=Path)
    parser.add_argument('--receipt',type=Path)
    args=parser.parse_args()
    try:
        result=verify(locate(args.package))
    except Exception as exc:
        result={'motion_gate':'HOLD_EXCEPTION','errors':[str(exc)],
                'visual_approval':'NOT_GIVEN','github_release':'NOT_PUBLISHED'}
    output=args.receipt or Path(tempfile.gettempdir())/'v14b-certification-receipt.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'motion':result['motion_gate'],'budget':result.get('budget_gate','UNKNOWN'),
                      'issues':result['errors'],'receipt':str(output)},indent=2))
    return 0 if result['motion_gate']=='PASS_DECODED_REVIEW' else 2

if __name__=='__main__':
    raise SystemExit(main())
