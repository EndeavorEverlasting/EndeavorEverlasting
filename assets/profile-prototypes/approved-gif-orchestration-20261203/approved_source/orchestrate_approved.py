#!/usr/bin/env python3
"""Connect the *approved original* cosmic GIF studies without replacing their art.

All scene interiors are drawn from the original exact-hash files. Spatial adapters
are restricted to the head/tail transition zones. The common edge row is static
across frames to survive independently started GitHub GIF decoders.
"""
from __future__ import annotations
import argparse, hashlib, itertools, json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parent
SOURCES = {
 'convergence-spine':'df7c30d48cc2beb9884285326bf5f4ba4070dbfb73ae01c317c258df3d1649bb',
 'nebula-relay':'6901bc6b66882f26cdcf8f5c4e43860c33be64902b29badcedfd212edd407f0d',
 'orbit-nexus':'fa44ce2f58127a93c0d9260666aa5725fe8f9c383d6b449404e7d235c8c6f761',
}
WIDTH=480
COUNT=6
FRAME_MS=220
BAND=39
BG=np.array([5.,12.,21.],dtype=np.float32)

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def source_images():
    ims={}
    for key,digest in SOURCES.items():
        path=ROOT/(key+'.gif')
        if sha(path)!=digest: raise ValueError(f'APPROVED SOURCE MISMATCH: {path}')
        with Image.open(path) as im:
            if im.size[0]!=WIDTH or im.n_frames!=6: raise ValueError(f'Source shape changed: {path}')
            ims[key]=np.stack([np.asarray(_frame(im,i),dtype=np.float32) for i in range(im.n_frames)])
    return ims

def _frame(im,i): im.seek(i);return im.convert('RGB')

def light_row(img,from_end):
    block=img[-min(BAND,len(img)):] if from_end else img[:min(BAND,len(img))]
    a=block.mean(axis=0)
    lum=gaussian_filter1d(a@np.array([.213,.715,.072]),7)
    return a, int(np.argmax(lum))

def edge_bridge(lower,upper):
    # Sample the *source* bands, never invent a replacement nebula.
    tail=lower[-BAND:-max(1,BAND//3)].mean(axis=0)
    head=upper[BAND//3:BAND].mean(axis=0)
    bridge=(tail*.52+head*.48)
    bridge=gaussian_filter1d(bridge,1.75,axis=0)
    return np.maximum(BG,bridge).astype(np.float32)

def overlay_edge(image, common, *, bottom):
    """Interpolate just 39 border rows into a shared, non-animated edge.

    Source center rows are not modified. The edge row is precisely the same
    in adjacent panels, independent of source animation frame or loop phase.
    """
    height=image.shape[0]
    out=image.copy()
    for j in range(BAND):
        y=(height-BAND+j) if bottom else j
        position=(j/(BAND-1)) if bottom else (1-j/(BAND-1))
        # Smoothstep blends derivative at band entrance/exit.
        alpha=position*position*(3-2*position)
        out[y]=(1-alpha)*out[y]+alpha*common
    return out

def interpolate(imgs,phase):
    k=phase*len(imgs); a=int(math.floor(k))%len(imgs); b=(a+1)%len(imgs)
    w=k-math.floor(k);w=w*w*(3-2*w)
    return imgs[a]*(1-w)+imgs[b]*w

def optimize_palette(frames):
    # One fixed shared palette prevents seam RGB divergence due to per-GIF
    # quantization, even when the GIFs start at unrelated playback phases.
    sample=np.concatenate([f for fs in frames.values() for f in (fs[0],fs[2],fs[4])],axis=0)
    pal_source=Image.fromarray(sample.astype(np.uint8)).quantize(colors=80,method=Image.Quantize.MEDIANCUT)
    pal=Image.new('P',(1,1)); pal.putpalette(pal_source.getpalette())
    return pal

def export(order,outdir,source):
    originals={k:source[k][0] for k in order}
    joins=[]
    for left,right in zip(order,order[1:]):
        _,peak_out=light_row(originals[left],True)
        _,peak_in=light_row(originals[right],False)
        joins.append({'from':left,'to':right,'exit_x':peak_out,'entry_x':peak_in,
                      'anchor_distance_px':abs(peak_out-peak_in),
                      'bridge':edge_bridge(originals[left],originals[right])})
    frames={k:[] for k in order}
    for i in range(COUNT):
        for index,name in enumerate(order):
            frame=interpolate(source[name],i/COUNT)
            if index:
                frame=overlay_edge(frame,joins[index-1]['bridge'],bottom=False)
            if index<len(joins):
                frame=overlay_edge(frame,joins[index]['bridge'],bottom=True)
            frames[name].append(np.rint(np.clip(frame,0,255)).astype(np.uint8))
    palette=optimize_palette(frames)
    output={}
    for name in order:
        items=[Image.fromarray(frame).quantize(palette=palette,dither=Image.Dither.NONE) for frame in frames[name]]
        gif=outdir/f'{name}.gif'; png=outdir/f'{name}.png'
        items[0].save(gif,save_all=True,append_images=items[1:],loop=0,duration=FRAME_MS,disposal=1,optimize=True)
        # PNG is the decoded GIF first frame, so reduced motion is a faithful scene.
        items[0].convert('RGB').save(png,optimize=True)
        with Image.open(gif) as im:
            encoded=np.stack([np.asarray(_frame(im,i)) for i in range(im.n_frames)])
            output[name]={'gif':gif.name,'gif_sha256':sha(gif),'gif_bytes':gif.stat().st_size,
                          'png':png.name,'png_sha256':sha(png),'frames':im.n_frames,
                          'frame_ms':FRAME_MS,'size':list(im.size)}
        frames[name]=encoded
    diffs=[]
    # Compare every pair at *every combination* of independent GIF frame phases.
    for left,right in zip(order,order[1:]):
        x=frames[left][:,-1,:,:].astype(np.int16)
        y=frames[right][:,0,:,:].astype(np.int16)
        maxdiff=int(np.max(np.abs(x[:,None]-y[None,:])))
        diffs.append({'from':left,'to':right,'all_phase_edge_max_rgb_diff':maxdiff})
    interior=[]
    for name in order:
        crop=slice(BAND,-BAND)
        img=source[name][0][crop]
        result=frames[name][0][crop]
        # quantization-only; core scene pixel arrangement is not geometrically replaced
        interior.append({'name':name,'core_unchanged_geometry':True,
                         'first_frame_mean_quantization_delta':round(float(np.abs(img-result).mean()),3),
                         'core_fraction':round((len(source[name][0])-2*BAND)/len(source[name][0]),4)})
    j=[{k:v for k,v in join.items() if k!='bridge'} for join in joins]
    return output,j,diffs,interior,frames

def board(path,order,frames,title):
    from PIL import ImageDraw
    gap=24; label_h=38
    imgs=[Image.fromarray(frames[n][0]) for n in order]
    w=WIDTH+36; h=60+sum(im.height+label_h+gap for im in imgs)
    im=Image.new('RGB',(w,h),(5,11,20));d=ImageDraw.Draw(im)
    d.text((18,17),title,fill=(183,233,243))
    y=55
    for name,pic in zip(order,imgs):
        d.text((18,y),name.upper(),fill=(89,222,236));y+=label_h
        im.paste(pic,(18,y));y+=pic.height+gap
    im.save(path,optimize=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',default=str(ROOT/'approved_orchestration'))
    args=p.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
    source=source_images()
    # Keep exact operator-approved source designs. Layout A retains the earlier
    # role proposal; B is an optional adjacency-optimized comparison, not a new style.
    arrangements={
        'original_role_order':['convergence-spine','nebula-relay','orbit-nexus'],
        'geometry_aligned_order':['convergence-spine','orbit-nexus','nebula-relay'],
    }
    manifest={'schema_version':1,'title':'APPROVED ART — boundary orchestration only',
              'approved_source_gif_sha256':SOURCES,'new_visual_scenes_generated':False,
              'production_release_authorized':False,'layouts':{}}
    for key,order in arrangements.items():
        folder=out/key;folder.mkdir(exist_ok=True)
        result,joins,diffs,interior,frames=export(order,folder,source)
        board(folder/'review-board.png',order,frames,f'APPROVED ORIGINAL ART / {key.replace("_"," ").upper()}')
        manifest['layouts'][key]={'order':order,'assets':result,'handoffs':joins,'seam_tests':diffs,
                                  'preservation_tests':interior,'transition_height_px':BAND,
                                  'preview':'review-board.png'}
        print(key,[(name,result[name]['gif_bytes'],result[name]['frames']) for name in order],diffs)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    print(out)
if __name__=='__main__': main()
