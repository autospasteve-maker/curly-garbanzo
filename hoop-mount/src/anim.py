"""state(t): poses every part for time t. Returns overlay info. No keyframes, so any frame can be rendered on its own."""
import json,math,os
from parts import *
from script import TITLES
R=lambda deg,ax:M.Rotation(math.radians(deg),4,ax)
T=lambda x,y,z:M.Translation((x,y,z))
def E(t,a,b):
    u=min(1,max(0,(t-a)/(b-a))) if b>a else float(t>=a); return u*u*(3-2*u)
lin=lambda t,a,b:min(1,max(0,(t-a)/(b-a)))
mix=lambda a,b,u:a+(b-a)*u
def mixv(a,b,u): return tuple(mix(p,q,u) for p,q in zip(a,b))
def pulse(t,a,b,f=.3): return min(E(t,a,a+f),1-E(t,b-f,b))
BY=-GAP            # mounted board stand-off
Z=lambda y:y-2.75  # board y -> wall z
class Anim:
    def __init__(s,L,cues):
        s.L=L; s.C={c['id']:(c['start'],c['end']) for c in cues['cues']}; s.total=cues['total']; s.pool={}
        st={}
        for c in cues['cues']: st.setdefault(c['step'],c['start']-.45)
        st[1]=0; s.steps=st
        C=s.C
        s.shots=[(0,s.s0),(C['1b'][0]-.45,s.s1a),(C['1d'][0]-.5,s.s1b),(C['1h'][0]-.3,s.s1c),(st[2],s.s2),(st[3],s.s3),(st[4],s.s4),(st[5],s.s5),(st[6],s.s6a),(C['6b'][0]-.35,s.s6b),(C['6d'][0]-.5,s.s6d),
                 (st[7],s.s7),(C['7d'][0]-.4,s.s7d),(st[8],s.s8a),(C['8b'][0]-.35,s.s8b),(C['8c'][0]-.5,s.s8c),(st[9],s.s9a),(C['9b'][0]-.45,s.s9b),(C['9d'][0]-.6,s.s9d)]
    # ---- plumbing
    def show(s,key,me,mtx=None,hl=0):
        o=s.pool.get(key)
        if o is None: o=s.pool[key]=bpy.data.objects.new(key,me); scene().collection.objects.link(o)
        if o.data!=me: o.data=me
        o.matrix_world=mtx or M(); o.color=(hl,0,0,1); s.vis[key]=(me.name,tuple(round(v,4) for r in o.matrix_world for v in r),round(hl,2))
    def cam(s,eye,tgt,lens=40): s.camera=(tuple(eye),tuple(tgt),lens)
    def label(s,text,sub,at,dx,dy,a=1,b=None):
        if a>.01: s.o['labels'].append(dict(text=text,sub=sub,at=tuple(at),dx=dx,dy=dy,a=a))
    def tag(s,text,a=1,kind='info'):
        if a>.01: s.o['tags'].append(dict(text=text,a=a,kind=kind))
    def line(s,p,q,a=1): 
        if a>.01: s.o['lines'].append(dict(p=tuple(p),q=tuple(q),a=a))
    def state(s,t):
        s.vis={}; s.o=dict(labels=[],tags=[],lines=[],dim=0); s.sun=(-.45,-.75,.75); s.t=t
        i=max(k for k,(a,_) in enumerate(s.shots) if t>=a-1e-6); s.o['shot']=i; s.o['shot_start']=s.shots[i][0]
        step=max(k for k,a in s.steps.items() if t>=a-1e-6); s.o['step']=step; s.o['title']=TITLES[step]
        s.shots[i][1](t)
        s.o['dim']=max([v[2] for v in s.vis.values()]+[0]); s.o['cam']=s.camera
        for k,o in s.pool.items(): o.hide_render=k not in s.vis
        return s.o
    # ---- assemblies
    def bench(s,risers=False):
        s.show('bench',s.L.bench)
        if risers:
            for x in(-16,-6,6,16): s.show(f'riser{x}',s.L.riser,T(x,0,0))
    def wall(s,holes={},patched=True,caps=(),dust=()):
        s.show('rest',s.L.wall_rest if patched else s.L.wall_chip); s.show('mortar',s.L.mortar)
        for b in range(3): s.show(f'blk{b}',s.L.wallblk(b,{i:d for i,d in holes.items() if int(TOG[i][0]//16)==b}))
        if patched:
            for k,p in enumerate(s.L.patchdry): s.show(f'patch{k}',p)
        for i in caps: s.show(f'cap{i}',s.L.cap,T(TOG[i][0],0,Z(TOG[i][1])))
    def cutwall(s,holes,hl=0): s.show('crest',s.L.cut_rest); s.show('cmort',s.L.cut_mortar); s.show('cblk',s.L.cutblk(holes),None,hl)
    def toggle(s,i,piv,ang,cap,tail=M(),hl=0,hls=None):
        x,z=TOG[i][0],Z(TOG[i][1]); h=dict(bar=hl,strap=hl,cap=hl); h.update(hls or {})
        s.show(f'bar{i}',s.L.bar,T(x,piv,z)@R(ang,'X'),h['bar']); s.show(f'stub{i}',s.L.stub,T(x,piv,z),h['strap'])
        if tail is not None: s.show(f'tail{i}',s.L.tail,T(x,piv,z)@tail,h['strap'])
        if cap is not None: s.show(f'cap{i}',s.L.cap,T(x,cap,z),h['cap'])
    def drill(s,tip,rot,bit,spin,hl=0):
        m=T(*tip)@rot; sp=m@R(spin,'Y'); s.show('drill',s.L.drill,m,hl); s.show('chuck',s.L.chuck,sp,hl); s.show('bit',bit,sp,hl)
    def boardset(s,root,bracket=True,hl=0,hb=None,cut=False):
        s.show('board',s.L.boardcut if cut else s.L.boardrec[4],root,hl)
        if bracket and not cut:
            h=hl if hb is None else hb; s.show('bracket',s.L.bracket,root,h); s.show('rim',s.L.rim,root,h)
            for k,(x,y) in enumerate(BRK):
                s.show(f'bolt{k}',s.L.bolt,root@T(x,-.25,y),h); s.show(f'bw{k}',s.L.washer,root@T(x,-1.625,y),h); s.show(f'nut{k}',s.L.nut,root@T(x,-1.69,y),h)
    # ---- STEP 1
    def lay(s,t,h):
        """all parts on the bench; h = highlights by group"""
        C=s.C; L=s.L; s.bench(); g=lambda k:h.get(k,0)
        sl=lambda c,n=0,d=.7:1-E(t,C[c][0]+n-.1,C[c][0]+n-.1+d)
        s.show('board',L.board[0],T(-24-70*sl('1b'),0,0)@R(-90,'X'),g('board'))
        m=T(-24,8+60*sl('1c',0,.9),RC.z+Rr)@R(180,'X'); s.show('bracket',L.bracket,m,g('rim')); s.show('rim',L.rim,m,g('rim'))
        for i in range(6):
            d=-26*sl('1d',i*.11); m=T(-22+i*2.35,-5.2+d,.26)@R(-4.2,'X')@R(90,'Y')
            s.show(f'bar{i}',L.bar,m,g('tog')); s.show(f'stub{i}',L.stub,m,g('tog')); s.show(f'tail{i}',L.tail,m,g('tog')); s.show(f'cap{i}',L.cap,m@T(0,-4.6,0),g('tog'))
            s.show(f'screw{i}',L.screw,T(-6+i*1.3,-6.2-26*sl('1e',i*.1),.246)@R(-1.7,'X'),g('screw'))
        for i in range(4):
            s.show(f'bolt{i}',L.bolt,T(5.5+i*1.4,-5.4-26*sl('1f',i*.1),.285)@R(4.4,'X'),g('bolt'))
            s.show(f'nut{i}',L.nut,T(5.5+i*1.4,-9.3-26*sl('1f',1.2+i*.1),0)@R(-90,'X'),g('bolt'))
        for i in range(10): s.show(f'w{i}',L.washer,T(13+(i%5)*1.7,-6-1.9*(i//5)-26*sl('1g',i*.05,.6),0)@R(-90,'X'),g('wash'))
        s.show('glasses',L.glasses,T(19,-17-26*sl('1h',.1),0),g('safe')); s.show('mask',L.mask,T(29,-11-26*sl('1h',.8),0),g('safe'))
    def s0(s,t):
        """opening line: the finished job"""
        s.done(); s.cam((8,-60,15),(24,-8,-3.5),36)
    def s1a(s,t):
        C=s.C; b=pulse(t,C['1b'][0],C['1b'][1]+.3); r=pulse(t,C['1c'][0],C['1c'][1]+.4)
        s.lay(t,dict(board=b,rim=r)); s.cam((0,-52,48),(0,10,0),36)
        s.label('2x6 board','1-1/2 x 5-1/2 x 48 in.',(-14,1.5,1.5),-60,190,E(t,C['1b'][0]+.6,C['1b'][0]+.9))
        s.label('Rim bracket and rim','Steel plate, about 5 x 3 in., 4 holes',(2.4,9.6,3.4),330,-60,E(t,C['1c'][0]+.8,C['1c'][0]+1.1))
    def s1b(s,t):
        C=s.C; h=dict(tog=pulse(t,C['1d'][0],C['1e'][0]),screw=pulse(t,C['1e'][0],C['1f'][0]),bolt=pulse(t,C['1f'][0],C['1g'][0]),wash=pulse(t,C['1g'][0],C['1h'][0]))
        s.lay(t,h); u=E(t,C['1f'][0]-.5,C['1f'][0]+.4); s.cam(mixv((-11,-30,19),(10.5,-27,17),u),mixv((-11,-7,0),(10.5,-6.5,0),u),38)
        s.label('6 strap toggles','1/4-20 thread',(-17.3,-5.2,.4),0,-200,h['tog']); s.label('6 machine screws','1/4-20 x 4 in.',(-2.1,-5,.3),110,-215,h['screw'])
        s.label('4 carriage bolts + 4 nuts','1/4-20 x 2 in.',(7.6,-6,.3),-60,-220,h['bolt']); s.label('10 fender washers','1/4 x 1-1/4 in.',(16.4,-6,.1),60,-215,h['wash'])
    def s1c(s,t):
        C=s.C; a=C['1h'][0]; s.lay(t,dict(safe=pulse(t,a+.5,C['1h'][1]+.2)*.0)); s.cam((2,-54,50),(2,4,0),33); f=E(t,a+1.2,a+1.6)
        for q in(('2x6 board','48 in.',(-16,2.7,1.5),-120,-115),('Rim bracket and rim','',(8,20,.7),250,-60),('6 strap toggles','',(-15,-12,.3),-60,130),('6 machine screws','1/4-20 x 4 in.',(-2.1,-6.2,.3),-50,92),
                  ('4 carriage bolts + nuts','1/4-20 x 2 in.',(8,-9.3,.2),0,116),('10 fender washers','1/4 x 1-1/4 in.',(18,-5.5,.1),30,-105),('Eye protection','',(21.7,-14,1.6),95,30),('Dust mask','',(29.5,-10,2),40,-130)): s.label(*q,f)
        s.tag('Stay clear of electrical conduit',E(t,a+2.6,a+3),'warn')
    # ---- STEP 2
    def s2(s,t):
        C=s.C; a,b=C['2a']; L=s.L; s.wall(patched=False); h=pulse(t,a+1.2,b-.6); dry=E(t,b-.9,b+.3)
        st=[a+3.3+.75*k for k in range(3)]
        for k,((c,r,_),q) in enumerate(zip(CHIPS,st)):
            u=lin(t,q+.12,q+.62)
            if u>0:
                x0=c[0]-r[0]*1.5; s.show(f'patch{k}',(L.patchdry if dry>=.999 else L.patch)[k],T(x0*(1-u),0,0)@M.Diagonal((max(u,.02),1,1,1)),h*(1-dry))
        q=[(t0,c) for t0,(c,_,_) in zip(st,CHIPS)]; pts=[(st[0]-.9,(16,-7,-6))]
        for t0,(c,r,_) in zip(st,CHIPS): pts+=[(t0,(c[0]-r[0]*1.5-.4,-.36,c[2])),(t0+.62,(c[0]+r[0]*1.5+.6,-.36,c[2]))]
        pts.append((st[2]+1.5,(46,-9,-4)))
        if pts[0][0]<=t<=pts[-1][0]:
            for (t0,p),(t1,r) in zip(pts,pts[1:]):
                if t0<=t<=t1: pos=V(mixv(p,r,E(t,t0,t1))); lift=math.sin(math.pi*lin(t,t0,t1))*(.8 if p[1]>-1 and r[1]>-1 and abs(r[0]-p[0])>0 and r[2]!=p[2] else 0); break
            s.show('trowel',L.trowel,T(pos.x,pos.y-lift,pos.z)@R(90,'Y')@R(7,'Z'),0)
        s.cam((19,-31,1),(27.5,0,-8),42)
        s.label('Surface chip','up to 1/4 in. deep',(27,0,-7.4),-330,-170,pulse(t,a+1.3,a+3.6)); s.label('Quikrete patching compound','let it dry',(27.3,0,-7.4),-330,-170,E(t,a+4.6,a+5)*(1-E(t,C['2b'][0]-.4,C['2b'][0]-.1)))
        s.tag('Optional step',E(t,a,a+.4)*(1-E(t,C['2b'][0]-.3,C['2b'][0]))); s.tag('Cosmetic only. Never set anchors in it.',E(t,C['2b'][0],C['2b'][0]+.4),'warn')
    # ---- STEP 3
    def flat(s,u=0,lift=0):
        """board on risers, u=0 front up, u=1 back up"""
        return T(0,0,1.5+.75+lift)@R(-90+180*u,'X')@T(-24,.75,-2.75)
    def s3(s,t):
        C=s.C; L=s.L; s.bench(True); a=C['3a'][0]; b=C['3b'][1]; c0,c1=C['3c']
        order=[0,1,2,3,5,4]; tt=[a+1.0+i*.72 for i in range(6)]; bb=[C['3b'][0]+2.0+i*.5 for i in range(4)]
        ev=[(q,TOG[i],.62) for q,i in zip(tt,order)]+[(q,p,.44) for q,p in zip(bb,[BRK[0],BRK[2],BRK[3],BRK[1]])]
        f0=c0+.1; u=E(t,f0,f0+1.1); lift=5.5*math.sin(math.pi*u) ; sp=[c0+2.9+i*.78 for i in range(4)]
        n=sum(t>=q+d*.14 for q,_,d in ev); k=sum(t>=q+.27 for q in sp)
        # boards are stored in TOG+BRK order, so build the exact set of finished holes
        done=[p for q,p,d in ev if t>=q+d*.14]
        me=L.boardrec[k] if n==10 else s.partial(done)
        s.show('board',me,s.flat(u,lift),0)
        if k: pass
        def path(ev,off,top,depth,spin,bit,h0):
            t0=ev[0][0]-.6; t1=ev[-1][0]+ev[-1][2]+.6
            if not t0<=t<=t1: return
            pos=V((ev[0][1][0],ev[0][1][1],h0)); prev=(t0,ev[0][1],h0)
            keys=[(t0,ev[0][1],h0)]
            for q,p,d in ev: keys+=[(q,p,.35),(q+d*.55,p,depth),(q+d*.85,p,.35)]
            keys.append((t1,ev[-1][1],h0))
            for (ta,pa,ha),(tb,pb,hb) in zip(keys,keys[1:]):
                if ta<=t<=tb:
                    w=E(t,ta,tb); x,y=mixv(pa,pb,w); h=mix(ha,hb,w); break
            s.drill((x-24,off(y),top+h),R(35,'Z')@R(-90,'X')@R(180,'Y'),bit,t*1700%360,0)
        path(ev,lambda y:y-2.75,3.0,-1.85,1,L.bit14,9); path([(q,p,.74) for q,p in zip(sp,[BRK[0],BRK[1],BRK[2],BRK[3]])],lambda y:2.75-y,3.0,-.25,1,L.spade,9)
        v=E(t,f0+.2,f0+1.5); s.cam(mixv((-7,-46,37),(-6,-23,19),v),mixv((0,0,1.5),(0,0,2),v),mix(36,40,v))
        f=s.flat(0) 
        w=lambda x,y:f@V((x,-1.5,y)); q=1-E(t,c0-.3,c0)
        s.label('6 toggle holes','1/4 in.',w(*TOG[1]),-60,-190,E(t,C['3b'][0],C['3b'][0]+.3)*q)
        for i in(0,2,3,4,5): s.ring(w(*TOG[i]),E(t,C['3b'][0],C['3b'][0]+.3)*q)
        s.ring(w(*TOG[1]),E(t,C['3b'][0],C['3b'][0]+.3)*q)
        s.label('4 bracket holes','1/4 in.',w(*BRK[1]),330,-190,E(t,C['3b'][0]+2,C['3b'][0]+2.3)*q)
        g=s.flat(1); s.label('Recess, 1/4 in. deep','3/4 in. spade bit, on the BACK',g@V((BRK[0][0],0,BRK[0][1])),-300,190,E(t,sp[0]+.7,sp[0]+1.0)); s.tag('Back of board',E(t,f0+1.2,f0+1.6))
    def ring(s,p,a):
        if a>.01: s.o.setdefault('rings',[]).append(dict(p=tuple(p),a=a))
    def partial(s,done):
        L=s.L; k=('p',tuple(done)); 
        if k not in L._w:
            me=L.board[0] if not done else s.partial(done[:-1])
            if done: me=boolean(me,cyl_y(done[-1][0],done[-1][1],.125,-3,1,'woodcut'))
            if done: me.name='pb'+str(len(done))
            L._w[k]=me
        return L._w[k]
    # ---- STEP 4
    def s4(s,t):
        C=s.C; L=s.L; s.bench(); a,ae=C['4a']; b,be=C['4b']; c,ce=C['4c']; root=T(-24,0,0)
        for x in(-16,16): s.show(f'jaw{x}',L.jaw,T(x,0,0))
        s.show('board',L.boardrec[4],root)
        hb=pulse(t,a,ae+.2)
        for k,(x,y) in enumerate(BRK): s.show(f'bolt{k}',L.bolt,root@T(x,-.25+7*(1-E(t,a+.7+k*.55,a+1.7+k*.55)),y),hb)
        o0=ae-.1; o=E(t,o0,o0+1.3); az=math.radians(mix(68,-139,o))   # orbit from the back, around the right end, to the front
        r=mix(20,20.5,o)+7*math.sin(math.pi*o); eye=(r*math.cos(az),-.8+r*math.sin(az),mix(9.5,5.2,o)+9*math.sin(math.pi*o)); s.cam(eye,mixv((0,0,2.6),(-.3,-2.2,2.8),o),40)
        W0=(-25,-5,0,-30)   # wrench start angles that clear the shelf and the bench
        s.sun=mixv((.35,.8,.75),(-.45,-.75,.75),o)
        p=1-E(t,b+.9,b+1.9)
        if t>b+.5:
            m=root@T(0,-26*p,0); hh=pulse(t,b+.8,b+2.3); s.show('bracket',L.bracket,m,hh); s.show('rim',L.rim,m,hh)
        wt=be-2.0; hw=pulse(t,wt,c+.0)
        for k,(x,y) in enumerate(BRK):
            q=1-E(t,wt+k*.14,wt+.55+k*.14)
            if t>wt+k*.14: s.show(f'bw{k}',L.washer,root@T(x,-1.625-2.7*q,y),hw)
            q=1-E(t,wt+.95+k*.16,wt+1.9+k*.16)
            if t>wt+.95+k*.16: s.show(f'nut{k}',L.nut,root@T(x,-1.72-2.4*q,y)@R(720*q+W0[k],'Y'),hw)
        for k in range(4):                 # wrench each nut the last 0.03 in.
            q0=c+.05+k*.5; u=E(t,q0+.08,q0+.42)
            if t>q0: x,y=BRK[k]; s.show(f'nut{k}',L.nut,root@T(x,-1.72+.03*u,y)@R(W0[k]+30*u,'Y'),pulse(t,c,ce+.8))
            if q0<=t<q0+.5: s.show('wrench',L.wrench,root@T(x,-1.72+.03*u,y)@R((180 if x>24 else 0)+W0[k]+30*u,'Y'),0)
        s.tag('Back of board',E(t,a,a+.3)*(1-E(t,o0,o0+.4))); s.tag('Front of board',E(t,o0+1,o0+1.4))
        s.label('Carriage bolt','1/4-20 x 2 in., head sits in the recess',root@V((BRK[1][0],-.1,3.75)),-420,-150,E(t,a+2.4,a+2.8)*(1-E(t,o0-.1,o0+.1)))
        s.label('Bracket','holds the rim',root@V((22.0,-1.63,2.7)),-330,-60,E(t,b+1.8,b+2.1)*(1-E(t,wt+.1,wt+.4)))
        s.label('Washer, then nut','x 4, front side',root@V((22.38,-1.8,1.63)),-330,150,E(t,wt+1.3,wt+1.6))
    # ---- wall cameras
    WIDE=((8,-68,26),(24,-6,-2.5),36)
    # ---- STEP 5
    def s5(s,t):
        C=s.C; L=s.L; s.wall(); a=C['5a'][0]; b,be=C['5b']; c,ce=C['5c']; s.cam(*s.WIDE)
        u=E(t,a-.2,a+1.3); d=E(t,ce-1.0,ce-.3); e=E(t,ce-.4,ce+.7); root=T(0,-34*(1-u)-16*d,-2.75-62*e)
        if t>a-.2 and e<1: s.boardset(root,hl=pulse(t,a,a+2.0)*.0)
        lu=E(t,a+1.3,a+1.9)*(1-E(t,ce-1.7,ce-1.2)); 
        if lu>0: s.show('level',L.level,T(1,-.35,2.75+14*(1-lu)),0)
        g=E(t,b,b+.3)*(1-E(t,c+.1,c+.4)); s.line((0,-.02,-13),(0,-.02,14),g); s.label('Vertical mortar joint','lines up with the left end',(0,-.1,10),190,-70,g)
        g2=E(t,b+2.6,b+2.9)*(1-E(t,c+.1,c+.4)); s.line((-7,-.02,4),(50,-.02,4),g2); s.line((-7,-.02,-4),(50,-.02,-4),g2); s.label('Centered on one row','equal gap above and below',(46,-.1,4),40,-170,g2)
        s.label('Level','',(10,-.8,4.6),-60,-190,E(t,a+1.8,a+2.0)*(1-E(t,b+.2,b+.5)))
        order=[0,1,2,3,5,4]; m0=c+.1
        for j,i in enumerate(order):
            x,y=TOG[i]; q=m0+j*.3
            if t>=q+.12: s.show(f'mark{i}',L.mark,T(x,0,Z(y)))
            if q<=t<q+.3: s.show('pencil',L.pencil,T(x,-2.2*(1-math.sin(math.pi*lin(t,q,q+.3)))-.03,Z(y)),0)
        s.label('6 toggle marks','',(12,0,1.5),-40,-190,E(t,ce+.1,ce+.4))
    # ---- STEP 6
    def s6a(s,t):
        s.wall(); a,b=s.C['6a']
        for i in range(6): s.show(f'mark{i}',s.L.mark,T(TOG[i][0],0,Z(TOG[i][1])))
        u=E(t,a-.3,a+.9); s.drill((4,-1.0-9*(1-u),1.5),M(),s.L.bit14,0); s.cam((-19,-27,9),(4.5,-7,-.5),38)
        s.label('Hammer mode OFF','drill setting only',(4,-7.0,2.7),150,-150,E(t,a+.9,a+1.2)); s.label('1/4 in. pilot bit','',(4,-2.6,1.6),190,70,E(t,a+.9,a+1.2))
    SEC=((25,-7.5,5.5),(4,-.6,.35),46)
    def s6b(s,t):
        C=s.C; L=s.L; p0,p1=C['6b']; h0,h1=C['6b2']; c0,c1=C['6c']; s.cam(*s.SEC); s.sun=(.75,-.55,.7)
        y1=mix(-1.2,2.3,E(t,p0+.5,p1+.3)); y1=mix(y1,-6.5,E(t,p1+.4,h0+.1)); y2=mix(-6.5,-.05,E(t,h0+.15,h0+.8)); y2=mix(y2,1.1,E(t,h0+.8,c0+.3)); y2=mix(y2,2.6,E(t,c0+.6,c0+1.5)); y2=mix(y2,-8,E(t,c1+.1,c1+.9))
        dp=0 if t<p0+.5 else 9.0 if t>p1+.3 else round(max(0,y1),2); dh=0 if t<h0+.8 else 9.0 if t>c0+1.5 else round(max(0,y2),2)
        H=[]
        if dp>.02: H.append((0,.25,dp if dp<2 else 2))
        if dh>.02: H.append((0,.5,dh if dh<2 else 2))
        s.cutwall(tuple(H)); first=t<h0+.1; y=y1 if first else y2; s.drill((4,y,1.5),M(),L.bit14 if first else L.bit12,t*1300%360,0)
        if t>=p0+.8:                         # crumbs fall in the core and outside
            for k in range(12):
                q=c0+1.0+k*.11; f=t-q
                if 0<f<1.1: s.show(f'cr{k}',L.crumb,T(3.75+.09*(k%5)-.3,1.35+.12*(k%4)+.8*f,1.35-22*f*f)@R(200*f+40*k,'X'))
        s.label('Block face','1-1/4 in. thick',(4,.62,-1.6),-330,130,E(t,p0+.2,p0+.5)); s.label('Hollow core','',(3,3.8,-1.0),170,150,E(t,p0+.4,p0+.7))
        s.label('1/4 in. pilot','',(4,-1.6,1.6),-60,-210,E(t,p0+.5,p0+.8)*(1-E(t,p1+.3,p1+.6))); s.label('1/2 in. bit','',(4,-1.6,1.7),-60,-210,E(t,h0+.7,h0+1.0)*(1-E(t,c1,c1+.3)))
        s.label('Breaks into the hollow core','',(4,2.4,1.7),120,-190,E(t,c0+1.3,c0+1.6)*(1-E(t,c1+.3,c1+.6))); s.tag('Cutaway view',1)
    def s6d(s,t):
        C=s.C; L=s.L; a,b=C['6d']; order=[1,2,3,5,4]; tm=[a-.2+.42*j for j in range(5)]; holes={0:.5}
        for q,i in zip(tm,order):
            if t>=q+.045: holes[i]=.5
        s.wall(holes); s.cam((0,-52,16),(23.5,0,-1),36)
        for i in range(6):
            if i not in holes: s.show(f'mark{i}',L.mark,T(TOG[i][0],0,Z(TOG[i][1])))
        keys=[(tm[0]-.35,(12,-7,1.5))]
        for q,i in zip(tm,order): x,y=TOG[i]; keys+=[(q,(x,-.4,Z(y))),(q+.18,(x,2.2,Z(y))),(q+.32,(x,-.6,Z(y)))]
        keys.append((tm[-1]+.95,(-14,-22,-6)))
        for (ta,p),(tb,r) in zip(keys,keys[1:]):
            if ta<=t<tb: s.drill(mixv(p,r,E(t,ta,tb)),M(),L.bit12,t*1300%360,0); break
        v0=tm[-1]+.75; vo=[4,0,1,2,3,5]; vt=[v0+.6+.36*j for j in range(6)]
        for i in holes:
            j=vo.index(i); k=1-E(t,vt[j]-.05,vt[j]+.18)
            if k>0: s.show(f'dust{i}',L.dust,T(TOG[i][0],0,Z(TOG[i][1])-.02)@M.Diagonal((1,1,k,1)))
        keys=[(v0,(-10,-14,-5))]+[(q,(TOG[i][0],-.02,Z(TOG[i][1])-.85)) for q,i in zip(vt,vo)]+[(vt[-1]+.3,(44,-.02,-2.4)),(vt[-1]+1.1,(66,-14,-6))]
        for (ta,p),(tb,r) in zip(keys,keys[1:]):
            if ta<=t<tb: s.show('vac',L.vac,T(*mixv(p,r,E(t,ta,tb)))@R(0,'X'),0); break
        s.label('6 holes, 1/2 in.','',(12,0,1.5),-30,-200,E(t,tm[-1]+.2,tm[-1]+.5)); 
    # ---- STEP 7
    def s7(s,t):
        C=s.C; L=s.L; s.sun=(.75,-.55,.7); a,ae=C['7a']; b,be=C['7a2']; f,fe=C['7b']; p,pe=C['7c']; q,qe=C['7c2']; n,ne=C['7c3']
        s.cutwall(((0,.5,2),(4,.5,2)))
        ang=90*E(t,a+1.5,a+2.7); piv=mix(-2.6,2.45,E(t,b+.1,be+.2)); ang=mix(ang,0,E(t,f+.9,f+1.9)) if t>f else ang
        piv=mix(piv,PIV,E(t,p+.3,p+1.5)) if t>p else piv
        cap=piv-4.7; cap=mix(cap,0,E(t,q+.2,qe-.1)); w=E(t,n+.55,n+.8); fall=max(0,t-(n+.85))
        bend=T(0,-STUB,0)@R(-24*math.sin(math.pi*lin(t,n+.1,n+.75))*(1 if fall==0 else 0)-60*fall,'X')@T(0,STUB,0)
        tail=T(0,-2.4*fall-.3*w,-26*fall*fall)@bend
        hl=dict(bar=max(pulse(t,a+1.2,a+3.0),pulse(t,f+.5,fe+.2)),strap=max(pulse(t,p,pe+.2),pulse(t,n,ne+.3)),cap=pulse(t,q,qe+.4))
        if b-.2<t<be+.3: hl['bar']=hl['strap']=max(hl['bar'],pulse(t,b-.2,be+.3))
        s.toggle(0,piv,ang,cap,tail if fall<.9 else None,hls=hl)
        v=E(t,b,be+.3); s.cam(mixv((25,-10.5,5.2),(21,-5.0,4.2),v),mixv((4,-3.6,1.1),(4,-.5,1.2),v),mix(48,56,v)); s.tag('Cutaway view',1)
        P=lambda y,z=0:(4.1,y,1.5+z)
        s.label('Metal toggle','1/4-20 thread',P(piv,.0 if ang>45 else .6),130,-230,E(t,a,a+.3)*(1-E(t,b-.2,b))); s.label('Plastic strap','',P(piv-2.6,.05),20,190,E(t,a+.2,a+.5)*(1-E(t,b-.2,b))); s.label('Sliding cap','',P(cap,.5),-110,-200,E(t,a+.4,a+.7)*(1-E(t,b-.2,b)))
        s.label('1/2 in. hole','',(4,.0,1.72),-130,-200,E(t,b,b+.3)*(1-E(t,f-.2,f))); s.label('Flips flat in the hollow core','',P(piv,.8),150,-140,E(t,f+1.6,f+1.9)*(1-E(t,p-.1,p+.2)))
        s.label('Tight behind the block face','',P(PIV+.1,-.7),190,170,E(t,p+1.4,p+1.7)*(1-E(t,q-.2,q))); s.label('Cap tight to the wall','',P(-.06,.45),-190,-190,E(t,qe-.2,qe+.1)*(1-E(t,n-.1,n+.2)))
        s.label('Strap snapped off','flush with the cap',P(-.07,.1),-250,-160,E(t,n+1.0,n+1.3))
    def s7d(s,t):
        a=s.C['7d'][0]; s.wall({i:.5 for i in range(6)},caps=(0,)); s.cam((0,-52,16),(23.5,0,-1),36)
        for j,i in enumerate([1,2,3,5,4]):
            q=a-.1+j*.3; u=E(t,q,q+.5); w=E(t,q+.5,q+.75); piv=mix(-9,2.45,u) if t<q+.5 else mix(2.45,PIV,w); fl=max(0,t-q-1.0)
            if t>q: s.toggle(i,piv,90*(1-E(t,q+.48,q+.6)),mix(piv-4.7,0,E(t,q+.7,q+.95)),T(0,-5*fl,-40*fl*fl) if fl<1.1 else None)
        s.label('6 toggles set','caps tight to the wall',(12,-.05,1.6),-30,-200,E(t,a+2.4,a+2.7))
    # ---- STEP 8
    ORD=[0,1,2,3,5,4]
    def screwpose(s,i,off,spin=0): x,y=TOG[i]; return T(x,BY-1.565-off,Z(y))@R(spin,'Y')
    def screws(s,offs,hl=0):
        for i,o in offs.items():
            if o is None: continue
            s.show(f'screw{i}',s.L.screw,s.screwpose(i,o,-o*300),hl); s.show(f'w{i}',s.L.washer,T(TOG[i][0],BY-1.5-min(o,2.2) if o<.7 else BY-1.5-o,Z(TOG[i][1])),hl)
    def s8a(s,t):
        a,b=s.C['8a']; s.wall({i:.5 for i in range(6)},caps=range(6)); u=E(t,a-.2,b+.3); s.cam(*s.WIDE)
        for i in range(6): s.show(f'stub{i}',s.L.stub,T(TOG[i][0],PIV,Z(TOG[i][1])))
        s.boardset(T(0,mix(-26,BY,E(t,a+.7,b+.4)),-2.75-46*(1-E(t,a-.2,a+1.3))),hl=pulse(t,a,b+.4)*0)
        s.label('Board with bracket attached','',(38,-1.6,2.6),60,-190,E(t,b+.3,b+.6))
    def s8b(s,t):
        C=s.C; L=s.L; a,b=C['8b']; s.sun=(.75,-.55,.7); s.cutwall(((0,.5,2),(4,.5,2))); s.boardset(T(0,BY,-2.75),cut=True)
        for i in(0,4): s.toggle(i,PIV,0,0,None)
        o=mix(9.5,5.6,E(t,a-.1,a+.8)); o=mix(o,3.0,E(t,a+2.0,a+3.4)); o=mix(o,.6,lin(t,a+3.4,b+.3)); h=pulse(t,a,b+.8)
        ws=mix(-2.2,0,E(t,a+.6,a+1.6))       # washer slides up the shank to the head
        s.show('screw0',L.screw,s.screwpose(0,o,-o*300),h); s.show('w0',L.washer,T(4,BY-1.5-o-2.3*(1-E(t,a+.6,a+1.6)) ,1.5)@M() if 0 else T(4,BY-1.565-o+.065+2.6*(1-E(t,a+.6,a+1.6)),1.5),h)
        v=E(t,a+1.8,a+3.2); s.cam(mixv((26,-12,5.6),(23,-7.5,4.8),v),mixv((4,-4.4,.7),(4,-1.6,.7),v),mix(46,50,v)); s.tag('Cutaway view',1)
        s.label('1/4-20 x 4 in. screw + washer','from the FRONT',(4,BY-1.6-o,1.75),-60,-210,E(t,a+.2,a+.5)); s.label('Threads into the toggle','',(4.1,PIV,2.1),170,-190,E(t,b-.1,b+.2))
    def s8c(s,t):
        C=s.C; a,b=C['8c']; d,e=C['8d']; s.wall({i:.5 for i in range(6)},caps=range(6)); s.boardset(T(0,BY,-2.75)); s.cam((8,-58,21),(24,-4,-2),36)
        of={0:.6}; tm=[a-.2+.4*j for j in range(5)]
        for q,i in zip(tm,s.ORD[1:]): of[i]=None if t<q-.1 else mix(12,.6,E(t,q-.1,q+.7))
        ss=[d+.05+j*.62 for j in range(6)]; dr=None
        for q,i in zip(ss,s.ORD):
            if t>=q: of[i]=.6*(1-lin(t,q+.12,q+.5))
            if q<=t<q+.62: dr=(i,q)
        s.screws(of,pulse(t,a,b+.6)); 
        if dr:
            i,q=dr; j=s.ORD.index(i); x,y=TOG[i]; nx=TOG[s.ORD[min(j+1,5)]]; w=E(t,q+.5,q+.62); out=3.4*math.sin(math.pi*w); s.show('driver',s.L.driver,T(mix(x,nx[0],w),BY-1.565-.12-(of[i] or 0)-out-mix(0,.6 if j<5 else 6,w),Z(mix(y,nx[1],w)))@R(t*900%360,'Y'))
        s.label('Start all 6 first','leave them loose',(12,-2.2,1.6),-30,-200,E(t,a+.6,a+.9)*(1-E(t,d-.2,d))); s.tag('Finish by hand. Snug only.',E(t,d,d+.3)*(1-E(t,d+2.4,d+2.6))); s.tag('Overtightening cracks the block',E(t,d+2.6,d+2.9),'warn')
    # ---- STEP 9
    def done(s): s.wall({i:.5 for i in range(6)},caps=range(6)); s.boardset(T(0,BY,-2.75)); s.screws({i:0 for i in range(6)})
    def s9a(s,t):
        a,b=s.C['9a']; s.done(); s.cam(*s.WIDE)
        k=E(t,a,a+.4)*(1-E(t,b+.3,b+.6))
        if k>0:
            for x in(8,40): s.show(f'arr{x}',s.L.arrow,T(x,BY-1.7-1.2*(.5+.5*math.sin((t-a)*5)),0)@M.Diagonal((k,k,k,1)),0)
        s.label('Pull hard','',(8,-6,.4),-150,-190,k); s.tag('Nothing should move or crack',E(t,a+2.0,a+2.3))
    def s9b(s,t):
        C=s.C; L=s.L; a,b=C['9b']; c,d=C['9c']; s.sun=(.75,-.55,.7); u=E(t,a-.1,a+1.3)*(1-E(t,c+.1,d+.2)); s.cam((26,-12,5.6),(4,-2.6,.9),42)
        W=b-a; at=[1.95+0,2.75,3.35,3.85,4.65,5.5,6.35]; k0=W/7.1; hh=[pulse(t,a+q*k0,a+n*k0,.2) for q,n in zip(at,at[1:]+[7.6])]
        s.cutwall(((0,.5,2),(4,.5,2)),hh[4]); BO=BY-2.5*u; s.boardset(T(0,BO,-2.75),cut=True,hl=hh[2])
        s.toggle(4,PIV,0,0,None) if False else None
        so=BY-1.565-7.2*u; wo=BY-1.5-6.2*u; co=-1.15*u; po=PIV+1.35*u
        # the exploded hole is the top one; the lower toggle stays set with its cap on the wall
        s.show('screw0',L.screw,T(4,so,1.5)@R(-900*u,'Y'),hh[0]); s.show('w0',L.washer,T(4,wo,1.5),hh[1]); s.show('cap0',L.cap,T(4,co,1.5),hh[3]); s.show('bar0',L.bar,T(4,po,1.5),hh[5]); 
        s.toggle(4,PIV,0,0,None)
        s.line((4,so-.3,1.5),(4,po+.9,1.5),u*.8)
        names=[('Screw head',(4,so-.1,1.7),-70,-170),('Washer',(4,wo,2.12),30,-240),('Board',(4,BO-.75,2.7),-20,-110),('Toggle cap',(4,co,2.0),-120,-215),('Block face',(4,.62,3.3),-20,-190),('Metal toggle',(4,po,2.4),130,-150),('Hollow core',(3,4.6,-.6),60,130)]
        for i,((n,p,x,y),q) in enumerate(zip(names,at)): s.label(f'{i+1}  {n}','',p,x,y,E(t,a+q*k0,a+q*k0+.25)*(1-E(t,c,c+.3)))
        s.tag('Exploded cutaway',1-E(t,c,c+.3)); s.tag('Everything tightens from the front',E(t,c+.3,c+.6))
    def s9d(s,t):
        a,b=s.C['9d']; s.done(); u=E(t,a-.6,a+4.2); s.cam(mixv((2,-62,8),(8,-60,15),u),(24,-8,-3.5),36); s.o['final']=E(t,a,a+.5)
