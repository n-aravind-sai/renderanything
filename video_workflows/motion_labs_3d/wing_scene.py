"""Pneumatic wing boot and deterministic ice-shedding replay."""

import math

import bpy

from mechanism_batch import phase
from world import Stage, area, box, cylinder, empty, group, in_group, material, mix, surface, tube

LIMIT=1.35


def nose(a, y, lift=0.):
    taper=1.-.066*y
    return ((.330-(.338+lift)*math.cos(a))*taper+.091*y,
            y, (.192+lift)*math.sin(a)*taper)


def wing_point(x,y,z):
    return (x*(1.-.066*y)+.091*y,y,z*(1.-.066*y))


def strip(name, vertices, rows, owner, mat, parent=None):
    width=len(vertices)//rows
    faces=[(i*width+j,(i+1)*width+j,(i+1)*width+j+1,i*width+j+1)
           for i in range(rows-1) for j in range(width-1)]
    obj=surface(name,vertices,faces,mat,owner,parent)
    for p in obj.data.polygons:
        p.use_smooth=True
    return obj


def window_mesh(name,lo,hi,depth,mat,owner,camera):
    v=[]
    for i in range(96):
        a=math.tau*i/96
        for x,y in (lo,hi):
            v.append((x*math.cos(a),y*math.sin(a),depth))
    f=[(2*i,2*i+1,(2*i+3)%192,(2*i+2)%192) for i in range(96)]
    return surface(name,v,f,mat,owner,camera)


class WingStage(Stage):
    def __init__(self,plan):
        super().__init__(plan,(.28,.46,.65))
        self.plane,self.window,self.cut = [group(n) for n in
            ('Generic turboprop wing','Passenger window surround','Visible pneumatic channels')]
        m={
            'rubber':material('Blue charcoal boot rubber','263c48',.12,.54),
            'metal':material('Cool aircraft enamel','8ba6b9',.39,.35),
            'accent':material('Turboprop cowling trim','3e6f86',.43,.32),
            'cut':material('Cut section skin','e3b582',.31,.32),
            'air':material('Compressed air indicator','63d9da',.05,.38,emission=.40),
            'ice':material('Glaze ice','c1edf3',.17,.32,emission=.07),
            'dark':material('Window outer cabin panel','283446',.10,.69),
            'edge':material('Beveled window gasket','638293',.25,.39),
            'panel':material('Window trim','a3bbc2',.20,.50),
            'cloud':material('Cloud bank','b4d1e4',0,.80,emission=.11),
            'sky':material('Atmosphere','6da1ca',0,.77,emission=.55),
        }
        area('High winter daylight',(-4,-2,7),(0,2,0),740,5.4,(.90,.96,1.),self.lighting)
        area('Soft lower reflection',(-3,4,.2),(0,2,0),230,4.3,(.58,.8,1.),self.lighting)
        area('Silver wing rim',(4,2,4),(0,2,0),510,4.,(1.,.88,.71),self.lighting)
        box('Blue atmospheric floor',(3,4,-4.1),(150,150,.2),m['sky'],self.plane,bevel=0)
        self.clouds=empty('Passing cloud field',self.plane)
        for i in range(12):
            x=-12.+i*2.27
            y=6+1.45*math.sin(i*2.02)
            for j in range(3):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(x+j*.42,y,-3.58))
                cloud=bpy.context.object
                cloud.name='Distant cloud lobe'
                cloud.scale=(.81-.11*j,1.05-.14*j,.21+.08*(j%2))
                cloud.data.materials.append(m['cloud'])
                for p in cloud.data.polygons:
                    p.use_smooth=True
                in_group(cloud,self.plane,self.clouds)
        profile=[(.330-.338*math.cos(LIMIT),-.192*math.sin(LIMIT)),
                 (.58,-.124),(1.15,-.092),(1.72,-.047),(2.11,-.005),
                 (1.90,.055),(1.48,.113),(.93,.166),(.56,.190),
                 (.330-.338*math.cos(LIMIT),.192*math.sin(LIMIT))]
        strip('Tapered wing structure',[wing_point(x,y,z) for y in (0,1.2,2.4,3.6,4.8,5.7)
                                        for x,z in profile],6,self.plane,m['metal'])
        surface('Wing root section',[wing_point(x,0,z) for x,z in profile],
                [tuple(range(len(profile)))],m['accent'],self.plane)
        self.rows=tuple(.045+5.65*i/26 for i in range(27))
        self.angles=tuple(mix(-LIMIT,LIMIT,i/42) for i in range(43))
        self.boot=strip('Flexible leading-edge boot',[nose(a,y) for y in self.rows
                       for a in self.angles],len(self.rows),self.plane,m['rubber'])
        self.cut_rows=tuple(.44+5.25*i/26 for i in range(27))
        self.cut_boot=strip('Rubber skin behind the cut',[nose(a,y) for y in self.cut_rows
                            for a in self.angles],len(self.cut_rows),self.cut,m['rubber'])
        line=[wing_point(1.63,y,.063) for y in (.26,1.4,2.6,3.8,5.32)]
        tube('Flap hinge seam',line,.015,m['accent'],self.plane)
        cylinder('Turboprop nacelle',(-.51,1.0,-.18),(1.28,1.0,-.18),.324,m['accent'],self.plane,sides=48,bevel=.071)
        cylinder('Spinner',(-.76,1.,-.18),(-.50,1.,-.18),.19,m['metal'],self.plane,sides=36,bevel=.080)
        self.blades=empty('Slow shutter illustration',self.plane)
        self.blades.location=(-.64,1.,-.18)
        for i in range(4):
            a=i*math.pi/2
            tube('Propeller silhouette',[(0,.12*math.cos(a),.12*math.sin(a)),
                 (.018,.53*math.cos(a+.065),.53*math.sin(a+.065))],.029,m['dark'],self.plane,self.blades)
        window_mesh('Passenger interior frame',(.109,.166),(.63,.82),-.52,m['dark'],self.window,self.camera)
        window_mesh('Window seal',(.104,.158),(.109,.166),-.517,m['edge'],self.window,self.camera)
        window_mesh('Window bevel',(.098,.151),(.104,.158),-.518,m['panel'],self.window,self.camera)
        self.channels=[]
        for j,a in enumerate((-.69,0.,.69)):
            contour=tube('Exposed edge of air channel',[(0,0,0)]*65,.010,m['cut'],self.cut)
            walls=strip('Open-sided flexible pneumatic chamber',[(0,0,0)]*99,3,self.cut,m['rubber'])
            flow=[cylinder('Compressed air marker',(0,0,0),(0,0,.034),.023,m['air'],
                    self.cut,sides=12) for _ in range(4)]
            self.channels.append((a,contour,walls,flow))
        tube('Air feed manifold',[(-.25,-.12,-.40),(-.25,-.12,-.22),(-.057,.10,-.19)],
             .019,m['air'],self.cut)
        self.ice=[]
        for band in range(2):
            a=.09+.48*band
            for i in range(18):
                y=.21+i*.252+(band%2)*.056+.014*math.sin(i*7.30+band)
                center=nose(a,y,.025)
                variance=.07*math.sin(i*4.7+band)
                corners=[nose(a+b+variance,y+d,.028) for b,d in
                         ((-.208,-.125),(-.26,.015),(-.124,.13),(.19,.112),(.246,-.06),(.16,-.118))]
                coords=[tuple(v[k]-center[k] for k in range(3)) for v in corners]
                coords += [(x-.005,y0,z+.016) for x,y0,z in coords]
                faces=[tuple(range(6)),tuple(reversed(range(6,12)))]
                faces.extend((j,j+6,(j+1)%6+6,(j+1)%6) for j in range(6))
                chip=surface('Fracturable ice plate',coords,faces,m['ice'],self.plane)
                self.ice.append((a,y,i,chip))
        self.air=[]
        for i in range(9):
            streak=tube('Airflow witness',[(0,0,0),(.26,0,0)],.008,m['air'],self.plane)
            self.air.append(streak)

    def apply(self,frame):
        shot,u=self.shot(frame)
        self.window.hide_render=shot!=0
        self.cut.hide_render=shot!=1
        self.boot.hide_render=shot==1
        key=(.07,.19,.53,.87) if shot==0 else (.09,.49,.78,.98) if shot==1 else (
             (.14,.43,.70,.95) if shot==2 else (.08,.37,.66,.90))
        on,swell,clear,flat=key
        rise=phase(u,on,swell)
        amount=rise*(1.-phase(u,clear,flat))
        release=phase(u,swell*.72+clear*.28,clear+.065)
        if shot==0:
            self.view((-1.02,-1.55,.93),(.72,1.9,-.04),46)
        elif shot==1:
            step=phase(u,0,.55)
            self.view(mix((-1.46,-1.65,1.07),(-1.41,-2.48,1.07),step),(.13,.32,-.017),54,mix(2.19,1.51,step))
        elif shot==2:
            self.view((-1.95,-.72,1.40),(.54,1.56,.03),49,2.97)
        else:
            self.view((-.64,-3.65,.84),(.60,.63,.01),50,2.37)
        if shot!=0:
            self.blades.hide_render=True
        else:
            self.blades.hide_render=False
        for obj in self.blades.children:
            obj.hide_render=shot!=0
        self.blades.rotation_euler.x=frame*.11
        self.clouds.location.x=(frame/30.)*.14
        boot,rows=(self.cut_boot,self.cut_rows) if shot==1 else (self.boot,self.rows)
        values=[]
        for y in rows:
            for a in self.angles:
                lobe=max(0.,math.cos(a/.69*math.tau))**1.55
                end=phase(abs(a),LIMIT,.98)
                values.extend(nose(a,y,.090*amount*lobe*end))
        boot.data.vertices.foreach_set('co',values)
        boot.data.update()
        for a,contour,walls,markers in self.channels:
            x,_,z=nose(a,.106,.010+.043*amount)
            rx,rz=.050+.011*amount,.043+.014*amount
            points=contour.data.splines[0].points
            for j,p in enumerate(points):
                h=j*math.tau/(len(points)-1)
                p.co=(x+rx*math.cos(h),.106,z+rz*math.sin(h),1)
            wall_coords=[v for y in (.110,.25,.443) for j in range(33)
                         for h in (mix(-1.46,1.55,j/32),)
                         for v in (x+(y-.106)*.10+rx*math.cos(h),y,z+rz*math.sin(h))]
            walls.data.vertices.foreach_set('co',wall_coords)
            walls.data.update()
            for i,obj in enumerate(markers):
                s=(frame*.034+i*.25)%1
                obj.location=(x-.008+.011*s,.115+.29*s,z+.010*math.sin(s*math.tau))
                obj.scale=(.44+.50*math.sin(s*math.pi),)*3
        for a,y,i,chip in self.ice:
            launch=phase(u,swell*.73+clear*.27+.003*(i%5),clear+.070+.004*(i%5))
            remain=i in (2,13) and a>.4
            dx=(.85+.19*(i%5))*launch*(not remain)
            dz=(.14+.10*(i%4))*launch*(not remain)
            p=nose(a,y,.025+.07*amount*(1.-launch))
            chip.location=(p[0]+dx,p[1]+.064*launch*(not remain),p[2]+dz)
            chip.rotation_euler=(.20*launch*(not remain),.47*launch*(not remain),-.32*launch*(not remain))
            shrink=(1-phase(launch,.78,1.)) if not remain else 1.
            chip.hide_render=shot==1 or shrink<.015
            chip.scale=(max(shrink,.005),)*3
        for i,obj in enumerate(self.air):
            f=(frame*.019+.117*i)%1.
            obj.location=(-.75+3.15*f,.20+.48*(i%4),.35+.044*(i//4))
            emphasis=min(1.,phase(u,swell*.84,clear)*1.4)
            obj.hide_render=shot<2 or emphasis<.04
            obj.scale=(max(.06,math.sin(f*math.pi)*emphasis),)*3
        bpy.context.view_layer.update()
        return {'boot':round(amount,4),'release':round(release,4),'active':shot,'points':{
            'boot':self.project(nose(.52,.58,.036+.04*amount)),
            'air':self.project(nose(0.,.21,.011+.047*amount)),
            'ice':self.project((.66,.67,.39)),
        }}
