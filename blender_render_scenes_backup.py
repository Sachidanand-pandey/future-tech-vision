
import bpy
import sys
import json
import os
import math
import glob
import subprocess

from mathutils import Vector


# --------------------------------------------------
# READ COMMAND LINE ARGUMENTS
# --------------------------------------------------

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

if len(args) != 2:
    raise SystemExit(
        'Usage: blender -b -P blender_render_scenes.py -- script.json output_dir'
    )

script_path, out_dir = args

os.makedirs(out_dir, exist_ok=True)


with open(script_path, encoding='utf-8') as f:
    data = json.load(f)


# --------------------------------------------------
# MATERIALS
# --------------------------------------------------

def mat(name, color, metallic=0.0, emission=0.0):

    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True

    principled = material.node_tree.nodes.get('Principled BSDF')

    principled.inputs['Base Color'].default_value = (*color, 1)
    principled.inputs['Metallic'].default_value = metallic
    principled.inputs['Roughness'].default_value = 0.3

    if emission:
        principled.inputs['Emission Color'].default_value = (*color, 1)
        principled.inputs['Emission Strength'].default_value = emission

    return material


BLUE = mat('Electric blue', (.02, .22, .8), .5, .15)
DARK = mat('Graphite', (.018, .025, .04), .7)
SILVER = mat('Titanium', (.42, .5, .58), .8)
GREEN = mat('Energy green', (.02, .8, .25), .2, .8)
GOLD = mat('Amber', (.9, .38, .025), .4, .15)
WHITE = mat('White', (.8, .86, .95), .1)


# --------------------------------------------------
# BASIC OBJECT FUNCTIONS
# --------------------------------------------------

def assign(obj, material):
    obj.data.materials.append(material)
    return obj


def cube(name, loc, scale, material, bevel=.08):

    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=loc
    )

    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    if bevel:
        modifier = obj.modifiers.new(
            'Rounded edges',
            'BEVEL'
        )
        modifier.width = bevel
        modifier.segments = 2

    return assign(obj, material)


def sphere(name, loc, scale, material):

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=20,
        ring_count=12,
        location=loc
    )

    obj = bpy.context.object
    obj.name = name
    obj.scale = scale

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return assign(obj, material)


def cyl(name, loc, radius, depth, material, rot=(0, 0, 0)):

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24,
        radius=radius,
        depth=depth,
        location=loc,
        rotation=rot
    )

    obj = bpy.context.object
    obj.name = name

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return assign(obj, material)


# --------------------------------------------------
# CLEAR PREVIOUS SCENE
# --------------------------------------------------

def clear():

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


# --------------------------------------------------
# DETECT TOPIC CATEGORY
# --------------------------------------------------

def category(topic):

    topic = topic.lower()

    if any(x in topic for x in [
        'robot',
        'artificial intelligence',
        'machine learning'
    ]):
        return 'robot'

    if any(x in topic for x in [
        'moon',
        'mars',
        'space',
        'satellite',
        'rocket',
        'planet'
    ]):
        return 'space'

    if any(x in topic for x in [
        'phone',
        'smartphone',
        'chip',
        'processor',
        'computer',
        'augmented reality',
        'smart glasses',
        'display'
    ]):
        return 'phone'

    if any(x in topic for x in [
        'electric',
        'vehicle',
        'battery',
        'braking',
        'car',
        'solid-state'
    ]):
        return 'car'

    return 'science'


# --------------------------------------------------
# BUILD 3D OBJECTS
# --------------------------------------------------

def build(kind, idx):

    cube(
        'Dark studio floor',
        (0, 0, -.18),
        (200, 200, .25),
        DARK,
        .01
    )

    if kind == 'car':

        cube(
            'EV chassis',
            (0, 0, 1),
            (3.5, 1.5, .55),
            BLUE,
            .22
        )

        cube(
            'Cabin',
            (-.25, 0, 1.55),
            (1.7, 1.25, .65),
            SILVER,
            .2
        )

        for x in [-1.15, 1.15]:
            for y in [-.82, .82]:

                cyl(
                    'Rubber wheel',
                    (x, y, .68),
                    .43,
                    .2,
                    DARK,
                    (math.pi / 2, 0, 0)
                )

                cyl(
                    'Alloy hub',
                    (x, y * 1.01, .68),
                    .21,
                    .21,
                    GOLD,
                    (math.pi / 2, 0, 0)
                )

        cube(
            'Battery pack',
            (0, 0, .43),
            (2.2, .85, .2),
            GREEN,
            .04
        )

        for i in range(6):

            cube(
                'Battery cell',
                (-.85 + i * .34, 0, .57),
                (.24, .65, .12),
                GOLD,
                .025
            )

        for i in range(8):

            obj = sphere(
                'Energy particle',
                (-2.3 + i * .65, -.1, 1.2 + (i % 3) * .18),
                (.07, .07, .07),
                GREEN
            )

            obj.keyframe_insert(
                data_path='location',
                frame=1
            )

            obj.location.z += .3

            obj.keyframe_insert(
                data_path='location',
                frame=96
            )

    elif kind == 'robot':

        sphere(
            'Robot head',
            (0, 0, 2.5),
            (.65, .58, .62),
            SILVER
        )

        cube(
            'Robot torso',
            (0, 0, 1.45),
            (1.1, .7, 1.2),
            DARK,
            .18
        )

        cube(
            'Face display',
            (0, -.53, 2.5),
            (.75, .05, .2),
            BLUE,
            .03
        )

        for x in [-.8, .8]:

            cube(
                'Robot arm',
                (x, 0, 1.45),
                (.25, .3, .9),
                SILVER,
                .1
            )

            sphere(
                'Robot hand',
                (x, -.02, .92),
                (.2, .18, .2),
                GREEN
            )

        for x in [-.3, .3]:

            cube(
                'Robot leg',
                (x, 0, .5),
                (.25, .35, .85),
                SILVER,
                .08
            )

        for i in range(4):

            sphere(
                'Data node',
                (-1.5 + i, .6, 2.8),
                (.1, .1, .1),
                GREEN
            )

    elif kind == 'space':

        sphere(
            'Planet',
            (0, .4, 1.3),
            (1.45, 1.45, 1.45),
            BLUE
        )

        cyl(
            'Satellite body',
            (-1.8, 0, 2.4),
            .28,
            .8,
            GOLD,
            (0, math.pi / 2, 0)
        )

        for x in [-2.5, -1.1]:

            cube(
                'Solar panel',
                (x, 0, 2.4),
                (.7, .06, .5),
                GREEN,
                .02
            )

        for i in range(18):

            sphere(
                'Star',
                (
                    ((i * 17) % 13 - 6) * .6,
                    ((i * 11) % 9 - 4) * .6,
                    .4 + (i % 5) * .55
                ),
                (.025, .025, .025),
                WHITE
            )

    elif kind == 'phone':

        cube(
            'Phone body',
            (0, 0, 1.5),
            (1.55, .2, 2.8),
            DARK,
            .16
        )

        cube(
            'Screen',
            (0, -.12, 1.5),
            (1.4, .025, 2.62),
            BLUE,
            .1
        )

        cube(
            'Processor',
            (0, -.2, 2),
            (.48, .06, .48),
            GOLD,
            .05
        )

        for i in range(5):

            cube(
                'Circuit trace',
                (-.5 + i * .25, -.18, 1),
                (.025, .02, .9),
                GREEN,
                .01
            )

    else:

        cyl(
            'Science platform',
            (0, 0, .25),
            1.5,
            .3,
            DARK
        )

        sphere(
            'Atomic nucleus',
            (0, 0, 1.7),
            (.35, .35, .35),
            GOLD
        )

        for angle in [0, math.pi / 3, -math.pi / 3]:

            bpy.ops.mesh.primitive_torus_add(
                major_radius=1.15,
                minor_radius=.025,
                location=(0, 0, 1.7),
                rotation=(angle, .3, 0)
            )

            assign(
                bpy.context.object,
                BLUE
            )

            sphere(
                'Electron',
                (
                    1.15 * math.cos(angle),
                    1.15 * math.sin(angle),
                    1.7
                ),
                (.1, .1, .1),
                GREEN
            )


# --------------------------------------------------
# RENDER ONE SCENE
# --------------------------------------------------

def render_one(i, scene_obj, topic, output_dir):

    clear()

    kind = category(
        topic + ' ' + scene_obj.get('visual_prompt', '')
    )

    print(
        'Scene category:',
        kind,
        flush=True
    )

    build(kind, i)

    # Camera
    bpy.ops.object.camera_add(
        location=(7, -10, 6)
    )

    camera = bpy.context.object

    direction = Vector((0, 0, 1.3)) - camera.location

    camera.rotation_euler = direction.to_track_quat(
        '-Z',
        'Y'
    ).to_euler()

    bpy.context.scene.camera = camera

    # Lighting
    bpy.ops.object.light_add(
        type='AREA',
        location=(2, -4, 7)
    )

    bpy.context.object.data.energy = 850
    bpy.context.object.data.size = 6

    bpy.ops.object.light_add(
        type='AREA',
        location=(-4, 3, 5)
    )

    bpy.context.object.data.energy = 500
    bpy.context.object.data.size = 5

    # Render settings
    scene = bpy.context.scene

    scene.render.engine = 'BLENDER_EEVEE'

    scene.render.resolution_x = 540
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 70

    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 96

    # PNG image sequence
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'

    prefix = os.path.join(
        output_dir,
        f'scene_{i:02}_frame_'
    )

    scene.render.filepath = prefix

    # Camera animation
    camera.keyframe_insert(
        data_path='rotation_euler',
        frame=1
    )

    camera.rotation_euler.z += .12

    camera.keyframe_insert(
        data_path='rotation_euler',
        frame=96
    )

    # Remove old PNG files for this scene
    for old_frame in glob.glob(prefix + '*.png'):
        os.remove(old_frame)

    # Render animation
    print(
        f'Rendering PNG frames for scene {i}...',
        flush=True
    )

    bpy.ops.render.render(animation=True)

    # Find generated PNG frames
    pattern = prefix + '*.png'
    frames = sorted(glob.glob(pattern))

    if not frames:
        raise RuntimeError(
            f'No PNG frames generated for scene {i}'
        )

    print(
        f'Generated {len(frames)} frames for scene {i}',
        flush=True
    )

    # Convert PNG sequence to MP4
    mp4_path = os.path.join(
        output_dir,
        f'scene_{i:02}.mp4'
    )

    command = [
        'ffmpeg',
        '-y',
        '-framerate', '24',
        '-i', prefix + '%04d.png',
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-preset', 'ultrafast',
        '-crf', '23',
        mp4_path
    ]

    print(
        f'Converting scene {i} into MP4...',
        flush=True
    )

    subprocess.run(
        command,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True
    )

    if not os.path.exists(mp4_path):
        raise RuntimeError(
            f'MP4 conversion failed for scene {i}'
        )

    # Remove temporary PNG files
    for frame in frames:
        os.remove(frame)

    print(
        f'Scene {i} completed successfully!',
        flush=True
    )


# --------------------------------------------------
# GENERATE FIVE SCENES
# --------------------------------------------------

topic = data.get('topic', {}).get('topic', '')

scenes = data.get('scenes', [])

if len(scenes) < 5:
    raise RuntimeError(
        f'Expected five scenes, found {len(scenes)}'
    )

for i, scene_obj in enumerate(scenes[:5], 1):

    print(
        f'\nRendering 3D scene {i} of 5',
        flush=True
    )

    render_one(
        i,
        scene_obj,
        topic,
        out_dir
    )


print(
    '\nBLENDER_SCENES_COMPLETE',
    flush=True
)
