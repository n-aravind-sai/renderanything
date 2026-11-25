"""Top-loader, liquid balancer, and the matched high-speed comparison."""
import math
import bpy
from mathutils import Vector

from world import Mesh, Stage, area, box, clamp, cylinder, ease, empty, fade, group, material, mix, ring, surface, tube


def palette():
    return {
        'enamel': material('Ivory powder-coated cabinet', 'e7dfcb', .2, .32),
        'edge': material('Warm silver trim', 'abafb0', .6, .29),
        'plastic': material('Warm charcoal plastic', '353c3a', .04, .48),
        'steel': material('Satin perforated stainless', 'a8bdc3', .78, .27),
        'dark_steel': material('Bead-blasted silver', '627d84', .59, .43),
        'shadow': material('Deep recess', '152527', .16, .52),
        'outer': material('Dark molded tub', '41615b', .06, .53),
        'lip': material('Balance ring end caps', 'c5d0bb', .18, .27),
        'acrylic': material('Transparent ring illustration', 'aac3d4', .04, .26),
        'water': material('Blue tracer in the salt solution', '0654e6', .04, .24, emission=.35),
        'ring_floor': material('Inner molded balance-ring floor', '3d5956', .08, .51),
        'towel': material('Rust terry cloth', 'ba4e33', 0, .89, ('973124','dc704a',115,.23)),
        'stripe': material('Woven peach hem', 'e9a079', 0, .8),
        'led': material('Spin indicator', '8fdfca', .15, .32, emission=1.25),
        'tile': material('Sage ceramic', '718779', .08, .35, ('687e71','899788',7,.06)),
        'grout': material('Tile grout', 'a8ada2', 0, .89),
        'plaster': material('Warm gray limewash', 'b4a892', 0, .78, ('ac9b81','bfb49d',8,.21)),
        'tilefloor': material('Terrazzo floor', 'a1a198', .05, .52, ('6b7774','b4b0a0',93,.12)),
        'oak': material('Oiled oak', '9c714d', .01, .52, ('896144','ae7c4b',8,.21)),
        'denim': material('Folded indigo linen', '355467', 0, .82),
        'cream': material('Folded linen', 'd0b884', 0, .85),
    }


def basket_surface(owner, parent, m):
    vertices, faces = [], []
    r, columns, rows = .244, 60, 13
    def point(angle, z):
        return (r*math.cos(angle), r*math.sin(angle), z)
    for j in range(rows):
        z0, z1 = .34+j*.035, .375+j*.035
        for i in range(columns):
            a0 = (i+.45*(j%2))*math.tau/columns
            a1 = a0+math.tau/columns
            a, z = (a0+a1)/2, (z0+z1)/2
            first = len(vertices)
            vertices.extend(point(angle,h) for angle,h in (
                (a0,z0),(a1,z0),(a1,z1),(a0,z1),
                (a-.025,z-.005),(a+.025,z-.005),(a+.025,z+.005),(a-.025,z+.005)))
            faces.extend(tuple(first+k for k in quad) for quad in
                         ((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)))
    return surface('Perforated stainless basket', vertices, faces, m['steel'], owner, parent)


def cloth(owner, parent, m):
    vertices, faces = [], []
    width, height = 36, 32
    for j in range(height+1):
        v = j/height
        for i in range(width+1):
            u = i/width
            edge = math.sin(u*math.pi)**.65
            a = (u-.5)*1.45 + .10*math.sin(5*v) + .025*math.sin(31*u+5*v)
            z = .37 + .39*v + (.024*math.sin(u*17)-.04*(1-edge))*v
            r = .227 - edge*(.020+.026*math.sin(u*24+v*13)**2) - .038*(1-v)**3
            vertices.append((r*math.cos(a),r*math.sin(a),z))
    for j in range(height):
        for i in range(width):
            at = j*(width+1)+i
            faces.append((at,at+1,at+width+2,at+width+1))
    obj = surface('Folded wet towel', vertices, faces, m['towel'], owner, parent)
    obj.data.materials.append(m['stripe'])
    for p in obj.data.polygons:
        p.use_smooth = True
        p.material_index = int(p.index//width in (2,3,5,29))
    solid = obj.modifiers.new('Cloth thickness', 'SOLIDIFY')
    solid.thickness = .008


class Washer:
    def __init__(self, owner, m, location=(0,0,0), internals=True):
        self.root = empty('Washer base', owner)
        self.root.location = location
        self.shell = empty('Enamel cabinet', owner, self.root)
        self.tub = empty('Suspended tub', owner, self.root)
        self.drum = empty('Rotating basket', owner, self.tub)
        self.parts = []
        self.cab_mat, self.edge_mat, self.dark = [m[name].copy() for name in ('enamel','edge','plastic')]
        self.materials = [self.cab_mat,self.edge_mat,self.dark]
        self.internals = internals
        c = self.cab_mat
        self.parts.append(box('Front enamel panel',(0,-.33,.465),(.686,.036,.81),c,owner,self.shell,.022))
        self.parts.append(box('Rear enamel panel',(0,.33,.465),(.686,.035,.81),c,owner,self.shell,.018))
        for x in (-.334,.334):
            self.parts.append(box('Side enamel panel',(x,0,.465),(.034,.671,.81),c,owner,self.shell,.018))
            self.parts.append(box('Side molded inset',(x*1.052,.02,.453),(.014,.50,.59),self.edge_mat,owner,self.shell,.007))
        self.parts.append(box('Lid rim',(0,-.006,.874),(.696,.695,.067),c,owner,self.shell,.025))
        self.parts.append(box('Closed inset lid',(0,-.046,.911),(.572,.438,.027),self.edge_mat,owner,self.shell,.025))
        self.parts.append(box('Ivory lid',(0,-.049,.928),(.548,.419,.028),c,owner,self.shell,.024))
        self.parts.append(box('Recessed hand slot',(0,-.262,.922),(.19,.037,.013),self.dark,owner,self.shell,.008))
        self.parts.append(box('Rear console',(0,.262,.965),(.666,.166,.132),c,owner,self.shell,.024))
        self.parts.append(box('Control fascia',(0,.176,.963),(.576,.012,.076),self.dark,owner,self.shell,.008))
        self.parts.append(cylinder('Program knob',(-.13,.169,.964),(-.13,.143,.971),.043,self.edge_mat,owner,self.shell,32,.005))
        self.parts.append(box('Dial notch',(-.129,.141,.996),(.009,.009,.015),self.dark,owner,self.shell,.003))
        for i in range(5):
            self.parts.append(box('Setting button',(.002+i*.043,.165,.951),(.024,.011,.013),self.edge_mat,owner,self.shell,.004))
        self.parts.append(box('Spin indicator',(.17,.162,.978),(.055,.007,.015),m['led'],owner,self.shell,.003))
        box('Lower kickplate',(0,-.311,.069),(.643,.066,.052),m['plastic'],owner,self.root,.013)
        for x in (-.28,.28):
            for y in (-.27,.27):
                cylinder('Rubber foot',(x,y,.000),(x,y,.055),.033,m['plastic'],owner,self.root,24,.005)
        if not internals:
            return
        self.parts_inside = []
        ring('Low outer tub sleeve',.264,.276,.307,.468,m['outer'],owner,self.tub)
        ring('Outer tub shoulder',.260,.282,.456,.49,m['dark_steel'],owner,self.tub)
        ring('Weather gasket',.250,.268,.316,.343,m['plastic'],owner,self.tub)
        cylinder('Spin motor',(0,0,.149),(0,0,.298),.133,m['outer'],owner,self.root,48,.011)
        cylinder('Motor shaft',(0,0,.284),(0,0,.346),.033,m['steel'],owner,self.tub)
        for i in range(12):
            a=i*math.tau/12
            box('Motor cooling fin',(.138*math.cos(a),.138*math.sin(a),.224),
                (.029,.036,.102),m['dark_steel'],owner,self.root,.004).rotation_euler.z=a
        cylinder('Basket floor',(0,0,.319),(0,0,.343),.245,m['steel'],owner,self.drum,72,.007)
        cylinder('Impeller',(0,0,.342),(0,0,.387),.096,m['dark_steel'],owner,self.drum,48,.008)
        cylinder('Axis witness mark',(0,0,.386),(0,0,.399),.017,m['led'],owner,self.drum)
        for i in range(6):
            a=i*math.tau/6
            box('Impeller vane',(.061*math.cos(a),.061*math.sin(a),.38),
                (.091,.018,.025),m['steel'],owner,self.drum,.006).rotation_euler.z=a
        basket_surface(owner,self.drum,m)
        cloth(owner,self.drum,m)
        ring('Basket top flange',.231,.288,.796,.815,m['steel'],owner,self.drum)
        ring('Ring floor',.244,.293,.814,.827,m['ring_floor'],owner,self.drum)
        ring('Ring outer shell',.290,.299,.824,.880,m['acrylic'],owner,self.drum)
        ring('Ring inner shell',.235,.244,.824,.880,m['acrylic'],owner,self.drum)
        ring('Inner edge of sealed lid',.235,.248,.880,.893,m['lip'],owner,self.drum)
        ring('Outer edge of sealed lid',.286,.299,.880,.893,m['lip'],owner,self.drum)
        ring('Transparent lid section',.248,.286,.881,.888,m['acrylic'],owner,self.drum)
        fade(m['acrylic'],.065)
        self.fluid = ring('Moving liquid mass',.265,.289,.829,.857,m['water'],owner,self.drum,96)
        for x in (-.294,.294):
            for y in (-.246,.246):
                cylinder('Suspension rod',(x,y,.778),(x*.83,y*.77,.315),.007,m['steel'],owner,self.root,12)
                spring = [(x*.87+.023*math.cos(i*.34),y*.82+.023*math.sin(i*.34),.31+i*.00151) for i in range(82)]
                tube('Suspension coil',spring,.005,m['edge'],owner,self.root)

    def animate(self, angle, wobble, balance, opacity):
        self.shell.location = (wobble*.19*math.cos(angle),wobble*.19*math.sin(angle),.002*math.cos(angle*2))
        self.shell.rotation_euler = (.014*wobble*18*math.sin(angle),.011*wobble*18*math.cos(angle),0)
        self.tub.location = (wobble*math.cos(angle),wobble*math.sin(angle),0)
        self.tub.rotation_euler = (.075*wobble*20*math.sin(angle),-.065*wobble*20*math.cos(angle),0)
        self.drum.rotation_euler.z = angle
        if not self.internals:
            return
        for mat in self.materials:
            fade(mat,opacity)
        for obj in self.parts:
            obj.hide_render = opacity < .012
        for i in range(96):
            a = i*math.tau/96
            area = (.289**2-.266**2)*(1-.73*balance*math.cos(a))
            inner = math.sqrt(.289**2-area)
            top = .857
            for j,(r,z) in enumerate(((inner,.829),(.289,.829),(.289,top),(inner,top))):
                self.fluid.data.vertices[i*4+j].co = (r*math.cos(a),r*math.sin(a),z)
        self.fluid.data.update()


class WasherStage(Stage):
    def __init__(self, plan):
        super().__init__(plan, (.41,.48,.49))
        self.room = group('Laundry room and washer')
        self.comparison = group('Matched simulation pair')
        m = self.m = palette()
        self.washer = Washer(self.room,m)
        box('Laundry floor',(0,0,-.036),(5,5,.071),m['tilefloor'],self.room,bevel=0)
        box('Back plaster wall',(0,.695,1.17),(5,.08,2.5),m['plaster'],self.room,bevel=0)
        box('Tile grout backing',(0,.646,.55),(5,.02,1.08),m['grout'],self.room,bevel=0)
        tile = Mesh()
        for row in range(8):
            for col in range(22):
                tile.box(((col-10)*.225+(row%2)*.1125,.631,.071+row*.132),(.109,.012,.063),m['tile'])
        tile.object('Glazed staggered wall tiles',self.room)
        box('Tile cap',(0,.625,1.122),(5,.037,.032),m['tile'],self.room,bevel=.006)
        box('Continuous skirting',(0,.608,.041),(5,.046,.082),m['cream'],self.room,bevel=.006)
        for x in (-1.08,1.09):
            box('Shelf wall bracket',(x,.48,1.34),(.066,.32,.078),m['plastic'],self.room)
        box('Oak laundry shelf',(.0,.466,1.43),(2.52,.39,.049),m['oak'],self.room)
        for y in (.44,.50,.56):
            box('Shelf edge grain',(0,y,1.456),(2.47,.011,.001),m['cream'],self.room,bevel=0)
        for i,mat in enumerate((m['denim'],m['cream'],m['towel'])):
            box('Folded linen',(-.47+i*.017,.464,1.48+i*.047),(.35,.28,.055),mat,self.room,bevel=.022)
        for x, h, r, mat in ((.54,.23,.062,m['outer']),(.71,.29,.05,m['cream']),(.86,.18,.055,m['denim'])):
            cylinder('Laundry bottle',(x,.43,1.45),(x,.43,1.45+h),r,mat,self.room,sides=32,bevel=.012)
            cylinder('Bottle cap',(x,.43,1.45+h),(x,.43,1.48+h),r*.45,m['plastic'],self.room,sides=24,bevel=.004)
        box('Laundry hamper',(-.88,.143,.29),(.493,.433,.58),m['oak'],self.room,bevel=.044)
        for i in range(14):
            box('Hamper slat',(-1.092+i*.034,-.078,.292),(.013,.014,.50),m['cream'],self.room,bevel=.006)
        box('Hamper lid',(-.88,.143,.594),(.533,.47,.055),m['oak'],self.room,bevel=.028)

        self.pairs = []
        self.comparison_lights=[]
        for i,z in enumerate((.668,-.666)):
            self.pairs.append(Washer(self.comparison,m,(0,0,z),internals=False))
            box('Matched view fixed backdrop',(0,.58,z+.53),(2.36,.055,1.21),m['tile'],self.comparison,bevel=0)
            box('Matched view floor',(0,.02,z-.041),(2.36,1.45,.079),m['tilefloor'],self.comparison,bevel=0)
            box('Stationary alignment stripe',(.368,.532,z+.53),(.009,.01,1.13),m['cream'],self.comparison,bevel=0)
            self.comparison_lights.append(area('Matched illumination',(-.54,-1.04,z+.98),
                (0,0,z+.55),79,1.12,(.95,.98,1.),self.lighting))
        self.room_lights=[
            area('Soft daylight',(-1.68,-1.38,2.65),(0,0,.55),150,2.05,(1.,.86,.71),self.lighting),
            area('Cool reflected fill',(1.5,-1.23,1.62),(0,0,.57),80,1.5,(.64,.83,1.),self.lighting),
            area('Silver top reflection',(0,.15,2.30),(0,0,.55),69,1.4,(.86,1.,.94),self.lighting)]

        self.phase = [0.]
        for i in range(plan['count']):
            b,u = self.shot(i)
            speed = (3.25,3.8,2.40,.58,.76,3.25)[b]
            self.phase.append(self.phase[-1] + math.tau * speed / 30)

    def apply(self, frame):
        b,u = self.shot(frame)
        a = self.phase[frame]
        compare = b == 5
        self.room.hide_render = compare
        self.comparison.hide_render = not compare
        for light in self.room_lights:
            light.hide_render=compare
        for light in self.comparison_lights:
            light.hide_render=not compare
        eye0, target0, lens0 = (1.48,-2.33,1.50),(.016,-.021,.54),47.
        close_eye,close_at,close_lens = (.75,-1.21,1.35),(0,0,.62),44.
        high_eye,high_at,high_lens = (.10,-.24,2.16),(0,0,.779),35.
        if b == 0:
            self.view(mix(eye0,(1.39,-2.20,1.46),u),target0,lens0)
        elif b == 1:
            x = ease(u)
            self.view(mix((1.39,-2.20,1.46),close_eye,x),mix(target0,close_at,x),mix(lens0,close_lens,x))
        elif b == 2:
            x = ease(u)
            self.view(mix(close_eye,high_eye,x),mix(close_at,high_at,x),mix(close_lens,high_lens,x))
        elif not compare:
            progress = (b-3+u)/2
            self.view(mix(high_eye,(.025,-.17,2.03),ease(progress)),high_at,high_lens)
        else:
            self.view((.18,-5,.74),(0,0,.53),50,2.80)
        balance = ease((u-.30)/.59) if b == 3 else float(b >= 4)
        visible = 1. if b == 0 else 1-ease((u-.04)/.46) if b == 1 else 0.
        self.washer.animate(a,.058*(1-.80*balance),balance,visible)
        if compare:
            self.pairs[0].animate(a,.075,0,1)
            self.pairs[1].animate(a,.010,1,1)
        bpy.context.view_layer.update()
        info = {}
        if b in (2,3,4):
            info['towel'] = self.project(self.washer.drum.matrix_world @ Vector((.215,0,.65)))
            info['ring'] = self.project(self.washer.drum.matrix_world @ Vector((-.286,0,.87)))
        return info
