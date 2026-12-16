"""Pose the downloaded Quaternius hand and sleeve for tabletop contact shots."""

from mathutils import Matrix, Quaternion, Vector

import bpy

from world import group, material


def axes(wrist, tip):
    forward=(tip-wrist).normalized()
    across=Vector((0,0,1)).cross(forward).normalized()
    return Matrix((forward,across,forward.cross(across))).transposed()


class ModelGlove:
    def __init__(self,path):
        original=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        imported=set(bpy.data.objects)-original
        arm=next(o for o in imported if o.type=='ARMATURE')
        body=next(o for o in imported if o.type=='MESH' and o.name.startswith('Casual_Body'))
        arm.animation_data_clear()
        for bone in arm.pose.bones:
            bone.matrix_basis.identity()
        bpy.context.view_layer.update()
        rig=arm.pose.bones
        origin=arm.matrix_world @ rig['Wrist.R'].head
        palm=arm.matrix_world @ rig['Index4.R'].tail
        rest=axes(origin,palm)
        curl_axis=arm.matrix_world.to_quaternion().inverted() @ rest.col[1]
        arm_group_ids={g.index for g in body.vertex_groups
                       if g.name.endswith('.R') and g.name.startswith(('UpperArm','LowerArm','Wrist',
                           'Index','Middle','Pinky','Ring','Thumb'))}
        keep={v.index for v in body.data.vertices if sum(g.weight for g in v.groups
                                                       if g.group in arm_group_ids)>.55}
        faces=[p for p in body.data.polygons if set(p.vertices)<=keep]
        indices=sorted({v for p in faces for v in p.vertices})
        address={old:new for new,old in enumerate(indices)}
        triangles=[tuple(address[i] for i in p.vertices) for p in faces]
        glove=material('Graphite insulated glove','303944',.02,.73)
        sleeve=material('Forest-green winter sleeve','27454a',.02,.82)
        owner=group('Quaternius hoodie sleeve and gloved hand')
        self.poses={}
        for pose,curled in (('press',.79),('pinch',.59)):
            for finger in ('Middle','Ring','Pinky','Thumb'):
                for part in (2,3):
                    bone=rig[f'{finger}{part}.R']
                    local_axis=bone.bone.matrix_local.to_quaternion().inverted() @ curl_axis
                    bone.rotation_mode='QUATERNION'
                    bone.rotation_quaternion=Quaternion(local_axis,curled*(.47 if finger=='Thumb' else 1.))
            bpy.context.view_layer.update()
            endpoint=arm.matrix_world @ rig['Index4.R'].tail
            frame=axes(origin,endpoint).transposed()
            evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            points=[]
            for i in indices:
                v=frame @ (evaluated.matrix_world @ evaluated.data.vertices[i].co-origin)
                # Continue the out-of-frame side of the upper sleeve toward the shoulder.
                back=max(0.,-v.x-.19)
                v.x-=min(.075,back)*3.7+back*4.4
                v.y-=1.28*back
                v.z+=1.22*back
                points.append(v)
            mesh=bpy.data.meshes.new(f'Quaternius {pose} arm')
            mesh.from_pydata(points,[],triangles)
            mesh.update()
            mesh.materials.append(sleeve)
            mesh.materials.append(glove)
            for poly,src in zip(mesh.polygons,faces,strict=True):
                poly.material_index=int(body.data.materials[src.material_index].name.startswith('Skin'))
            hand=bpy.data.objects.new(f'Quaternius {pose} arm',mesh)
            owner.objects.link(hand)
            self.poses[pose]=(hand,(endpoint-origin).length)
        for obj in imported:
            bpy.data.objects.remove(obj,do_unlink=True)
        self.owner=owner

    def pose(self,kind,wrist,tip):
        wrist,tip=Vector(wrist),Vector(tip)
        self.owner.hide_render=False
        for name,(obj,length) in self.poses.items():
            obj.hide_render=name!=kind
            if name==kind:
                basis=axes(wrist,tip)
                scale=(tip-wrist).length/length
                obj.matrix_world=(basis*scale).to_4x4()
                obj.location=wrist

    def hide(self):
        self.owner.hide_render=True
