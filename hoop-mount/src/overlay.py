"""Composite highlight, labels, step counter and captions over the raw renders."""
import json,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H=1920,1080; F='/usr/share/fonts/opentype/inter/'
f=lambda n,s:ImageFont.truetype(f'{F}Inter-{n}.otf',s)
F1,F2,FS,FT,FC,FG,FB=f('SemiBold',32),f('Regular',26),f('Bold',36),f('Medium',36),f('Medium',38),f('SemiBold',30),f('Bold',64)
INK=(24,28,33); ORG=(232,93,18); PAPER=(255,255,255)
def project(cam,p):
    e,g,lens=[np.array(x,float) for x in cam]; d=g-e; d/=np.linalg.norm(d); r=np.cross(d,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,d); q=np.array(p,float)-e; z=q@d
    if z<.05: return None
    k=lens/36*W/z; return (W/2+k*(q@r),H/2-k*(q@u))
def grade(raw,mask,o):
    """Dim everything except the highlighted parts and outline those."""
    img=raw.convert('RGB').resize((W,H),Image.LANCZOS) if raw.size!=(W,H) else raw.convert('RGB')
    if o['dim']>.02:
        m=mask.convert('L').resize((W,H)); a=np.asarray(img,np.float32); k=np.asarray(m,np.float32)[...,None]/255; d=o['dim']
        g=a.mean(-1,keepdims=True); dim=(a*.6+g*.4)*.74+18; w=(1-np.minimum(k/max(d,.01),1))*d; a=a*(1-w)+dim*w
        img=Image.fromarray(a.clip(0,255).astype(np.uint8)); e=m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1)); ea=np.clip(np.asarray(e,np.float32)-np.asarray(m,np.float32),0,255)
        img.paste(Image.new('RGB',(W,H),(255,140,40)),(0,0),Image.fromarray(ea.astype(np.uint8)))
    return img
def compose(raw,mask,o,caption,base=None):
    img=grade(raw,mask,o)
    if base is not None: img=Image.blend(base[0],img,base[1])
    ov=Image.new('RGBA',(W,H),(0,0,0,0)); D=ImageDraw.Draw(ov); A=lambda c,a:(*c,int(255*a)); cam=o['cam']
    for l in o['lines']:
        p,q=np.array(l['p']),np.array(l['q']); n=int(np.linalg.norm(q-p)/1.1)+2
        for i in range(0,n,2):
            a,b=project(cam,p+(q-p)*i/n),project(cam,p+(q-p)*min(1,(i+1.1)/n))
            if a and b: D.line([a,b],fill=A((255,120,20),l['a']),width=5)
    for r in o.get('rings',[]):
        x,y=project(cam,r['p']); D.ellipse([x-24,y-24,x+24,y+24],outline=A((255,120,20),r['a']),width=5)
    boxes=[]
    for l in o['labels']:
        p=project(cam,l['at'])
        if not p: continue
        w=max(D.textlength(l['text'],F1),D.textlength(l['sub'],F2) if l['sub'] else 0)+44; h=88 if l['sub'] else 56
        cx=min(max(p[0]+l['dx'],w/2+30),W-w/2-30); cy=min(max(p[1]+l['dy'],150+h/2),H-160-h/2); b=[cx-w/2,cy-h/2,cx+w/2,cy+h/2]; boxes.append((l,p,b))
    for l,p,b in boxes:
        tx,ty=min(max(p[0],b[0]+18),b[2]-18),min(max(p[1],b[1]),b[3]); a=l['a']
        D.line([p,(tx,ty)],fill=A(PAPER,a*.9),width=7); D.line([p,(tx,ty)],fill=A(INK,a),width=3); D.ellipse([p[0]-8,p[1]-8,p[0]+8,p[1]+8],fill=A(ORG,a),outline=A(PAPER,a),width=2)
    for l,p,b in boxes:
        a=l['a']; D.rounded_rectangle(b,10,fill=A(PAPER,a*.96),outline=A(INK,a*.25),width=1); D.text((b[0]+22,b[1]+10),l['text'],font=F1,fill=A(INK,a))
        if l['sub']: D.text((b[0]+22,b[1]+48),l['sub'],font=F2,fill=A((84,90,98),a))
    s=f"Step {o['step']} of 9"; w1=D.textlength(s,FS); w2=D.textlength(o['title'],FT); D.rounded_rectangle([48,44,48+w1+48,108],10,fill=A(INK,.95)); D.text((72,54),s,font=FS,fill=PAPER+(255,))
    D.rounded_rectangle([48+w1+58,44,48+w1+58+w2+48,108],10,fill=A(PAPER,.94)); D.text((48+w1+82,54),o['title'],font=FT,fill=INK+(255,))
    x=W-48; 
    for i,g in enumerate(o['tags']):
        w=D.textlength(g['text'],FG)+48; y=44+i*74; warn=g['kind']=='warn'; D.rounded_rectangle([x-w,y,x,y+60],10,fill=A(ORG if warn else (52,72,92),g['a']*.96)); D.text((x-w+24,y+11),g['text'],font=FG,fill=A(PAPER,g['a']))
    if o.get('final',0)>0:
        a=o['final']; t1,t2='Shooting only.','No dunking or hanging on the rim.'; w=max(D.textlength(t1,FB),D.textlength(t2,FB))+110; D.rounded_rectangle([W/2-w/2,700,W/2+w/2,900],16,fill=A(ORG,a*.96))
        D.text((W/2,756),t1,font=FB,fill=A(PAPER,a),anchor='mm'); D.text((W/2,842),t2,font=FB,fill=A(PAPER,a),anchor='mm')
    if caption:
        w=D.textlength(caption,FC); D.rounded_rectangle([W/2-w/2-28,H-122,W/2+w/2+28,H-52],10,fill=(12,14,17,205)); D.text((W/2,H-87),caption,font=FC,fill=PAPER+(255,),anchor='mm')
    return Image.alpha_composite(img.convert('RGBA'),ov).convert('RGB')
def caption_at(caps,t): return next((c for a,b,c in caps if a-.05<=t<b+.12),None)
