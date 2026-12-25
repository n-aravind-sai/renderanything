"""V100 bench vise. All solid geometry authored with Sand3D 1.8 (millimetres).
Run through run.py in a fresh background Blender session. Resets the scene.
"""
from pathlib import Path
from math import sin, cos, radians, pi
import bpy
import sand3d as s

OUT = Path(__file__).resolve().parent
OPEN = 52.0
LIMIT = 82.0
PITCH = 4.0
AXIS = 57.0
FACE = -86.0
BLUE = ('painted_metal','#0b586f',.375,0)
IRON = ('painted_metal','#143744',.37,0)
STEEL = ('brushed_steel','#bfcbd2',.31,1)
BRIGHT = ('chrome','#e2e6e9',.205,1)
BLACK = ('steel','#425161',.30,.89)
BRASS = ('brass','#e8ab51',.275,.94)
INK = ('painted_metal','#111f25',.44,0)
IVORY = ('painted_metal','#ffefcc',.4,0)

def finish(obj,m,pos=(0,0,0),rot=(0,0,0),radius=0):
    if radius:
        s.fillet(obj,radius,edges=['top','bottom'])
    s.material(obj,*m)
    return s.at(obj,*pos,*rot)

def block(name,size,p,m,r=1,b=.55):
    w,d,h=size
    return finish(s.extrude(name,s.rect(w,d,r=r),h),m,p,radius=b)

def shaft(name,x,d,L,m,b=.45,bore=0):
    obj=s.tube(name,d,bore,L) if bore else s.cylinder(name,d,L)
    return finish(obj,m,(x,0,AXIS),(0,90,0),b)

def side(name,outline,width,m,r=2,b=1.3):
    return finish(s.extrude(name,s.poly(outline,fillet=r),width),m,(0,width/2,0),(90,0,0),b)

def bolt(name,p,rot=(0,0,0),d=8):
    outer=s.circle(d)-s.polygon(6,d*.52)
    head=s.extrude(name+' socket',outer,d*.36)
    finish(head,BLACK,radius=.22)
    floor=finish(s.cylinder(name+' key recess',d*.68,.24),INK)
    return s.at(s.group(name,head,floor),*p,*rot)

def text(name,label,size,pos,m):
    return finish(s.extrude(name,s.text(label,size),.12),m,pos,(90,0,0))

def bed():
    # Through slots in the two mounting flanges. Raised central bed and ground ways.
    base=s.rect(260,151,r=13)
    for x in (-92,92):
        for y in (-62,62):
            base=base-s.at(s.slot(46,13),x,y)
    parts=[finish(s.extrude('Slotted sole plate',base,11),BLUE,radius=1.5),
           block('Cast bed',(258,101,17),(0,0,11),BLUE,8,2.5),
           block('Chip trough',(198,42,2),(-1,0,28),IRON,2,.7)]
    for y in (-36,36):
        parts.append(block('Ground way',(247,23,6),(-1,y,28),STEEL,2,.72))
    # A metric scale reads jaw clearance at the gold index on the moving shoe.
    parts.append(block('Satin rule',(103,1.5,12),(-37,-50.9,14),STEEL, .35,.18))
    ticks=[]
    for i in range(0,81,2):
        h=4.6 if i%10==0 else 2.25
        ticks.append(block('Graduation',(.30,.15,h),(FACE+9+i,-51.72,25.8-h),INK,.02,0))
        if i%10==0:
            ticks.append(text('Millimetres',str(i),4.5,(FACE+9+i,-51.72,18.2),INK))
    parts.append(s.group('Scale marks',*ticks))
    for x in (-85,11):
        parts.append(finish(s.cylinder('Rule rivet',2.6,.42),BRASS,(x,-51.65,20),(90,0,0),.13))
    parts.append(block('Maker plate',(71,1.7,12),(70,-50.8,14),IRON,.55,.28))
    parts.append(text('Series mark','S A N D    /    V 1 0 0',6.2,(70,-51.7,20),IVORY))
    for x in (39,101):
        parts.append(finish(s.cylinder('Brass pin',2.5,.5),BRASS,(x,-51.65,20),(90,0,0),.15))
    return s.group('Bed and guideways',*parts)

def jaws(fixed):
    # Cross section is local to the contact plane. Local +X points into the gap.
    name='Fixed' if fixed else 'Sliding'
    x=FACE if fixed else FACE+OPEN
    parts=[]
    casting=side(name+' casting',[(-41,34),(-1,34),(-1,61),(-8,66),(-8,94),
                                (-30,94),(-30,83),(-41,72)],99,BLUE,2.4,2)
    if not fixed:
        s.cut(casting,s.at(s.cylinder('Spigot seat',16,22),-46,0,AXIS,ry=90))
    parts.append(casting)
    # Grip teeth are an extruded serrated outline. Recess both cap screws below the tips.
    pts=[(-8,-49),(-7,-50),(-1,-50)]
    for i in range(50):
        y=-50+2*i
        pts.extend([(0,y+.72),(0,y+1.28),(-1,y+2)])
    pts.extend([(-7,50),(-8,49)])
    plate=s.extrude(name+' hardened insert',s.poly(pts),29)
    for y in (-30,30):
        s.cut(plate,s.at(s.cylinder('Counterbore',11,7),-5,y,14.5,ry=90))
        parts.append(bolt('Jaw screw',(-5,y,83.5),(0,90,0),9.5))
    parts.append(finish(plate,STEEL,(0,0,69)))
    parts.append(block('Ground top land',(21,98,2),(-19.5,0,94),STEEL,1.4,.48))
    for y in (-33,33):
        parts.append(bolt('Cap screw',(-19.5,y,96),d=8))
    if fixed:
        parts.append(block('Rear abutment',(15,39,4),(-31,0,30),BLUE,1,.6))
    else:
        # Shallow keeper aprons straddle the outside edges of the ways.
        for y in (-49,49):
            parts.append(block('Carriage keeper',(37,3,6),(-21,y,28.3),BLACK,.6,.32))
        for y in (-31,31):
            parts.append(finish(s.cylinder('Keeper washer',12,1.25),STEEL,(-41,y,52),(0,-90,0),.23))
            parts.append(bolt('Keeper bolt',(-42.25,y,52),(0,-90,0),9))
        parts.append(finish(s.extrude('Index',s.poly([(-4,-4),(0,1),(4,-4)]),1.6),
                            BRASS,(-9,50.35,27),(-90,0,0)))
    return s.at(s.group(name+' jaw',*parts),x,rz=0 if fixed else 180)

def end_support():
    # The casting straddles both ways. A bronze flanged nut fits the through bore.
    obj=s.extrude('Tail casting',s.poly([(-47,34),(47,34),(47,52),(27,52),(20,76),
                                       (-20,76),(-27,52),(-47,52)],fillet=3)-s.at(s.circle(32),0,AXIS),31)
    finish(obj,BLUE,(93,0,0),(90,0,90),1.6)
    parts=[obj,shaft('Nut sleeve',93,32,31,BRASS,.35,24.3),
           shaft('Inboard nut lip',89,37,4,BRASS,.56,24.3),
           shaft('Bronze flange',124,37,5,BRASS,.65,24.3)]
    for y in (-36,36):
        parts.append(finish(s.cylinder('Clamp washer',13,1.5),STEEL,(108,y,52),radius=.23))
        parts.append(bolt('Hold down',(108,y,53.5),d=10))
    return s.group('Stationary screw support',*parts)

def spindle():
    # Right hand screw and captive thrust collar. The screw advances one pitch per revolution.
    a=FACE+OPEN+41
    parts=[shaft('Trunnion',a-13,15.8,16,BRIGHT),
           shaft('Thrust washer',a,29,3,BRASS,.38,16),
           shaft('Collar',a+3,30,7,BLACK,.68),
           shaft('Thrust shoulder',a+10,26,4,BRIGHT,.46),
           finish(s.thread('Lead screw',24,160,PITCH),('steel','#99a6b4',.265,1),(a+14,0,AXIS),(0,90,0)),
           shaft('Neck',a+174,21,6,BRIGHT),shaft('Hub ring',a+180,31,2.5,BRASS,.35)]
    # A cross-drilled sliding T handle, tilted so it clears the bench at every angle.
    tilt=-42
    hub=s.cylinder('Cross head',34,30)
    s.cut(hub,s.at(s.cylinder('Bar bore',9.4,44),22*cos(radians(tilt)),22*sin(radians(tilt)),15,ry=-90,rz=tilt))
    parts.append(finish(hub,BLACK,(a+182.5,0,AXIS),(0,90,0),1.6))
    h=a+197.5
    bar=[finish(s.cylinder('Tommy bar',9,88),BRIGHT,(0,0,-44),radius=.42)]
    for sign in (-1,1):
        stop=s.revolve('Turned end stop',s.poly([(0,42),(5.4,42),(6.6,43.2),(6.6,45),
              (7.8,47),(7.8,51),(6.2,53),(0,53)],fillet=.55))
        bar.append(finish(stop,BLACK,rot=(0,0 if sign==1 else 180,0)))
        bar.append(finish(s.tube('End band',15.8,15.2,1.7),BRASS,(0,0,sign*49-.85),radius=.12))
    parts.append(s.at(s.group('Handle',*bar),h,0,AXIS,rx=tilt))
    parts.extend([shaft('Boss',a+212.5,24,1.8,BRIGHT,.4),bolt('Retainer',(a+214.3,0,AXIS),(0,90,0),12)])
    return s.group('Screw and handle',*parts)

def build():
    assert bpy.app.background and not bpy.data.filepath
    assert set(bpy.data.objects.keys()) <= {'Cube','Camera','Light'}
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    s.units('mm')
    s.facets(48,smooth=True)
    frame=s.assembly('V100',bed(),jaws(True),end_support(),guide=s.Frame((0,0,AXIS)))
    slide=s.assembly('Carriage',jaws(False),axis=s.Frame((0,0,AXIS)))
    drive=spindle()
    s.attach(frame,'Moving parts',slide,drive)
    s.joint('Travel',slide,frame.guide,kind='prismatic',axis='+X',range=(-OPEN,LIMIT-OPEN))
    s.joint('Turn',drive,slide.axis,kind='continuous',axis='+X',follows=slide,ratio=360/PITCH)
    s.smooth(frame,34)
    return frame,slide,drive

def main(mode):
    model,slide,drive=build()
    bpy.context.view_layer.update()
    p=drive.matrix_world.translation.copy()
    for gap in (0,LIMIT,OPEN):
        s.pose(slide,gap-OPEN)
        bpy.context.view_layer.update()
        assert abs(drive.matrix_world.translation.x-p.x-gap+OPEN)<.001
    s.export(model,OUT/'V100.glb')
    import studio
    studio.capture(mode,OUT)
    return dict(objects=len(model.root.children_recursive), opening=OPEN)
