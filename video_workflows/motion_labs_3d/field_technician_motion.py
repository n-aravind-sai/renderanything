"""Bake repeatable technician gaits with planted stance and a running flight phase."""

from dataclasses import dataclass
import math

import bpy
from mathutils import Matrix, Vector


@dataclass(frozen=True)
class Gait:
    name: str
    frames: int
    stride: float
    stance: float
    lift: float
    drop: float
    bounce: float
    lean: float
    swing: float

    @property
    def speed(self):
        return self.stride*30/(self.frames*self.stance)


WALK=Gait('Walk',34,.66,.63,.132,.063,.012,.035,.15)
RUN=Gait('Run',23,.87,.415,.262,.154,.054,.22,.245)


def move_bone(rig,bone,offset):
    pose=bone.matrix.copy()
    pose.translation+=rig.matrix_world.inverted().to_3x3()@offset
    bone.matrix=pose
    bpy.context.view_layer.update()


def rotate_bone(rig,bone,axis,angle):
    local_axis=rig.matrix_world.inverted().to_3x3()@Vector(axis)
    base=Matrix.Translation(bone.head)
    bone.matrix=base@Matrix.Rotation(angle,4,local_axis)@base.inverted()@bone.matrix
    bpy.context.view_layer.update()


def footfall(phase,gait):
    if phase<gait.stance:
        return gait.stride*(phase/gait.stance-.5),0.,0.
    t=(phase-gait.stance)/(1-gait.stance)
    lift=math.sin(math.pi*t)**1.55
    return gait.stride*(.5-t*t*(3-2*t)),gait.lift*lift,.36*lift*math.sin(math.tau*t)


def place_leg(rig,side,target,pitch,lengths,aim):
    bones=rig.pose.bones
    thigh,shin,foot=(bones[f'{name}.{side}'] for name in ('UpperLeg','LowerLeg','Foot'))
    hip=rig.matrix_world@thigh.head
    vector=target-hip
    normal=vector.normalized()
    a,b=lengths
    distance=min(vector.length,a+b-.0004)
    if vector.length-distance>.004:
        raise ValueError(f'{side} foot target is beyond the technician leg range.')
    pole=Vector((-.06 if side=='R' else .06,-1,0))
    forward=(pole-normal*pole.dot(normal)).normalized()
    along=(a*a+distance*distance-b*b)/(2*distance)
    knee=hip+normal*along+forward*math.sqrt(max(0.,a*a-along*along))
    aim(rig,thigh,knee-hip)
    aim(rig,shin,target-rig.matrix_world@shin.head)
    move_bone(rig,foot,target-rig.matrix_world@foot.head)
    rotate_bone(rig,foot,(1,0,0),pitch)


def bake_gaits(rig,arm_pose,aim):
    scene=bpy.context.scene
    animation=rig.animation_data
    initial=animation.action
    initial_slot=animation.action_slot
    known={}
    for gait in (WALK,RUN):
        action=bpy.data.actions.new(f'Technician | {gait.name} in place')
        action.asset_mark()
        action.asset_data.description=f'{gait.name} loop at 30 fps. Travel toward -Y at {gait.speed:.2f} m/s.'
        action['Travel speed m/s']=gait.speed
        action['Cycle frames']=gait.frames
        action['Stance fraction']=gait.stance
        animation.action=action
        previous={}
        for f in range(gait.frames+1):
            scene.frame_set(f+1)
            for bone in rig.pose.bones:
                bone.rotation_mode='QUATERNION'
                bone.matrix_basis.identity()
            bpy.context.view_layer.update()
            phase=f/gait.frames
            sw=math.cos(math.tau*phase)
            bones=rig.pose.bones
            shift=.018*math.sin(math.tau*phase)
            h=phase-(gait.stance*.5 if gait is RUN else 0.)
            lift=-gait.drop-gait.bounce*math.cos(2*math.tau*h)
            feet={}
            for side,offset in (('R',0.),('L',.5)):
                hip,knee,boot=(rig.matrix_world@bones[f'{name}.{side}'].head
                               for name in ('UpperLeg','LowerLeg','Foot'))
                lengths=(hip-knee).length,(knee-boot).length
                along,up,pitch=footfall((phase+offset)%1,gait)
                target=boot+Vector((0,along,up))
                horizontal=(target.x-hip.x-shift)**2+(target.y-hip.y)**2
                reach_z=math.sqrt(max(0.,(sum(lengths)-.012)**2-horizontal))
                lift=min(lift,target.z+reach_z-hip.z)
                feet[side]=(target,pitch,lengths)
            move_bone(rig,bones['Body'],Vector((shift,0,lift)))
            rotate_bone(rig,bones['Torso'],(1,0,0),gait.lean)
            rotate_bone(rig,bones['Chest'],(0,0,1),.095*sw)
            rotate_bone(rig,bones['Head'],(1,0,0),-.57*gait.lean)
            for side,side_sign in (('R',-1),('L',1)):
                target,pitch,lengths=feet[side]
                place_leg(rig,side,target,pitch,lengths,aim)
                arm_sw=sw*-side_sign
                wrist=Vector((.247*side_sign,-.118+gait.swing*arm_sw,
                              1.035+.115*(gait is RUN)-.048*arm_sw))
                fingers=Vector((0,-.165,-.16)) if gait is RUN else Vector((0,.14*arm_sw,-.23))
                arm_pose(rig,side,wrist,wrist+fingers)
                for digit in ('Index','Middle','Ring','Pinky'):
                    for joint in (2,3):
                        bone=bones[f'{digit}{joint}.{side}']
                        bone.rotation_quaternion=Matrix.Rotation(.59 if gait is RUN else .22,3,'X').to_quaternion()
            for bone in bones:
                if bone.name in ('Body','Torso','Chest','Head') or bone.name.startswith(
                    ('UpperLeg','LowerLeg','Foot','UpperArm','LowerArm','Wrist','Index','Middle','Ring','Pinky')
                ):
                    quaternion=bone.rotation_quaternion.copy()
                    if bone.name in previous:
                        quaternion.make_compatible(previous[bone.name])
                    previous[bone.name]=quaternion
                    bone.rotation_quaternion=quaternion
                    bone.keyframe_insert('rotation_quaternion',frame=f+1,group=bone.name)
                if bone.name=='Body' or bone.name.startswith('Foot.'):
                    bone.keyframe_insert('location',frame=f+1,group=bone.name)
        known[gait.name]=action
    for action in known.values():
        track=animation.nla_tracks.new()
        track.name=action.name
        track.strips.new(action.name,1,action)
        track.mute=True
    animation.use_nla=False
    animation.action=initial
    animation.action_slot=initial_slot
    scene.frame_set(1)
    return known
