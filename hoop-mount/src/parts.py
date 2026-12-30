"""To-scale parts, in inches. 1 Blender unit = 1 inch.
Wall frame: x right, y into the wall (block face at y=0), z up (board row centred on z=0).
Board frame: x from left end, y=0 back / y=-1.5 front, z from bottom edge."""
import bpy,bmesh,math,random
from mathutils import Matrix as M, Vector as V, noise
TAU=math.tau
TOG=[(4,4.25),(12,4.25),(36,4.25),(44,4.25),(4,1.25),(44,1.25)]
BRK=[(22.375,3.75),(25.625,3.75),(22.375,1.625),(25.625,1.625)]
FACE=1.25; GAP=.07              # toggle-cap flange thickness, so the board stands off this much
BAR=1.9; PIV=FACE+.09           # toggle length; pivot depth when tight behind the face
STUB=PIV+GAP; STRAP=7.0; SLEN=4.0
PL0,PL1=1.05,4.55               # bracket plate bottom / shelf top in board frame
RC=V((24,-16.8,4.55+.3125)); RR=9.3125; Rr=.3125
MATS={}; TMP=None
def scene(): return bpy.context.scene

# ---------- materials ----------
def mat(name,col,rough=.5,metal=0,kind=None,coat=0):
    m=bpy.data.materials.new(name); MATS[name]=m
    try: m.use_nodes=True
    except Exception: pass
    t=m.node_tree; N=t.nodes; L=t.links; p=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal
    p.inputs['Coat Weight'].default_value=coat
    oi=N.new('ShaderNodeObjectInfo'); sep=N.new('ShaderNodeSeparateColor'); L.new(oi.outputs['Color'],sep.inputs[0])
    a=N.new('ShaderNodeOutputAOV'); a.aov_name='hl'; L.new(sep.outputs[0],a.inputs['Value'])
    if kind:
        tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'],mp.inputs[0])
        nz=N.new('ShaderNodeTexNoise'); L.new(mp.outputs[0],nz.inputs['Vector'])
        r=N.new('ShaderNodeValToRGB'); L.new(nz.outputs[0],r.inputs[0]); L.new(r.outputs[0],p.inputs['Base Color'])
        e=r.color_ramp.elements; bp=N.new('ShaderNodeBump'); L.new(nz.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],p.inputs['Normal'])
        c=V(col)
        if kind=='wood':
            mp.inputs['Scale'].default_value=(.07,1.6,1.6); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=3; nz.inputs['Distortion'].default_value=.6
            e[0].position=.36; e[1].position=.64; e[0].color=(*(c*.62),1); e[1].color=(*(c*1.12),1); bp.inputs['Strength'].default_value=.08; bp.inputs['Distance'].default_value=.05
        else:
            nz.inputs['Scale'].default_value=5.5 if kind=='block' else 9; nz.inputs['Detail'].default_value=4; nz.inputs['Roughness'].default_value=.75
            e[0].position=.33; e[1].position=.6; e[0].color=(*(c*.5),1); e[1].color=(*(c*1.08),1); bp.inputs['Strength'].default_value=.55 if kind=='block' else .3; bp.inputs['Distance'].default_value=.06
    return m
def materials():
    mat('block',(.40,.40,.39),.95,kind='block'); mat('chip',(.13,.125,.12),1,kind='cut'); mat('cut',(.60,.585,.55),.95,kind='cut'); mat('mortar',(.55,.54,.51),.95,kind='cut')
    mat('wood',(.72,.49,.27),.6,kind='wood'); mat('woodcut',(.80,.60,.37),.7,kind='wood'); mat('bench',(.50,.52,.54),.75)
    mat('zinc',(.80,.81,.83),.4,.85); mat('steel',(.36,.38,.41),.38,1); mat('green',(.01,.27,.06),.28,0,coat=.5)
    mat('strap',(.88,.88,.84),.4); mat('cap',(.05,.22,.62),.35); mat('dark',(.035,.037,.042),.45); mat('drill',(.03,.20,.30),.38)
    mat('bitm',(.55,.56,.58),.28,1); mat('yellow',(.85,.55,.03),.4); mat('vial',(.35,.9,.15),.2); mat('patch',(.36,.355,.34),.9,kind='cut'); mat('patchdry',(.62,.61,.58),.95,kind='cut')
    mat('orange',(.95,.27,.02),.45); mat('white',(.86,.87,.88),.7); mat('lens',(.72,.86,.92),.25); mat('pencil',(.02,.02,.02),.8); mat('dust',(.70,.69,.66),1)

# ---------- mesh helpers ----------
def finish(bm,name,m,angle=35):
    me=bpy.data.meshes.new(name); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    for x in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(MATS[x])
    smooth(me,angle); return me
def smooth(me,angle=35):
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(angle))
def box(a,b,m,bev=0,name='box',seg=2,xf=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=V([(a[i]+b[i])/2+v.co[i]*(b[i]-a[i]) for i in range(3)])
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=seg,affect='EDGES',profile=.5)
    if xf: bm.transform(xf)
    return finish(bm,name,m)
def lathe(prof,m,seg=32,name='lathe',closed=False,xf=None,angle=35):
    """Revolve (r,y) profile about the Y axis. closed=True for ring-shaped parts."""
    bm=bmesh.new(); rings=[]
    for r,y in prof:
        rings.append([bm.verts.new((0,y,0))] if r==0 else [bm.verts.new((r*math.cos(TAU*k/seg),y,r*math.sin(TAU*k/seg))) for k in range(seg)])
    pairs=list(zip(rings,rings[1:]))+([(rings[-1],rings[0])] if closed else [])
    for A,B in pairs:
        for k in range(seg):
            q=[A[k%len(A)],A[(k+1)%len(A)],B[(k+1)%len(B)],B[k%len(B)]]; u=[]
            for v in q:
                if v not in u: u.append(v)
            if len(u)>2: bm.faces.new(u)
    if not closed:
        for R in (rings[0],rings[-1]):
            if len(R)>1: bm.faces.new(R)
    if xf: bm.transform(xf)
    return finish(bm,name,m,angle)
def rod(p,q,r,m,seg=20):
    p,q=V(p),V(q); d=q-p; return lathe([(r,0),(r,d.length)],m,seg,xf=M.Translation(p)@V((0,1,0)).rotation_difference(d).to_matrix().to_4x4())
def thread(r,L,sgn,m,pitch=.05):
    """Cylinder from y=0 to y=sgn*L with a real helical 20 tpi ridge."""
    bm=bmesh.new(); S=14; per=4; n=int(L/pitch*per); R=[]
    for i in range(n+1):
        y=L*i/n; row=[]
        for k in range(S):
            f=(y/pitch+k/S)%1; d=.024*abs(2*f-1); rr=(r-d) if y<L-.06 else r-.03
            row.append(bm.verts.new((rr*math.cos(TAU*k/S),sgn*y,rr*math.sin(TAU*k/S))))
        R.append(row)
    for A,B in zip(R,R[1:]):
        for k in range(S): bm.faces.new((A[k],A[(k+1)%S],B[(k+1)%S],B[k]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); return finish(bm,'thread',m,80)
def torus(c,R,r,m,S=96,s=18):
    bm=bmesh.new(); g=[[bm.verts.new((c[0]+(R+r*math.cos(b*TAU/s))*math.cos(a*TAU/S),c[1]+(R+r*math.cos(b*TAU/s))*math.sin(a*TAU/S),c[2]+r*math.sin(b*TAU/s))) for b in range(s)] for a in range(S)]
    for a in range(S):
        for b in range(s): bm.faces.new((g[a][b],g[(a+1)%S][b],g[(a+1)%S][(b+1)%s],g[a][(b+1)%s]))
    return finish(bm,'torus',m,80)
def prism(poly,y0,y1,m,xf=None):
    bm=bmesh.new(); A=[bm.verts.new((x,y0,z)) for x,z in poly]; B=[bm.verts.new((x,y1,z)) for x,z in poly]; n=len(poly)
    bm.faces.new(A); bm.faces.new(B[::-1])
    for i in range(n): bm.faces.new((A[i],B[i],B[(i+1)%n],A[(i+1)%n]))
    if xf: bm.transform(xf)
    return finish(bm,'prism',m)
def join(ms,name='join'):
    bm=bmesh.new(); mats=[]
    for me in ms:
        idx=[]
        for x in me.materials:
            if x not in mats: mats.append(x)
            idx.append(mats.index(x))
        k=len(bm.faces); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        for f in bm.faces[k:]: f.material_index=idx[f.material_index] if idx else 0
    out=bpy.data.meshes.new(name); bm.to_mesh(out); bm.free()
    for x in mats: out.materials.append(x)
    smooth(out); return out
def boolean(a,b,op='DIFFERENCE',angle=35):
    """a minus b (exact solver); cut faces take b's material."""
    sc=scene(); oa=bpy.data.objects.new('ba',a); ob=bpy.data.objects.new('bb',b); sc.collection.objects.link(oa); sc.collection.objects.link(ob)
    md=oa.modifiers.new('b','BOOLEAN'); md.object=ob; md.operation=op; md.solver='EXACT'; md.material_mode='TRANSFER'
    dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    me=bpy.data.meshes.new_from_object(oa.evaluated_get(dg)); bpy.data.objects.remove(oa); bpy.data.objects.remove(ob); smooth(me,angle); return me
def cyl_y(x,z,r,y0,y1,m,seg=32): return lathe([(r,y0),(r,y1)],m,seg,xf=M.Translation((x,0,z)))
def cells(xs,ys,zs,solid,m):
    bm=bmesh.new(); vs={}; X,Y,Z=len(xs)-1,len(ys)-1,len(zs)-1
    ok=lambda i,j,k:0<=i<X and 0<=j<Y and 0<=k<Z and solid(i,j,k)
    def v(*t):
        if t not in vs: vs[t]=bm.verts.new((xs[t[0]],ys[t[1]],zs[t[2]]))
        return vs[t]
    for i in range(X):
        for j in range(Y):
            for k in range(Z):
                if not ok(i,j,k): continue
                for ax in range(3):
                    for s in (0,1):
                        d=[0,0,0]; d[ax]=1 if s else -1
                        if ok(i+d[0],j+d[1],k+d[2]): continue
                        o=[i,j,k]; o[ax]+=s; u,w=[q for q in range(3) if q!=ax]; f=[]
                        for a,b in((0,0),(1,0),(1,1),(0,1)):
                            c=o[:]; c[u]+=a; c[w]+=b; f.append(v(*c))
                        bm.faces.new(f)
    return finish(bm,'cells',m)

# ---------- wall ----------
def block(x0,zc):
    """One 16x8x8 nominal hollow block: 15-5/8 x 7-5/8 x 7-5/8, 1-1/4 face shells, cores centred 4 in. from each nominal end."""
    xs=[x0+.1875+q for q in(0,.875,6.75,8.875,14.75,15.625)]
    return cells(xs,[0,FACE,6.375,7.625],[zc-3.8125,zc+3.8125],lambda i,j,k:not(j==1 and i in(1,3)),'block')
def mortar(x0,x1,rows):
    ms=[]
    for r in rows:
        z=8*r
        for y0,y1 in((.1,FACE),(6.375,7.525)):
            ms.append(box((x0,y0,z+3.8125),(x1,y1,z+4.1875),'mortar'))
            x=x0+(8 if r%2 else 0)
            while x<=x1:
                if x>x0: ms.append(box((x-.1875,y0,z-3.8125),(x+.1875,y1,z+3.8125),'mortar'))
                x+=16
    return join(ms,'mortar')
def blob(c,rad,seed,m):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1)
    for v in bm.verts:
        d=v.co.normalized(); k=1+.38*noise.noise(d*1.7+V((seed,0,0)))+.12*noise.noise(d*5+V((0,seed,0)))
        v.co=V((c[0]+d.x*rad[0]*k,c[1]+d.y*rad[1]*min(k,1),c[2]+d.z*rad[2]*k))
    return finish(bm,'blob',m,60)
CHIPS=[((27,0,-7.6),(1.5,.25,1.0),1.3),((32.2,0,-9.2),(.9,.22,.7),4.1),((23.2,0,-10.2),(.7,.2,.55),7.7)]
class Lib: pass
def build():
    materials(); L=Lib(); X0,X1=-128,160; rows=range(-9,8)
    other=[]
    for r in rows:
        x=X0+(8 if r%2 else 0)
        while x<X1:
            if not(r==0 and 0<=x<48): other.append(block(x,8*r))
            x+=16
    rest=join(other,'wallrest')
    for c,rd,s in CHIPS: rest=boolean(rest,blob(c,rd,s,'cut'))
    chip=join(other,'wallchip')                            # open chips, darker broken face (step 2 only)
    for c,rd,q in CHIPS: chip=boolean(chip,blob(c,rd,q,'chip'))
    for w in(chip,rest):                                   # flat wall faces: no smooth shading bleeding out of the chips
        for p in w.polygons:
            if p.normal.y<-.9999 and abs(p.center.y)<.001: p.use_smooth=False
    rest.name='wallflat'; chip.name='wallchipflat'; L.wall_chip=chip; L.wall_rest=rest; L.mortar=mortar(X0,X1,rows)
    L.blk=[block(0,0),block(16,0),block(32,0)]
    keep=box((4,-50,-300),(300,50,300),'cut')               # removes x>4 for the cutaway
    L.cut_rest=boolean(rest,keep); L.cut_mortar=boolean(L.mortar,box((4,-50,-300),(300,50,300),'mortar')); L.cut_blk=boolean(L.blk[0],keep)
    front=box((-300,-9,-300),(300,0.004,300),'patch')
    L.patch=[boolean(blob(c,rd,s,'patch'),front) for c,rd,s in CHIPS]
    L.patchdry=[boolean(blob(c,rd,s,'patchdry'),box((-300,-9,-300),(300,0.004,300),'patchdry')) for c,rd,s in CHIPS]
    L._w={}
    def wallblk(b,st):
        """block b with holes; st = {hole index: diameter}"""
        k=(b,tuple(sorted(st.items())))
        if k not in L._w:
            me=L.blk[b]
            for i,d in sorted(st.items()):
                x,y=TOG[i]
                if int(x//16)==b and d: me=boolean(me,cyl_y(x,y-2.75,d/2,-1,2.5,'cut'))
            if me!=L.blk[b]: me=me.copy(); me.name='wb'+repr(k)
            L._w[k]=me
        return L._w[k]
    L.wallblk=wallblk; L._c={}
    def cutblk(holes):
        """cutaway block; holes = tuple of (index,dia,depth)"""
        if holes not in L._c:
            me=L.cut_blk
            for i,d,dep in holes: me=boolean(me,cyl_y(4,TOG[i][1]-2.75,d/2,-1,dep,'cut'))
            if me!=L.cut_blk: me.name='cb'+repr(holes)
            L._c[holes]=me
        return L._c[holes]
    L.cutblk=cutblk
    # board, with n of 10 holes and k of 4 recesses
    b0=box((0,-1.5,0),(48,0,5.5),'wood',.06); L.board=[b0]; me=b0
    for x,y in TOG+BRK: me=boolean(me,cyl_y(x,y,.125,-3,1,'woodcut')); L.board.append(me)
    L.boardrec=[me]
    for x,y in BRK: me=boolean(me,cyl_y(x,y,.375,-.25,1,'woodcut')); L.boardrec.append(me)
    L.boardcut=boolean(me,box((4,-9,-9),(99,9,9),'woodcut'))
    # bracket + rim, in the board frame
    pl=box((21.5,-1.625,PL0),(26.5,-1.5,PL1),'steel',.02); 
    for x,y in BRK: pl=boolean(pl,cyl_y(x,y,.14,-3,0,'steel'))
    sh=box((21.5,-7.95,PL1-.125),(26.5,-1.5,PL1),'steel',.02)
    a=math.radians(50); arms=[rod((24+s*2.1,-1.9,PL1+.2),(24+s*RR*math.sin(a),RC.y+RR*math.cos(a),PL1+.28),.2,'green') for s in(-1,1)]
    L.bracket=join([pl,sh]); L.rim=join([torus(RC,RR,Rr,'green')]+arms)
    # hardware
    L.washer=lathe([(.14,-.065),(.625,-.065),(.625,0),(.14,0)],'zinc',40,closed=True)     # back face at y=0
    head=lathe([(0,-.175),(.15,-.172),(.215,-.14),(.246,-.07),(.246,0)],'zinc',32)
    slot=join([box((-.13,-.3,-.022),(.13,-.09,.022),'dark')]); head=boolean(head,slot); head=boolean(head,box((-.022,-.3,-.13),(.022,-.09,.13),'dark'))
    L.screw=join([head,thread(.125,SLEN,1,'zinc')])                                       # under-head at y=0, tip +y
    L.bolt=join([lathe([(0,.145),(.12,.137),(.21,.10),(.27,.045),(.285,0)],'zinc',32),box((-.125,-.18,-.125),(.125,0,.125),'zinc'),thread(.125,2.0,-1,'zinc')]) # tip -y
    hexp=[(.2526*math.cos(TAU*k/6),.2526*math.sin(TAU*k/6)) for k in range(6)]
    L.nut=boolean(prism(hexp,-.219,0,'zinc'),cyl_y(0,0,.118,-1,1,'zinc',20))
    # strap toggle; pivot at origin, strap runs toward -y
    bar=box((-.19,-.09,-BAR/2),(.19,.09,BAR/2),'zinc',.03); 
    for z0,z1 in((-.85,-.24),(.24,.85)): bar=boolean(bar,box((-.12,-.02,z0),(.12,.5,z1),'steel'))
    L.bar=boolean(bar,cyl_y(0,0,.128,-1,1,'steel',24))
    rail=lambda s,y0,y1:box((min(s*.195,s*.24),y0,-.05),(max(s*.195,s*.24),y1,.05),'strap',.008)
    pin=rod((-.235,0,0),(.235,0,0),.045,'strap',12)
    L.stub=join([rail(1,-STUB,.08),rail(-1,-STUB,.08)])
    ring=torus((0,0,0),.36,.06,'strap',32,10); ring.transform(M.Translation((0,-STRAP-.33,0)))
    L.tail=join([rail(1,-STRAP,-STUB),rail(-1,-STRAP,-STUB),ring])
    fl=lathe([(.15,-GAP),(.52,-GAP),(.55,-.05),(.55,0),(.15,0)],'cap',40,closed=True); arcs=[]
    for c0 in(90,270):
        p=[]; 
        for rr,rg in((.245,range(-50,51,10)),(.2,range(50,-51,-10))): p+=[(rr*math.cos(math.radians(c0+q)),rr*math.sin(math.radians(c0+q))) for q in rg]
        arcs.append(prism(p,0,.35,'cap'))
    L.cap=join([fl]+arcs); L.capcollar=None
    # tools
    def bit(d,l): r=d/2; return lathe([(0,0),(r*1.0,-r*.7),(r,-.35),(r*.82,-.4),(r*.82,-l)],'bitm',20)
    def flute(d,l):
        ms=[bit(d,l)]; r=d/2; bm=bmesh.new(); n=int(l*14); prev=None      # spiral land
        for i in range(n+1):
            y=-.35-(l-1.2)*i/n; c=TAU*y/(d*3.2+.35); a_,b_=[ (r*.995*math.cos(c+q),y,r*.995*math.sin(c+q)) for q in(0,1.0)]; f=[bm.verts.new(a_),bm.verts.new(b_),bm.verts.new((0,y,0))]
            if prev: bm.faces.new((prev[0],prev[1],f[1],f[0])); bm.faces.new((prev[1],prev[2],f[2],f[1])); bm.faces.new((prev[2],prev[0],f[0],f[2]))
            else: bm.faces.new(f)
            prev=f
        bm.faces.new(prev); ms.append(finish(bm,'fl','bitm',50)); return join(ms)
    L.bit14=flute(.25,4.6); L.bit12=flute(.5,4.6)
    sp=prism([(-.375,-.05),(-.375,.05),(.375,.05),(.375,-.05)],-1.05,0,'bitm'); tip=prism([(-.11,0),(0,.42),(.11,0)],-.04,.04,'bitm',M(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1))))
    L.spade=join([sp,tip,rod((0,-1,0),(0,-4.6,0),.125,'bitm')])                           # cutting edge at y=0
    B=-4.2
    L.chuck=lathe([(.32,B),(.55,B-.35),(.82,B-.7),(.86,B-1.7),(.7,B-1.9)],'dark',28)
    dr=[lathe([(.8,B-1.85),(1.15,B-2.1),(1.2,B-3.2)],'dark',32),lathe([(1.22,B-3.2),(1.38,B-3.35),(1.42,B-7.6),(1.25,B-8.1),(.5,B-8.3)],'drill',32),
        box((-.72,B-7.3,-6.2),(.72,B-5.5,-.9),'drill',.4,seg=4),box((-1.35,B-8.3,-8.0),(1.35,B-4.2,-6.0),'dark',.35,seg=3),box((-.3,B-5.55,-2.4),(.3,B-5.0,-1.35),'dark',.12)]
    L.drill=join(dr)
    lv=box((0,-.95,0),(18,0,2.2),'yellow',.08); L.level=join([lv,box((7.8,-1.0,.75),(10.2,.02,1.55),'white',.05),rod((8.1,-.98,1.15),(9.9,-.98,1.15),.2,'vial'),rod((8.82,-1.12,1.15),(9.18,-1.12,1.15),.11,'white'),
        box((8.72,-1.2,.9),(8.75,-1.0,1.4),'dark'),box((9.25,-1.2,.9),(9.28,-1.0,1.4),'dark')])
    L.pencil=lathe([(0,0),(.03,-.12),(.1,-.5),(.1,-6.5)],'yellow',10); L.mark=join([box((-.3,-.012,-.03),(.3,0,.03),'pencil'),box((-.03,-.012,-.3),(.03,0,.3),'pencil')])
    L.driver=join([rod((0,0,0),(0,-5,0),.12,'bitm'),lathe([(.3,-4.8),(.52,-5.2),(.56,-7.6),(.42,-8.8),(.15,-9)],'orange',12)])
    wr=boolean(join([cyl_y(0,0,.5,-.2,0,'zinc',28)]),prism([(p*1.03,q*1.03) for p,q in hexp],-1,1,'zinc')); L.wrench=join([wr,box((-6,-.17,-.22),(-.44,-.03,.22),'zinc',.05)])
    hd=join([box((-2.6,-.05,-.75),(2.6,0,.75),'bitm',.015),rod((0,-.05,0),(0,-1.1,0),.13,'bitm')]); L.trowel=join([hd,lathe([(.2,0),(.42,-.4),(.45,-3.2),(.3,-3.9),(.1,-4)],'orange',20,xf=M.Translation((0,-1,0)))])
    L.nozzle=join([box((-1.6,-1.4,-.35),(1.6,-.12,.35),'dark',.12),lathe([(.4,-1.2),(.65,-2.4),(.65,-7)],'dark',24),torus((0,0,0),.7,.12,'orange',28,8)]) ; 
    L.vac=join([box((-1.6,-1.4,-.35),(1.6,-.12,.35),'dark',.12),lathe([(.35,-1.2),(.65,-2.4),(.65,-14)],'dark',24),lathe([(.68,-2.6),(.68,-3.4)],'orange',24)])
    rnd=random.Random(4); sp=[]
    for q in range(46):
        x=rnd.gauss(0,.28); z=-.3-abs(rnd.gauss(0,.8)); s=rnd.uniform(.025,.07); sp.append(box((x-s,-.02,z-s*.7),(x+s,0,z+s*.7),'dust'))
    L.dust=join(sp); L.crumb=box((-.05,-.04,-.045),(.05,.04,.045),'dust')
    L.arrow=join([rod((0,0,0),(0,-6,0),.45,'orange'),lathe([(1.2,-6),(0,-8.6)],'orange',28)])
    # safety gear, resting on the bench (z up)
    def lens(s): return box((s*1.35-1.15,-.06,.12),(s*1.35+1.15,.06,1.75),'lens',.05)
    L.glasses=join([lens(-1),lens(1),box((-2.75,-.1,1.6),(2.75,.1,1.85),'dark',.08),box((-.32,-.1,.9),(.32,.1,1.7),'dark',.08)]+[box((s*2.68-.07,-.05,1.35),(s*2.68+.07,5,1.62),'dark',.05) for s in(-1,1)]+[box((s*2.68-.07,4.8,0),(s*2.68+.07,5.05,1.55),'dark',.05) for s in(-1,1)])
    dome=lathe([(2.35,0),(2.42,.12),(2.2,.8),(1.6,1.6),(.8,2.05),(0,2.15)],'white',40,xf=M.Rotation(math.pi/2,4,'X')@M.Diagonal((1,1,1.2,1)),angle=70)
    L.mask=join([dome,lathe([(.7,1.95),(.72,2.25),(.6,2.3)],'cap',28,xf=M.Rotation(math.pi/2,4,'X')),torus((0,0,.12),2.42,.1,'white',48,8)])
    L.bench=join([box((-70,-40,-2.5),(70,52,0),'bench',.15)]); L.riser=box((-1.75,-4,0),(1.75,4,1.5),'wood',.08)
    L.jaw=join([box((-1.6,.02,0),(1.6,2.6,1.9),'wood',.1),box((-1.6,-4.1,0),(1.6,-1.52,1.9),'wood',.1)])
    L.floor=box((-900,-900,-34),(900,900,-33.9),'white')
    return L
