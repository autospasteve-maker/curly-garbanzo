"""assemble.py <work> <rawdir> <a> <b> <segment.mp4>: composite frames a..b and encode one segment."""
import os,sys,json,hashlib,subprocess,bpy
from parts import *; from anim import Anim,E; from overlay import *
work,raw,a,b,seg=sys.argv[1:6]; a,b=int(a),int(b); bpy.ops.wm.read_factory_settings(use_empty=True)
cu=json.load(open(work+'/cues.json')); A=Anim(build(),cu); ST=int(os.environ.get('STEP','1')); D=9   # dissolve length, frames
N=int(A.total*30); lo,hi=max(0,a-70),min(N-1,b+60); DIM={f:A.state(f/30)['dim'] for f in range(lo,hi+1)}
i=lo+1                                        # hold the dimming while the highlight passes from one part to the next
while i<=hi:
    if DIM[i]<.99<=DIM[i-1]:
        j=i
        while j<=hi and DIM[j]<.99: j+=1
        if j<=hi and j-i<45: DIM.update({q:1 for q in range(i,j)})
        i=j
    i+=1
def get(f):
    f-=f%ST                                   # drafts render every STEP-th frame
    o=A.state(f/30); o['dim']=DIM.get(f,o['dim']); k=hashlib.md5(repr((sorted(A.vis.items()),A.camera,A.sun)).encode()).hexdigest(); return o,k
load=lambda k:(Image.open(f'{raw}/{k}.jpg'),Image.open(f'{raw}/{k}.png'))
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv','-threads','1','-video_track_timescale','30000',seg],stdin=subprocess.PIPE)
prev={}; last=None
for f in range(a,b+1):
    o,k=get(f); st=math.ceil(o['shot_start']*30-1e-6); cap=caption_at(cu['caps'],f/30); base=None
    if o['shot']>0 and f<st+D:
        if st not in prev: po,pk=get(st-ST); prev[st]=grade(*load(pk),po)
        base=(prev[st],E(f,st-1,st+D))
    sig=(k,json.dumps(o,sort_keys=True,default=str),cap) if base is None else None
    if sig is None or last is None or sig!=last[0]: buf=compose(*load(k),o,cap,base).tobytes()
    last=(sig,) if sig else None; p.stdin.write(buf)
p.stdin.close(); sys.exit(p.wait())
