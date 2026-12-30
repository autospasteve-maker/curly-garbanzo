"""stills.py <work> <rawdir> <outdir> name=time ... : composite single frames (raw renders must exist)."""
import sys,json,os,hashlib; import bpy
from parts import *; from anim import Anim; from overlay import *
work,raw,out=sys.argv[1:4]; os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True)
cu=json.load(open(work+'/cues.json')); A=Anim(build(),cu); ims=[]
for a in sys.argv[4:]:
    n,t=a.split('='); fr=round(float(t)*30); o=A.state(fr/30); k=hashlib.md5(repr((sorted((k,v) for k,v in A.vis.items()),A.camera,A.sun)).encode()).hexdigest()
    im=compose(Image.open(f'{raw}/{k}.jpg'),Image.open(f'{raw}/{k}.png'),o,caption_at(cu['caps'],fr/30)); im.save(f'{out}/{n}.png'); ims.append(im)
c=3; r=-(-len(ims)//c); sh=Image.new('RGB',(c*800,r*450))
for i,im in enumerate(ims): sh.paste(im.resize((800,450),Image.LANCZOS),(i%c*800,i//c*450))
sh.save(out+'/sheet.jpg',quality=90)
