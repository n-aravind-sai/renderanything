"""Induction cooktop set, pan comparison, and cutaway."""

import math

import bpy

from mechanism_batch import phase
from world import Stage, area, box, cylinder, empty, group, material, mix, ring, surface, tube


def arc_wall(name, parent, owner, mat, start, stop):
    vertices = []
    for i in range(65):
        a = mix(start, stop, i/64)
        for r,z in ((.615,.064),(.645,.089),(.707,.285),(.681,.300)):
            vertices.append((r*math.cos(a),r*math.sin(a),z))
    faces = [(4*i+j,4*(i+1)+j,4*(i+1)+(j+1)%4,4*i+(j+1)%4)
             for i in range(64) for j in range(4)]
    obj = surface(name,vertices,faces,mat,owner,parent)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def pan(owner, name, metal, grip, water, sliced=False):
    root = empty(name,owner)
    cylinder('Flat cookware base',(0,0,.013),(0,0,.073),.627,metal,owner,root,64,.012)
    arc_wall('Formed cookware bowl',root,owner,metal,0,math.pi if sliced else math.tau)
    box('Handle stem',(.757,.0,.236),(.245,.086,.056),metal,owner,root,.020)
    box('Insulated handle',(.985,0,.251),(.398,.118,.071),grip,owner,root,.026)
    if water and sliced:
        points=[(.638*math.cos(math.pi*i/64),.638*math.sin(math.pi*i/64)) for i in range(65)]
        vertices=[(x,y,z) for z in (.075,.157) for x,y in points]
        faces=[tuple(reversed(range(65))),tuple(range(65,130))]
        faces.extend((i,(i+1)%65,(i+1)%65+65,i+65) for i in range(65))
        surface('Sectioned water surface',vertices,faces,water,owner,root)
    elif water:
        cylinder('Water in the pan',(0,0,.075),(0,0,.157),.640,water,owner,root,64,.007)
    return root


class InductionStage(Stage):
    def __init__(self, plan):
        super().__init__(plan,(.39,.49,.53))
        self.room,self.normal,self.cut,self.test = [group(n) for n in
            ('Kitchen', 'Complete cooktop and pans', 'Aligned induction cutaway', 'Cold cookware magnet test')]
        m={
            'wall':material('Dark eucalyptus tile','416368',0,.72),
            'grout':material('Tile grout','253e42',0,.84),
            'counter':material('Warm maple counter','ad8056',0,.43),
            'edge':material('Cabinet enamel','203c40',.2,.51),
            'glass':material('Blue-black ceramic glass','182532',.33,.26),
            'cut':material('Ceramic section','536e82',.2,.31),
            'steel':material('Brushed steel','9aa9b5',.65,.31),
            'al':material('Matte aluminum','c3bdaf',.54,.38),
            'copper':material('Enameled copper winding','d78d57',.48,.27),
            'amber':material('Induced current traces','ffd38a',.03,.34,emission=.55),
            'field':material('Field line cyan','57cdda',.17,.36,emission=.24),
            'pulse':material('Bright field marker','c9fcff',0,.39,emission=.72),
            'water':material('Water surface blue','3b93aa',.26,.22),
            'foam':material('Highlight on boiling bubbles','d9fbfe',.03,.24,emission=.09),
            'hot':material('Heat in steel base','e4743f',.13,.41,emission=.36),
            'red':material('Magnet enamel','ee704e',.31,.36),
            'rubber':material('Insulated cookware handle','26313c',.02,.46),
        }
        self.m = m
        area('Daylight through window',(-3.3,-3,5.3),(0,0,.1),480,4.0,(1.,.84,.70),self.lighting)
        area('Blue edge light',(2.8,.8,3.4),(0,0,.0),310,3.4,(.59,.83,1.),self.lighting)
        area('Soft porcelain reflection',(0,-4.3,2.9),(0,0,0),130,2.8,(.88,.98,1.),self.lighting)
        self.counter=box('Kitchen counter',(0,.40,-.205),(9,4,.18),m['counter'],self.room,bevel=.044)
        self.cabinet=box('Painted cabinet front',(0,-1.57,-.72),(9,.09,.91),m['edge'],self.room,bevel=.018)
        box('Tile wall backing',(0,1.75,1.6),(10,.12,4),m['grout'],self.room,bevel=0)
        for i in range(7):
            for j in range(7):
                box('Matte backsplash tile',((j-3)*.82+(i%2)*.40,1.673,.17+i*.38),
                    (.801,.04,.361),m['wall'],self.room,bevel=.009)
        box('Back counter ledge',(0,1.52,.085),(8,.26,.045),m['counter'],self.room)
        for x,h,r in ((-1.18,.55,.22),(-1.62,.31,.14),(1.36,.48,.17)):
            cylinder('Stoneware canister',(x,1.15,-.11),(x,1.15,h-.12),r,m['cut'],self.room,sides=36,bevel=.018)
            cylinder('Oak canister lid',(x,1.15,h-.12),(x,1.15,h-.085),r*1.02,m['counter'],self.room,sides=32,bevel=.008)
        box('One induction zone',(0,0,-.063),(2.52,2.12,.155),m['glass'],self.normal,bevel=.043)
        ring('Single hob zone marking',.730,.737,.015,.017,m['cut'],self.normal,None,80)
        self.al = pan(self.normal,'Aluminum pan',m['al'],m['rubber'],m['water'])
        self.steel = pan(self.normal,'Compatible pan',m['steel'],m['rubber'],m['water'])
        self.bubbles = []
        for collection in (self.normal,self.cut):
            bubbles = []
            for i in range(18):
                r=.028+.011*(i%3)
                obj=ring('Boiling bubble rim',r*.72,r,0,.009,m['foam'],collection,None,18)
                bubbles.append(obj)
            self.bubbles.append(bubbles)
        box('Rear half of glass',(0,.535,-.016),(2.52,1.055,.062),m['glass'],self.cut,bevel=.018)
        box('Visible glass section',(0,-.013,-.014),(2.51,.032,.066),m['cut'],self.cut,bevel=.008)
        box('Cooktop internal support',(0,.10,-.44),(2.48,1.68,.080),m['edge'],self.cut,bevel=.025)
        self.coil = tube('Flat copper induction winding',[
            ((.067+.522*i/430)*math.cos(6.08*math.tau*i/430),
             (.067+.522*i/430)*math.sin(6.08*math.tau*i/430),-.228) for i in range(431)
        ],.023,m['copper'],self.cut)
        for i in range(7):
            piece=box('Ferrite support',(0,0,-.302),(1.27,.070,.064),m['rubber'],self.cut,bevel=.013)
            piece.rotation_euler.z=math.pi*i/7
        self.half = pan(self.cut,'Sectioned compatible steel pan',m['steel'],m['rubber'],m['water'],True)
        self.half.location.z = .026
        self.normal_base=next(o for o in self.half.children if o.name.startswith('Flat cookware base'))
        heat=m['steel'].copy()
        heat.name='Illustrated heat in the pan base'
        self.normal_base.data.materials[0]=heat
        self.heat_shader=heat.node_tree.nodes.get('Principled BSDF').inputs
        self.heat_shader['Emission Color'].default_value=m['hot'].diffuse_color
        self.loops = [ring('Induced current loop',r-.009,r+.009,.106,.109,m['amber'],self.cut,None,72)
                      for r in (.175,.308,.452,.552)]
        self.field_paths = []
        for i,(r,y) in enumerate(((.27,-.34),(.40,-.23),(.53,-.12))):
            pts=[(r*math.cos(a),y,-.159+(.248+.055*i)*math.sin(a))
                 for a in (math.tau*j/88 for j in range(89))]
            trace=tube('Alternating magnetic field path',pts,.010,m['field'],self.cut)
            marker=cylinder('Field direction marker',(0,0,0),(0,0,.032),.027,m['pulse'],self.cut,sides=15)
            self.field_paths.append((r,y,.248+.055*i,trace,marker))
        for x,metal in ((-.720,m['al']),(.720,m['steel'])):
            sample=pan(self.test,'Cold pan turned to show the base',metal,m['rubber'],None)
            sample.rotation_euler.x=-math.pi/2
            sample.rotation_euler.y=.11 if x<0 else -.11
            sample.rotation_euler.z=.11 if x<0 else -.11
            sample.scale=(.80,)*3
            sample.location=(x,.14,.82)
            box('Pan support',(x,.34,.373),(.63,.42,.50),m['edge'],self.test,bevel=.039)
        self.magnets=[cylinder('Red test magnet',(0,.04,0),(0,-.04,0),.117,m['red'],self.test,sides=32,bevel=.008)
                      for _ in range(2)]
        for x in (-.72,.72):
            box('Magnet landing pad',(x,-.42,.225),(.47,.28,.043),m['rubber'],self.test,bevel=.022)

    def apply(self, frame):
        beat,u = self.shot(frame)
        for collection,active in ((self.normal,beat==0),(self.cut,beat in (1,2)),(self.test,beat==3)):
            collection.hide_render=not active
        self.counter.hide_render=self.cabinet.hide_render=beat in (1,2)
        boiling=0.
        if beat==0:
            second=u>=.48
            travel=phase(u,.00,.20) if not second else phase(u,.48,.66)
            self.al.hide_render=second
            self.steel.hide_render=not second
            self.al.location=(mix(-.93,0,travel),0,.022)
            self.steel.location=(mix(-.93,0,travel),0,.022)
            boiling=phase(u,.66,.79)
            self.view((1.40,-3.25,2.60),(.11,0,.18),47,3.48)
        elif beat in (1,2):
            angle=phase(u,.0,.52) if beat==1 else 1.
            self.view(mix((1.42,-3.5,2.13),(.86,-3.40,1.48),angle),
                      (.035,0,-.075),47,mix(3.17,2.90,angle))
            show_field=beat==1 or u<.34
            for r,y,z,trace,marker in self.field_paths:
                trace.hide_render=not show_field
                marker.hide_render=not show_field
                a=math.pi/2+2.3*math.sin(frame/15.)
                marker.location=(r*math.cos(a),y,-.159+z*math.sin(a))
            for i,loop in enumerate(self.loops):
                loop.hide_render=beat!=2 or u<.13 or u>.70
                loop.scale=(1+.024*math.sin(.18*frame+i),)*3
            heat=phase(u,.36,.62) if beat==2 else 0.
            self.heat_shader['Base Color'].default_value=mix(self.m['steel'].diffuse_color[:],self.m['hot'].diffuse_color[:],heat*.91)
            self.heat_shader['Emission Strength'].default_value=.23*heat
            boiling=phase(u,.53,.74) if beat==2 else 0
        else:
            self.view((.13,-4.8,2.24),(0,.05,.73),48,4.58)
            for i,(magnet,x) in enumerate(zip(self.magnets,(-.72,.72))):
                arrive=phase(u,.33+i*.28,.49+i*.25)
                fall=phase(u,.50,.63) if i==0 else 0
                magnet.location=(x,-.65+.48*arrive-.20*fall,.79-.52*fall)
        for j,group_bubbles in enumerate(self.bubbles):
            for i,obj in enumerate(group_bubbles):
                progress=(frame*.035+i*.531)%1.
                a=i*2.399963
                r=.08+.44*((i*.618)%1.)
                amount=boiling if (beat==0 and j==0 or beat==2 and j==1) else 0
                obj.hide_render=amount<.015
                y=r*math.sin(a)
                obj.location=(r*math.cos(a),abs(y) if j==1 else y,.173+progress*.09)
                obj.scale=(.16+amount*math.sin(progress*math.pi)*1.32,)*3
        bpy.context.view_layer.update()
        return {'boil':round(boiling,4),'active':beat,'points':{
            'coil':self.project((-.19,-.30,-.23)), 'base':self.project((-.20,-.43,.086)),
            'al':self.project((-.72,-.3,.81)), 'steel':self.project((.72,-.3,.81)),
        }}
