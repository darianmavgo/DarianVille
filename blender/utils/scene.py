"""
utils/scene.py — Camera, lighting and world setup for DarianVille.
"""

import bpy
import math
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import config as C


def clear_scene():
    """Remove all objects, meshes, materials and lights from the scene."""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    for block in bpy.data.meshes:
        bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        bpy.data.materials.remove(block)
    for block in bpy.data.lights:
        bpy.data.lights.remove(block)
    for block in bpy.data.cameras:
        bpy.data.cameras.remove(block)


def setup_world():
    """Configure the world background (sky gradient)."""
    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(30)
    sky.sun_rotation  = math.radians(45)

    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])

    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_sun():
    """Add a sun lamp for primary directional lighting."""
    bpy.ops.object.light_add(type='SUN', location=(0, 0, C.RING_TOTAL_HEIGHT + 50))
    sun = bpy.context.active_object
    sun.name = "Sun"
    sun.data.energy = C.SUN_ENERGY
    sun.data.angle  = math.radians(5)
    sun.rotation_euler = (
        math.radians(90 - C.SUN_ANGLE_DEG),
        0,
        math.radians(45),
    )
    return sun


def setup_camera():
    """Add an isometric-ish overview camera."""
    bpy.ops.object.camera_add()
    cam_obj = bpy.context.active_object
    cam_obj.name = "Camera_Overview"
    cam_obj.location = (
        C.CAMERA_DIST * math.cos(math.radians(45)),
        C.CAMERA_DIST * math.sin(math.radians(45)),
        C.CAMERA_HEIGHT,
    )
    # Point camera at origin
    dx = -cam_obj.location[0]
    dy = -cam_obj.location[1]
    dz = -cam_obj.location[2]
    dist = math.sqrt(dx*dx + dy*dy + dz*dz)
    pitch = math.atan2(-dz, math.sqrt(dx*dx + dy*dy))
    yaw   = math.atan2(dy, dx)
    cam_obj.rotation_euler = (math.pi/2 + pitch, 0, yaw + math.pi/2)
    cam_obj.data.lens = 35
    bpy.context.scene.camera = cam_obj
    return cam_obj


def setup_render():
    """Configure render settings."""
    scene = bpy.context.scene
    scene.render.engine         = C.RENDER_ENGINE
    scene.render.resolution_x   = 3840
    scene.render.resolution_y   = 2160
    scene.render.resolution_percentage = 100
    if C.RENDER_ENGINE == "CYCLES":
        scene.cycles.samples    = C.RENDER_SAMPLES
        scene.cycles.use_denoising = True


def setup_scene():
    """Run all scene setup steps."""
    clear_scene()
    setup_world()
    setup_sun()
    setup_camera()
    setup_render()
    print("[scene] Scene configured.")
