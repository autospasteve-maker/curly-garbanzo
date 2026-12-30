"""Scan the timeline for parts passing through each other. Contact and intended fits (bolt in wood, thread in nut) are allowed."""
import sys,json,re,bpy
from mathutils.bvhtree import BVHTree
from parts import *; from anim import Anim
work=sys.argv[1]; k,n=map(int,sys.argv[2].split('/')); bpy.ops.wm.read_factory_settings(use_empty=True); A=Anim(build(),json.load(open(work+'/cues.json'))); B={}
WALL={'rest','mortar','crest','cmort'}|{f'blk{i}' for i in range(3)}|{'cblk'}
fam=lambda q:re.sub(r'\d+$|-?\d+\.?\d*$','',q) if q not in WALL else 'wall'
OK={frozenset(p) for p in [('bolt','board'),('bolt','nut'),('screw','bar'),('drill','chuck'),('bit','chuck'),('bracket','rim'),('cap','stub'),('cap','tail'),('stub','tail'),('bar','stub'),('wall','patch'),('wall','dust'),
 ('wall','cr'),('wall','mark'),('wrench','nut'),('driver','screw'),('trowel','patch'),('wall','wall'),('patch','patch'),('w','screw'),('bench','riser'),('riser','board'),('bench','jaw'),('jaw','board'),('board','bracket'),('bracket','bw'),('bw','nut'),('level','board'),('cap','board'),('vac','dust'),('bit','cr'),('cr','cr')]}
def shrunk(me):      # pull surfaces in 0.012 in. so touching faces do not count
    m=me.copy(); bm=bmesh.new(); bm.from_mesh(m); bm.normal_update(); 
    for v in bm.verts: v.co-=v.normal*.012
    return bm
hits={}; t=k*.1
while t<A.total:
    A.state(t); it=[]
    for key in A.vis:
        o=A.pool[key]; me=o.data
        if me.name not in B: b=shrunk(me); B[me.name]=([v.co.copy() for v in b.verts],[tuple(v.index for v in f.verts) for f in b.faces])
        co=[o.matrix_world@v for v in B[me.name][0]]; lo=[min(c[i] for c in co) for i in range(3)] if len(co)<9000 else None; it.append((key,co,B[me.name][1],lo,[max(c[i] for c in co) for i in range(3)] if lo else None))
    tr={}
    for a in range(len(it)):
        for b in range(a):
            p,q=it[a],it[b]; f=frozenset((fam(p[0]),fam(q[0])))
            if f in OK or (len(f)==1 and 'wall' in f): continue
            if p[3] and q[3] and any(p[3][i]>q[4][i] or q[3][i]>p[4][i] for i in range(3)): continue
            for z in(p,q):
                if z[0] not in tr: tr[z[0]]=BVHTree.FromPolygons(z[1],z[2])
            ov=tr[p[0]].overlap(tr[q[0]])
            if ov: h=hits.setdefault((A.o['step'],*sorted((p[0],q[0]))),[t,t,0]); h[1]=t; h[2]=max(h[2],len(ov))
    t+=.1*n
for h,v in sorted(hits.items()): print('HIT',h,'%.1f-%.1f faces %d'%tuple(v))
print('done',k)
