"""Staging helpers for the three late-November scenes."""
import math

import bpy
from mathutils import Quaternion, Vector

from field_technician import aim, arm_pose, world_joint
from field_technician_motion import WALK
from mechanism_batch import ROOT
from world import Stage, area, material


def power(mat, value):
    mat.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=value


def orthographic(stage,eye,target,scale):
    stage.view(eye,target,48,scale)
    stage.camera.location+=(Vector(eye)-Vector(target)).normalized()*max(2,scale*.9)


def sun(stage, direction, color, energy):
    light=bpy.data.lights.new('Scene daylight','SUN')
    light.energy,light.angle,light.color=energy,.105,color
    obj=bpy.data.objects.new(light.name,light)
    stage.lighting.objects.link(obj)
    obj.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()


def colors():
    values={
        'ivory':('dfe6e8',.14,.36), 'steel':('aabcc5',.72,.27), 'chrome':('cfdee5',.81,.22),
        'dark':('273744',.36,.47), 'rubber':('1f272e',.04,.72), 'blue':('28789c',.38,.32),
        'teal':('256775',.27,.34), 'red':('be452f',.31,.38), 'amber':('e9a339',.40,.30),
        'brown':('a97345',.03,.67), 'cream':('d7bda2',.04,.58), 'green':('548651',.08,.54),
        'pale':('9baeb6',.11,.54), 'flat':('555d63',.09,.62), 'black':('141b20',.12,.57),
    }
    return {name:material(name,*props) for name,props in values.items()}


class Set(Stage):
    def __init__(self,plan,sky):
        super().__init__(plan,sky)
        from world import group
        self.set=group('Scene and mechanism')
        self.m=colors()
        self.events=plan['events']

    def light(self,name,position,target,power_,size,color):
        area(name,position,target,power_,size,color,self.lighting)


class Technician:
    def __init__(self):
        source=ROOT/'deliverables/motion-lab-field-technician/field-technician.blend'
        with bpy.data.libraries.load(str(source),link=False) as (_,target):
            target.collections=['Motion LAB | Field technician']
        self.owner,=target.collections
        bpy.context.scene.collection.children.link(self.owner)
        self.rig=next(o for o in self.owner.objects if o.type=='ARMATURE')
        walk=bpy.data.actions.get('Technician | Walk in place')
        self.walk=[]
        if walk:
            channels=walk.layers[0].strips[0].channelbag(walk.slots[0])
            for curve in channels.fcurves:
                parts=curve.data_path.split('"')
                if len(parts)>2 and (parts[1]=='Body' or parts[1].startswith(('UpperLeg','LowerLeg','Foot'))):
                    self.walk.append((parts[1],parts[-1].rsplit('.',1)[-1],curve))
        self.rig.animation_data_clear()
        self.base_rotation=self.rig.matrix_basis.to_quaternion()
        self.rig.rotation_mode='QUATERNION'
        for o in self.owner.objects:
            if o.type=='MESH' and o.data.shape_keys:
                o.data.shape_keys.animation_data_clear()
        for b in self.rig.pose.bones:
            b.rotation_mode='QUATERNION'
            b.matrix_basis.identity()
        bpy.context.view_layer.update()

    def pose(self,location,heading,travel):
        rig=self.rig
        rig.location=location
        rig.rotation_quaternion=Quaternion((0,0,1),heading)@self.base_rotation
        for bone in rig.pose.bones:
            bone.matrix_basis.identity()
        bpy.context.view_layer.update()
        if travel is not None:
            if not self.walk:
                raise RuntimeError('The approved field technician has no saved walking action.')
            step=1+(travel*WALK.stance/WALK.stride%1)*WALK.frames
            for name,attr,curve in self.walk:
                getattr(rig.pose.bones[name],attr)[curve.array_index]=curve.evaluate(step)
            bpy.context.view_layer.update()

    def grip(self,side,wrist,contact,normal=(0,0,1)):
        rig=self.rig
        contact,wrist=Vector(contact),Vector(wrist)
        arm_pose(rig,side,wrist,contact)
        for digit,offset in (('Index',.023),('Middle',.006),('Ring',-.010),('Pinky',-.024)):
            target=contact+Vector(normal)*offset
            for j in (2,3):
                b=rig.pose.bones[f'{digit}{j}.{side}']
                direction=target-world_joint(rig,b.name)
                if direction.length>.003:
                    aim(rig,b,direction)
        return world_joint(rig,f'Wrist.{side}')

    def look(self,point):
        rig=self.rig
        head=rig.pose.bones['Head']
        origin=rig.matrix_world@head.head
        local=rig.matrix_world.inverted().to_3x3()@(Vector(point)-origin)
        tilt=min(.40,max(-.19,math.atan2(-local.z,max(.12,abs(local.y)))))
        head.rotation_quaternion=Quaternion((1,0,0),tilt)


def show(objects,visible):
    for obj in objects:
        obj.hide_render=not visible
