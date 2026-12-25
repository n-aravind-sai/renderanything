"""Bespoke sewn gloves and navy coveralls. Two-link arms with a fixed end effector at each grip."""
from shop_art import *
navy=mat('Navy cotton twill','102137',.79,.01,'304a67',(.65,)*3,.21)
tape=mat('Navy binding','101c2c',.77,.04,'1d3043',(1,)*3,.145)
thread=mat('Topstitch','78828a',.72)
hide=mat('Golden suede','804214',.66,0,'d5943e',(1.15,)*3,.25)
palm=mat('Palm suede','513018',.69,0,'905324',(1.15,)*3,.2)
pad=mat('Synthetic palm patch','222328',.58,0,'424441',(2,)*3,.2)
welt=mat('Piping','593314',.69)
yarn=mat('Waxed thread','f5cd84',.74)
stripe=mat('High visibility piping','f2a840',.54)

def loft(name,rings,m,parent=None,cloth=0,N=28):
    # Section list contains centers, two radii, and local orthonormal directions.
    v=[];f=[]
    for j,(p,a,b,u,w) in enumerate(rings):
        for k in range(N):
            t=2*pi*k/N
            ripple=1+cloth*(.062*sin(4*t+.54*j)+.026*sin(9*t-.75*j)+.03*cos(3*t-j*1.31))
            v.append(V(p)+V(u)*a*cos(t)*ripple+V(w)*b*sin(t)*ripple)
        if j:
            for k in range(N):
                i=(j-1)*N+k;l=(j-1)*N+(k+1)%N
                f.append((i,l,l+N,i+N))
    f+=[tuple(reversed(range(N))),tuple(range(len(v)-N,len(v)))]
    o=mesh(name,v,f,m,par=parent,sm=True)
    mod=o.modifiers.new('Tailored curves','SUBSURF');mod.levels=1;mod.render_levels=2 if cloth else 1
    return o
def zshape(n,coords,m,par,cloth=0):
    return loft(n,[((x,y,z),a,b,(1,0,0),(0,1,0)) for x,y,z,a,b in coords],m,par,cloth)
def oval(n,p,a,b,r,m,par):
    line(n,[(p[0]+a*cos(i*pi/24),p[1]+b*sin(i*pi/24),p[2]) for i in range(48)],r,m,par,True)
def digit(n,path,h,thumb=False):
    pts=[V(row[:3]) for row in path];rings=[]
    for i,(x,y,z,r) in enumerate(path):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        u=V((1,0,0)) if not thumb else V((.45,-.8,0)).normalized()
        w=t.cross(u).normalized();u=w.cross(t).normalized()
        rings.append(((x,y,z),r,.91*r,u,w))
    o=loft(n,rings,hide,h,N=16)
    o.data.materials.append(pad)
    for f in o.data.polygons:
        if f.index>=16*(len(rings)-4):f.material_index=1
    for sign in [-1,1]:
        edge=[V(p)+sign*u*a*.89+w*b*.41 for p,a,b,u,w in rings]
        line('Glove seam',edge,.51,welt,h)
        for a,b in zip(edge[1:-1],edge[2:]):
            line('Saddle stitch',[a.lerp(b,.16),a.lerp(b,.63)],.24,yarn,h)
    for k in [3,5]:
        p,a,b,u,w=rings[k]
        line('Flex seam',[V(p)+u*(a*cos(t))+w*(b*sin(t)) for t in [pi*i/12 for i in range(25)]],.38,welt,h)
    return o

def glove(name,crank):
    h=group(name)
    # The grip sits on X. The palm arches over the top and the thumb wraps from behind.
    if crank:
        shape=[(0,64,47,31,20),(0,49,42,39,24),(0,27,36,49,26),(0,2,33,48,22),(0,-13,29,44,19),(0,-22,26,35,11)]
        wrist=(0,66,49)
    else:
        shape=[(0,65,40,31,19),(0,45,33,41,24),(0,19,26,48,25),(0,-8,25,48,24),(0,-30,23,44,21),(0,-43,17,36,13)]
        wrist=(0,66,43)
    loft('Glove dorsum', [((x,y,z),a,b,(1,0,0),(0,0,1)) for x,y,z,a,b in shape],hide,h,.34)
    # Four individually fitted finger envelopes.
    for j in range(4):
        x=(j-1.5)*21.3
        if not crank:x=-x
        d=[0,2,.6,-6][j]
        if crank:
            path=[(x*.89,3,34,11),(x,-9,30,12),(x,-19,24,11.8),(x,-24,13,10.7),(x,-25,4,10.5),(x,-23,-7,10),(x,-17,-16,9.65),(x,-10,-21,9.4),(x,-4-d,-24,8.2),(x,2-d,-24,3.4)]
        else:
            path=[(x*.84,-12,25,10.3),(x,-26,23,12.2),(x,-39,18,11.7),(x,-48,9,11.2),(x,-53,-3,10.6),(x,-54,-13,10.3),(x,-53.5,-24,10.15),(x,-52,-34-d,9.3),(x,-51,-40-d,7.8),(x,-50,-44-d,3.7)]
        digit(['Index','Middle','Ring','Little'][j]+' finger',path,h)
    if crank:
        path=[(-25,40,43,15),(-37,31,38,17),(-45,21,29,15),(-51,12,19,13),(-53,2,11,12.6),(-53,-10,5,11.6),(-50,-21,1,11),(-45,-29,0,7),(-41,-32,1,3)]
    else:
        path=[(23,30,33,15),(36,32,22,17),(39,32,12,15),(35,36,1,13),(29,41,-9,12),(23,48,-17,11.4),(14,53,-24,11),(8,53,-29,8),(4,53,-31,3)]
    digit('Opposing thumb',path,h,True)
    # Reinforced dorsal panel, curved seams and welt.
    y0=12 if crank else -6
    zc=46 if crank else 39
    # Contoured gauntlet closes the wrist between the hand and forearm.
    loft('Elastic throat', [((0,y,z),u,v,(1,0,0),(0,0,1)) for y,z,u,v in
        [(27,zc-12,33,18),(42,zc-6,38,25),(64,zc+2,37,26),(79,zc+8,32,23),(89,zc+12,21,18)]],palm,h,.31)
    for y in (44,49,54,59):
        line('Gauntlet gather',[(35*cos(i*pi/16),y,zc-6+(y-44)*.4+24*sin(i*pi/16)) for i in range(17)],.74,welt,h)
    loft('Glove cuff', [((0,y,z),u,v,(1,0,0),(0,0,1)) for y,z,u,v in
        [(35,zc-10,35,22),(47,zc-2,40,28),(58,zc+3,39,29),(65,zc+6,40,30),(71,zc+8,40,30)]],hide,h,.28)
    for y in (57,65):
        line('Cuff welt',[(39.8*cos(i*pi/24),y,zc+(y-52)*.51+29*sin(i*pi/24)) for i in range(48)],.85,welt,h,True)
    for i in [-1,1]:
        line('Back seam',[(i*32,41,53),(i*36,23,49),(i*37,y0,44),(i*36,y0-18,40)],.8,palm,h)
    for j in range(4):
        x=(j-1.5)*20
        z=55 if crank else 49
        o=box('Knuckle guard',(x,y0-6,z-1-abs(x)*.082),(17.6,25,9),palm,4.1,h);o.rotation_euler.x=.16;o.rotation_euler.y=x*.006
        for k in [-6,0,6]:
            box('Flex ridge',(0,k,4.3),(13,2.7,2),pad,.9,o)
    return h,V(wrist)

def sleeve(name,length,w):
    a=group(name)
    rings=[]
    for j in range(47):
        t=j/46
        r=(44+20*t+4*sin(t*pi)) if w else 66+9*t
        r+=2.6*sin(t*23+2)+2.4*cos(t*58)+1.7*sin(t*37)
        if not w and t>.86:r*=1-.12*(t-.86)/.14
        rings.append((1.5*sin(7*t),0,length*t,r,r*.97))
    zshape('Folded twill',rings,navy,a,1)
    if w:
        zshape('Knit liner',[(0,0,z,r,r*.86) for z,r in [(-33,15),(-25,27),(-17,32),(-4,39),(15,40)]],tape,a,.38)
        for k in range(5):oval('Ribbing',(0,0,-19+3*k),31+k*1.77,26+k*1.47,.72,tape,a)
        cyl('Cuff',(0,0,15),46,40,tape,3,a)
        for k in [1,30]:oval('Cuff seam',(0,0,k),46,46,.65,thread,a)
        cyl('Cuff binding',(0,0,6),46.6,4,stripe,.55,a)
        cyl('Snap',(0,-46,19),6,3,iron,.4,a,axis='Y')
    return a
def body():
    coat=group('Mechanic in coveralls',(100,385,0))
    boots=mat('Work boot leather','321e16',.53,.02,'643e25',(1,)*3,.25)
    zshape('Coveralls',[ (0,0,z,a,b) for z,a,b in [(-121,164,113),(-94,171,111),(0,166,116),(41,178,118),(73,169,116),(102,181,127),(140,173,121),(245,184,132),(340,201,143),(417,217,122),(456,181,99),(491,98,80),(505,69,56)]],navy,coat,.56)
    for side in (-1,1):
        shoe=group('Steel toe boot',(100+side*176,330,-905))
        shoe.rotation_euler.z=side*.21
        box('Tread',(0,-41,13),(136,288,26),black,12,shoe)
        box('Boot toe',(0,-78,54),(136,210,77),boots,35,shoe)
        box('Boot ankle',(0,14,87),(136,169,146),boots,46,shoe)
        for z in range(80,137,12):
            for j in (-1,1):line('Laces',[(j*39,-87,z),(-j*39,-85,z+9)],2.6,tape,shoe)
        zshape('Trouser leg',[(side*(93+(-z)*.09),-23,z,a,b) for z,a,b in [(-918,83,81),(-565,83,97),(-494,102,106),(-425,89,97),(-372,99,108),(-230,103,121),(-130,110,125),(-40,102,112),(25,74,80)]],navy,coat,.87)
        zshape('Sleeve head',[(201*side,-24,z,r,r*1.32) for z,r in [(311,38),(354,64),(409,75),(447,68),(469,41),(475,5)]],navy,coat,.5)
    zshape('Belt',[(0,0,z,180,130) for z in (0,2,39,42)],tape,coat)
    zshape('Undershirt',[(0,0,z,80,78) for z in (456,480,602)],tape,coat)
    zshape('Raised collar',[(0,0,z,r,r*.89) for z,r in [(436,110),(456,118),(493,108),(520,101),(523,96)]],navy,coat,.21)
    oval('Collar piping',(0,0,511),102,91,2,tape,coat)
    box('Belt clasp',(0,-133,21),(66,11,45),iron,3,coat)
    box('Storm flap',(0,-124,239),(37,38,395),tape,8,coat)
    for x in [-14,14]:
        line('Flat felled seam',[(x,-143,58),(x,-143,425)],.64,thread,coat)
    for z in range(90,440,76):
        cyl('Snap',(0,-145,z),7,5,iron,1,coat,axis='Y')
    for s in [-1,1]:
        pocket=group('Chest pocket',(s*99,-114,300),coat);pocket.rotation_euler.z=s*.32
        box('Pocket',(0,11,0),(108,44,125),navy,8,pocket)
        box('Pocket flap',(0,-10,49),(113,13,38),tape,5,pocket)
        line('Contrast stitch',[(-50,-11,35),(-50,-11,-48),(0,-11,-60),(50,-11,-48),(50,-11,35)],.9,thread,pocket)
        cyl('Rivet',(0,-17,47),6,4,iron,.5,pocket,axis='Y')
        box('Yoke stripe',(0,6,82),(115,38,5),stripe,2,pocket)
        if s==-1:
            for x in [-34,-22]:
                cyl('Paint pencil',(x,-12,16),4,122,red if x==-34 else brass,1,pocket)
                cyl('Pen cap',(x,-12,72),4.6,16,steel,.5,pocket)
    # Cropped shot. Neck line is above the camera's upper edge.
    return coat

def key(o,frame,rot=False):
    o.keyframe_insert(data_path='location',frame=frame)
    if rot:o.keyframe_insert(data_path='rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler',frame=frame)
def arm(name,sign):
    lower=sleeve(name+' forearm',254,True)
    upper=sleeve(name+' upper arm',292,False)
    def pose(i,wrist,shoulder):
        delta=shoulder-wrist
        l=delta.length;v=delta.normalized()
        assert 45<l<546,(i,l)
        dist=(l*l+254**2-292**2)/(2*l)
        pole=V((sign*.66,.37,-.83))
        elbow=wrist+dist*v+(pole-v*pole.dot(v)).normalized()*sqrt(max(0,254**2-dist**2))
        for o,p,q in [(lower,wrist,elbow),(upper,elbow,shoulder)]:
            o.location=p
            o.rotation_mode='QUATERNION'
            old=o.rotation_quaternion.copy()
            rot=(q-p).to_track_quat('Z','Y')
            if old.dot(rot)<0:rot.negate()
            o.rotation_quaternion=rot
            key(o,i,True)
    return pose
