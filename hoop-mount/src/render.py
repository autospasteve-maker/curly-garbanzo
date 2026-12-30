"""python render.py <workdir> <outdir> <frames spec a-b[:step] or comma times 't=1.2,3'> [samples_static] [samples_move] [scale%]"""
import sys,os,json,time,hashlib,numpy as np
import bpy; from parts import *; from anim import Anim,TAU
work,out,spec=sys.argv[1:4]; SS=int(sys.argv[4]) if len(sys.argv)>4 else 16; SM=int(sys.argv[5]) if len(sys.argv)>5 else 5; SC=int(sys.argv[6]) if len(sys.argv)>6 else 100
import OpenEXR
from PIL import Image
FPS=30; os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def setup():
    sc.render.engine='BLENDER_EEVEE'; e=sc.eevee; e.use_raytracing=False; e.use_fast_gi=False; e.shadow_ray_count=1; e.shadow_step_count=4; e.use_shadows=True
    if os.environ.get('DRAFT'): e.shadow_resolution_scale=.25
    r=sc.render; r.resolution_x,r.resolution_y,r.resolution_percentage=1920,1080,SC; r.use_persistent_data=True; r.film_transparent=False
    r.image_settings.media_type='MULTI_LAYER_IMAGE'; r.image_settings.file_format='OPEN_EXR_MULTILAYER'; r.image_settings.color_depth='16'; r.image_settings.exr_codec='ZIPS'
    v=sc.view_layers[0].aovs.add(); v.name='hl'; v.type='VALUE'
    w=bpy.data.worlds.new('w'); sc.world=w
    try: w.use_nodes=True
    except Exception: pass
    N=w.node_tree.nodes; K=w.node_tree.links; N.clear(); o=N.new('ShaderNodeOutputWorld'); mx=N.new('ShaderNodeMixShader'); lp=N.new('ShaderNodeLightPath'); b1=N.new('ShaderNodeBackground'); b2=N.new('ShaderNodeBackground')
    tc=N.new('ShaderNodeTexCoord'); sp=N.new('ShaderNodeSeparateXYZ'); rp=N.new('ShaderNodeValToRGB'); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-1
    K.new(tc.outputs['Generated'],sp.inputs[0]); K.new(sp.outputs[2],mr.inputs[0]); K.new(mr.outputs[0],rp.inputs[0]); c=rp.color_ramp; c.elements[0].color=(.16,.15,.14,1); c.elements[1].color=(1,1,1,1); el=c.elements.new(.5); el.color=(.42,.42,.43,1); el=c.elements.new(.62); el.color=(.95,.96,1,1)
    K.new(rp.outputs[0],b1.inputs[0]); b1.inputs[1].default_value=.62; b2.inputs[0].default_value=(.63,.65,.67,1); b2.inputs[1].default_value=1
    K.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); K.new(b1.outputs[0],mx.inputs[1]); K.new(b2.outputs[0],mx.inputs[2]); K.new(mx.outputs[0],o.inputs[0])
    l=bpy.data.lights.new('sun','SUN'); l.energy=2.9; l.angle=.16; l.color=(1,.965,.91); so=bpy.data.objects.new('sun',l); sc.collection.objects.link(so)
    cd=bpy.data.cameras.new('c'); cd.sensor_width=36; cd.clip_end=2000; cd.clip_start=.5; co=bpy.data.objects.new('c',cd); sc.collection.objects.link(co); sc.camera=co
    return so,co
sun,cam=setup()
def neutral(c):
    """Khronos PBR Neutral tone map, then sRGB."""
    c=np.maximum(c,0); x=c.min(-1,keepdims=True); off=np.where(x<.08,x-6.25*x*x,.04); c=c-off; p=c.max(-1,keepdims=True); st=.8-.04; d=1-st
    np_=1-d*d/(p+d-st); c2=c*np_/np.maximum(p,1e-6); g=1-1/(.15*(p-np_)+1); c2=c2*(1-g)+np_*g; c=np.where(p<st,c,c2); c=np.clip(c,0,1)
    return np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055)
if __name__=='__main__':
    t0=time.time(); L=build(); A=Anim(L,json.load(open(work+'/cues.json'))); print('build %.1f'%(time.time()-t0),flush=True)
    if spec.startswith('t='): fr=[round(float(x)*FPS) for x in spec[2:].split(',')]
    else:
        a,b=spec.split('-'); st=1
        if ':' in b: b,st=b.split(':')
        fr=list(range(int(a),int(b)+1,int(st)))
    # a frame identical to its neighbours is "still": render once at high quality, reuse for the run
    key=lambda f:(A.state(f/FPS),hashlib.md5(repr((sorted((k,v) for k,v in A.vis.items()),A.camera,A.sun)).encode()).hexdigest())[1]
    for f in fr:
        k=key(f); still=k==key(f+1) or k==key(max(0,f-1)); p=f'{out}/{k}'
        if os.path.exists(p+'.jpg'): continue
        A.state(f/FPS); t1=time.time(); sc.eevee.taa_render_samples=SS if still else SM
        e,g,lens=A.camera; cam.location=e; cam.rotation_euler=(V(g)-V(e)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
        sun.rotation_euler=(-V(A.sun)).to_track_quat('-Z','Y').to_euler()
        tmp=f'{out}/tmp{os.getpid()}.exr'; sc.render.filepath=tmp; bpy.ops.render.render(write_still=True)
        ch={c:v for pt in OpenEXR.File(tmp,separate_channels=True).parts for c,v in pt.channels.items()}; q=lambda n:next(np.asarray(v.pixels,dtype=np.float32) for c,v in ch.items() if c.endswith(n))
        rgb=np.stack([q('Combined.R'),q('Combined.G'),q('Combined.B')],-1); m=next((np.asarray(v.pixels,dtype=np.float32) for c,v in ch.items() if '.hl' in c))
        Image.fromarray((np.clip(m,0,1)*255).astype(np.uint8)).save(p+'.png'); Image.fromarray((neutral(rgb)*255+.5).astype(np.uint8)).save(p+'.tmp.jpg',quality=95,subsampling=0); os.replace(p+'.tmp.jpg',p+'.jpg'); os.remove(tmp)
        print(f'frame {f} still={still} {time.time()-t1:.1f}s',flush=True)
