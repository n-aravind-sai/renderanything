"""World-space light sources and bounded indirect light for Blender shot proofs."""
import math

import bpy
from mathutils import Vector

from world import area


def daylight(stage, *, azimuth_degrees, elevation_degrees, sun_energy, sky_strength,
             sun_color=(1., .91, .79), angular_degrees=.75):
    """Aim direct sun and procedural sky from the same direction."""
    azimuth = math.radians(azimuth_degrees)
    elevation = math.radians(elevation_degrees)
    sunward = Vector((math.cos(elevation)*math.cos(azimuth),
                      math.cos(elevation)*math.sin(azimuth),math.sin(elevation)))
    tree = stage.scene.world.node_tree
    sky = tree.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'HOSEK_WILKIE'
    sky.sun_direction = sunward
    background = tree.nodes.get('Background')
    background.inputs['Strength'].default_value = sky_strength
    tree.links.new(sky.outputs['Color'],background.inputs['Color'])

    sun = bpy.data.lights.new('Sun matched to sky','SUN')
    sun.energy,sun.color,sun.angle = sun_energy,sun_color,math.radians(angular_degrees)
    sunlight = bpy.data.objects.new(sun.name,sun)
    stage.lighting.objects.link(sunlight)
    sunlight.rotation_euler = (-sunward).to_track_quat('-Z','Y').to_euler()
    return sunlight


def rectangular_source(stage,name,position,target,*,energy,width,height,color):
    """Aim a soft source whose dimensions match a window or fixture."""
    light = area(name,position,target,energy,width,color,stage.lighting)
    light.data.shape = 'RECTANGLE'
    light.data.size_y = height
    return light


def screen_indirect(scene,*,bounce_distance):
    """Enable a low-resolution EEVEE reflection and short-range bounce pass."""
    settings = scene.eevee
    settings.use_raytracing = True
    settings.ray_tracing_method = 'SCREEN'
    settings.use_fast_gi = True
    settings.fast_gi_method = 'GLOBAL_ILLUMINATION'
    settings.fast_gi_distance = bounce_distance
    settings.fast_gi_resolution = '4'
    settings.fast_gi_ray_count = 4
    settings.fast_gi_step_count = 12
    settings.fast_gi_thickness_near = .035
    settings.use_overscan = True
    settings.overscan_size = 3

    trace = settings.ray_tracing_options
    trace.resolution_scale = '4'
    trace.screen_trace_thickness = .055
    trace.screen_trace_quality = .35
    trace.trace_max_roughness = .58
    trace.denoise_temporal = False
