import bpy
import sys
import json
import os
import math
import glob
import subprocess
from mathutils import Vector

# --------------------------------------------------
# INPUT FILES
# --------------------------------------------------

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

if len(args) != 2:
    raise SystemExit(
        "Usage: blender -b -P blender_render_scenes.py -- script.json output_dir"
    )

script_path, OUT = args
os.makedirs(OUT, exist_ok=True)

with open(script_path, encoding="utf-8") as f:
    DATA = json.load(f)

FPS = 24
END = 96
W = 540
H = 960

# --------------------------------------------------
# MATERIALS
# --------------------------------------------------

def mat(name, color, metallic=0, emission=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True

    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = 0.28

    if emission:
        p.inputs["Emission Color"].default_value = (*color, 1)
        p.inputs["Emission Strength"].default_value = emission

    return m


BLUE = mat("Electric blue", (.015, .16, .65), .55, .2)
CYAN = mat("Cyan glow", (.015, .65, .9), .25, 1.1)
DARK = mat("Midnight graphite", (.012, .018, .035), .65)
SILVER = mat("Brushed titanium", (.42, .5, .62), .8)
GREEN = mat("Energy green", (.02, .75, .28), .25, .8)
GOLD = mat("Warm amber", (.95, .36, .035), .45, .2)
WHITE = mat("Soft white", (.8, .88, 1), .1)
PURPLE = mat("Violet", (.28, .08, .7), .4, .35)

# --------------------------------------------------
# OBJECT HELPERS
# --------------------------------------------------

def assign(o, m):
    o.data.materials.append(m)
    return o


def bevel(o, w=.05):
    mod = o.modifiers.new("Soft machined edges", "BEVEL")
    mod.width = w
    mod.segments = 3


def cube(n, loc, scale, m, edge=.05):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)

    o = bpy.context.object
    o.name = n
    o.dimensions = scale

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    assign(o, m)

    if edge:
        bevel(o, edge)

    return o


def sphere(n, loc, scale, m):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32,
        ring_count=20,
        location=loc
    )

    o = bpy.context.object
    o.name = n
    o.scale = scale

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    for p in o.data.polygons:
        p.use_smooth = True

    return assign(o, m)


def cyl(n, loc, r, d, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=40,
        radius=r,
        depth=d,
        location=loc,
        rotation=rot
    )

    o = bpy.context.object
    o.name = n
    assign(o, m)
    bevel(o, .02)

    return o


def torus(n, loc, r, minor, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=r,
        minor_radius=minor,
        major_segments=48,
        minor_segments=10,
        location=loc,
        rotation=rot
    )

    return assign(bpy.context.object, m)


# --------------------------------------------------
# ANIMATION HELPERS
# --------------------------------------------------

def animate_loc(o, end):
    start = o.location.copy()

    o.location = start
    o.keyframe_insert(data_path="location", frame=1)

    o.location = end
    o.keyframe_insert(data_path="location", frame=END)


def animate_rot(o, axis="z", amount=math.tau):
    k = {"x": 0, "y": 1, "z": 2}[axis]

    o.rotation_euler[k] = 0
    o.keyframe_insert(data_path="rotation_euler", frame=1)

    o.rotation_euler[k] = amount
    o.keyframe_insert(data_path="rotation_euler", frame=END)


# --------------------------------------------------
# SCENE CLEANUP
# --------------------------------------------------

def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


# --------------------------------------------------
# TOPIC CATEGORY DETECTION
# --------------------------------------------------

def category(topic, prompt):
    t = (topic + " " + prompt).lower()

    if any(x in t for x in [
        "robot",
        "artificial intelligence",
        "machine learning",
        "humanoid"
    ]):
        return "robot"

    if any(x in t for x in [
        "moon",
        "mars",
        "space",
        "satellite",
        "rocket",
        "planet",
        "weather"
    ]):
        return "space"

    if any(x in t for x in [
        "phone",
        "smartphone",
        "chip",
        "processor",
        "computer",
        "augmented reality",
        "smart glasses",
        "display"
    ]):
        return "gadget"

    if any(x in t for x in [
        "electric",
        "vehicle",
        "battery",
        "braking",
        "car",
        "solid-state"
    ]):
        return "ev"

    return "science"


# --------------------------------------------------
# CAMERA AND LIGHTING
# --------------------------------------------------

def setup(index):
    scene = bpy.context.scene

    world = (
        bpy.data.worlds.new("Deep cinematic world")
        if not scene.world
        else scene.world
    )

    scene.world = world
    world.use_nodes = True

    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.006, .012, .035, 1)
    bg.inputs["Strength"].default_value = .25

    cube(
        "Studio floor",
        (0, 0, -.35),
        (200, 200, .35),
        DARK,
        .01
    )

    cyl(
        "Display plinth",
        (0, 0, -.12),
        2.7,
        .18,
        BLUE
    )

    torus(
        "Plinth light ring",
        (0, 0, -.015),
        2.45,
        .025,
        CYAN
    )

    lights = [
        ((3, -5, 7), 1100, 5, (1, 1, 1)),
        ((-4, 1, 4), 750, 4, (.3, .55, 1)),
        ((1, 4, 5), 1200, 3, (.12, .38, 1))
    ]

    for light_index, (loc, energy, size, color) in enumerate(lights):
        bpy.ops.object.light_add(type="AREA", location=loc)

        l = bpy.context.object
        l.data.energy = energy
        l.data.shape = "DISK"
        l.data.size = size
        l.data.color = color

        if hasattr(l.data, "use_shadow"):
            l.data.use_shadow = (light_index == 0)

    starts = [
        (7, -11, 5.5),
        (4.5, -8, 3.5),
        (2.8, -6.5, 2.7),
        (8, -8, 4.2),
        (5.5, -10, 6.5)
    ]

    ends = [
        (5.7, -9.5, 4.8),
        (3.2, -7, 3),
        (2.4, -5.5, 2.2),
        (6, -10, 5),
        (7, -8.5, 5)
    ]

    targets = [
        (0, 0, 1.2),
        (0, 0, 1.4),
        (0, 0, 1.2),
        (0, 0, 1),
        (0, 0, 1.35)
    ]

    bpy.ops.object.camera_add(location=starts[index - 1])

    cam = bpy.context.object
    cam.data.lens = 48
    scene.camera = cam

    for frame, loc in [
        (1, starts[index - 1]),
        (END, ends[index - 1])
    ]:
        cam.location = loc

        cam.rotation_euler = (
            Vector(targets[index - 1]) - cam.location
        ).to_track_quat("-Z", "Y").to_euler()

        cam.keyframe_insert(
            data_path="location",
            frame=frame
        )

        cam.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

    return cam


# --------------------------------------------------
# ELECTRIC VEHICLE SCENES
# --------------------------------------------------

def ev(i):

    if i == 1:
        body = cube(
            "Sculpted electric car",
            (0, 0, 1),
            (3.5, 1.5, .6),
            BLUE,
            .22
        )

        cube(
            "Glass cabin",
            (-.2, 0, 1.55),
            (1.7, 1.2, .65),
            SILVER,
            .16
        )

        for x in [-1.15, 1.15]:
            for y in [-.82, .82]:
                cyl(
                    "Wheel",
                    (x, y, .65),
                    .4,
                    .2,
                    DARK,
                    (math.pi / 2, 0, 0)
                )

                cyl(
                    "Alloy",
                    (x, y * 1.01, .65),
                    .2,
                    .21,
                    CYAN,
                    (math.pi / 2, 0, 0)
                )

        animate_rot(body, amount=.06)

    elif i == 2:
        cube(
            "Battery tray",
            (0, 0, .45),
            (2.8, 1.25, .18),
            DARK
        )

        for n in range(7):
            o = cube(
                "Exploded battery module",
                (-1.15 + n * .38, 0, 1),
                (.29, .8, .48),
                GREEN,
                .05
            )

            animate_loc(
                o,
                (o.location.x, 0, 1.38)
            )

    elif i == 3:
        cyl(
            "Battery cell",
            (0, 0, 1.25),
            .8,
            2,
            GOLD
        )

        cyl(
            "Cell cap",
            (0, 0, 2.3),
            .72,
            .16,
            SILVER
        )

        for n in range(5):
            animate_rot(
                torus(
                    "Charge ring",
                    (0, 0, .45 + n * .36),
                    .86 + n * .04,
                    .02,
                    CYAN
                ),
                amount=math.tau
            )

        for n in range(9):
            o = sphere(
                "Energy particle",
                (
                    math.cos(n) * 1.2,
                    math.sin(n) * 1.2,
                    .6 + n % 3 * .3
                ),
                (.07, .07, .07),
                GREEN
            )

            animate_loc(
                o,
                (
                    o.location.x * .45,
                    o.location.y * .45,
                    o.location.z + .3
                )
            )

    elif i == 4:
        cube(
            "Charging pillar",
            (0, 0, 1.25),
            (.85, .55, 2.5),
            DARK,
            .12
        )

        cube(
            "Display",
            (0, -.29, 1.65),
            (.58, .035, .65),
            CYAN
        )

        torus(
            "Charging cable",
            (.8, 0, .8),
            .62,
            .055,
            SILVER,
            (math.pi / 2, 0, 0)
        )

        cube(
            "Car platform",
            (0, 1.5, .6),
            (2.3, 1, .38),
            BLUE,
            .15
        )

    else:
        cube(
            "Final EV",
            (0, 0, 1),
            (3.2, 1.4, .55),
            BLUE,
            .2
        )

        cube(
            "Battery glow",
            (0, 0, .48),
            (2.2, .8, .16),
            GREEN
        )

        for n in range(12):
            o = sphere(
                "Orbiting energy",
                (
                    math.cos(n) * 1.8,
                    math.sin(n) * 1.3,
                    1.2 + n % 3 * .2
                ),
                (.06, .06, .06),
                CYAN
            )

            animate_rot(o)
            # --------------------------------------------------
# SPACE SCENES
# --------------------------------------------------

def space(i):

    if i == 1:
        o = sphere(
            "Blue planet",
            (0, 0, 1.4),
            (1.55,) * 3,
            BLUE
        )

        torus(
            "Planet orbit",
            (0, 0, 1.4),
            2.05,
            .025,
            CYAN,
            (1.1, 0, 0)
        )

        animate_rot(o, amount=.35)

    elif i == 2:
        cyl(
            "Satellite core",
            (0, 0, 1.6),
            .35,
            1,
            GOLD,
            (0, math.pi / 2, 0)
        )

        for x in [-1.35, 1.35]:
            o = cube(
                "Solar array",
                (x, 0, 1.6),
                (1.2, .08, .85),
                BLUE
            )

            animate_rot(o, axis="y", amount=.12)

    elif i == 3:
        sphere(
            "Weather observation Earth",
            (0, 0, 1.25),
            (1.35,) * 3,
            BLUE
        )

        for n in range(3):
            o = sphere(
                "Cloud system",
                (-.5 + n * .5, -1, 1.8 + n % 2 * .3),
                (.55, .18, .2),
                WHITE
            )

            animate_loc(
                o,
                (o.location.x + .8, o.location.y, o.location.z + .15)
            )

        for n in range(3):
            animate_rot(
                torus(
                    "Atmosphere data orbit",
                    (0, 0, 1.25),
                    1.8 + n * .18,
                    .018,
                    CYAN,
                    (1.2 + n * .25, 0, 0)
                )
            )

    elif i == 4:
        cyl(
            "Launch tower",
            (-1.2, 0, 1.5),
            .18,
            3,
            SILVER
        )

        r = cyl(
            "Weather rocket",
            (0, 0, 1.4),
            .32,
            2.3,
            WHITE
        )

        sphere(
            "Rocket nose",
            (0, 0, 2.65),
            (.32, .32, .55),
            GOLD
        )

        animate_loc(r, (0, 0, 2))

    else:
        o = sphere(
            "Planet finale",
            (0, 0, 1.35),
            (1.5,) * 3,
            BLUE
        )

        animate_rot(o, amount=.5)

        torus(
            "Final orbital path",
            (0, 0, 1.35),
            2.1,
            .025,
            CYAN,
            (1.1, 0, 0)
        )

        sat = cube(
            "Orbiting satellite",
            (2.1, 0, 2),
            (.55, .35, .35),
            GOLD
        )

        animate_rot(sat)


# --------------------------------------------------
# GADGET AND DISPLAY SCENES
# --------------------------------------------------

def gadget(i):

    if i == 1:
        cube(
            "Smartphone body",
            (0, 0, 1.4),
            (1.5, .18, 2.7),
            DARK,
            .16
        )

        cube(
            "Glass screen",
            (0, -.105, 1.4),
            (1.38, .025, 2.52),
            BLUE,
            .1
        )

        sphere(
            "Digital interface orb",
            (0, -.35, 2),
            (.38, .12, .38),
            CYAN
        )

    elif i == 2:
        for x in [-.62, .62]:
            cube(
                "AR lens",
                (x, 0, 1.6),
                (.95, .12, .65),
                BLUE,
                .16
            )

            torus(
                "Lens rim",
                (x, -.08, 1.6),
                .42,
                .035,
                CYAN,
                (math.pi / 2, 0, 0)
            )

        cube(
            "Glasses bridge",
            (0, 0, 1.62),
            (.35, .12, .12),
            SILVER
        )

        cube(
            "Glasses arm",
            (0, .35, 1.6),
            (1.8, .09, .1),
            DARK
        )

    elif i == 3:
        cube(
            "Processor package",
            (0, 0, 1.4),
            (1.25, .3, 1.25),
            DARK,
            .1
        )

        cube(
            "Chip core",
            (0, -.2, 1.4),
            (.72, .08, .72),
            GOLD
        )

        for n in range(8):
            o = cube(
                "Circuit trace",
                (-1 + n * .28, -.08, .45),
                (.035, .04, 1.1),
                CYAN
            )

            animate_loc(
                o,
                (o.location.x, o.location.y, o.location.z + .25)
            )

    elif i == 4:
        sphere(
            "Human head model",
            (0, 0, 1.5),
            (.55, .48, .72),
            SILVER
        )

        for n in range(3):
            o = cube(
                "Floating AR panel",
                (-1 + n, -.55, 2.4 + n % 2 * .3),
                (.72, .035, .48),
                BLUE
            )

            animate_loc(
                o,
                (o.location.x, o.location.y, o.location.z + .18)
            )

    else:
        cube(
            "Future device",
            (0, 0, 1.4),
            (1.4, .18, 2.5),
            DARK,
            .16
        )

        cube(
            "Glowing display",
            (0, -.11, 1.4),
            (1.28, .025, 2.32),
            PURPLE
        )

        for n in range(5):
            o = sphere(
                "Interface particle",
                (
                    math.cos(n) * 1,
                    -.3,
                    1.2 + math.sin(n) * .8
                ),
                (.09,) * 3,
                CYAN
            )

            animate_rot(o)


# --------------------------------------------------
# ROBOT SCENES
# --------------------------------------------------

def robot(i):

    if i == 1:
        sphere(
            "Robot head",
            (0, 0, 2.5),
            (.62, .55, .62),
            SILVER
        )

        cube(
            "Robot torso",
            (0, 0, 1.45),
            (1.1, .7, 1.15),
            DARK
        )

        cube(
            "Robot visor",
            (0, -.51, 2.5),
            (.75, .045, .2),
            CYAN
        )

        for x in [-.8, .8]:
            a = cube(
                "Robot arm",
                (x, 0, 1.45),
                (.25, .3, .9),
                SILVER
            )

            animate_rot(
                a,
                axis="y",
                amount=.18 if x > 0 else -.18
            )

        for x in [-.3, .3]:
            cube(
                "Robot leg",
                (x, 0, .5),
                (.28, .35, .85),
                SILVER
            )

    elif i == 2:
        sphere(
            "Robot sensor housing",
            (0, 0, 1.5),
            (1, .6, .85),
            DARK
        )

        sphere(
            "Optical sensor",
            (0, -.55, 1.5),
            (.38, .12, .38),
            CYAN
        )

        animate_rot(
            torus(
                "Sensor scan ring",
                (0, -.62, 1.5),
                .62,
                .025,
                GREEN,
                (math.pi / 2, 0, 0)
            )
        )

    elif i == 3:
        cyl(
            "Robotic wrist",
            (0, 0, 1),
            .38,
            .8,
            SILVER
        )

        cube(
            "Robotic palm",
            (0, 0, 1.65),
            (.85, .35, .45),
            DARK
        )

        for n in range(4):
            f = cube(
                "Mechanical finger",
                (-.3 + n * .2, -.02, 2.05),
                (.12, .16, .55),
                SILVER
            )

            animate_rot(f, axis="x", amount=.15)

    elif i == 4:
        cube(
            "Robot service station",
            (0, 0, .45),
            (2.8, .65, .3),
            DARK
        )

        for n in range(3):
            b = sphere(
                "Mini service robot",
                (-.9 + n * .9, 0, 1.2),
                (.35, .3, .42),
                SILVER
            )

            animate_loc(
                b,
                (b.location.x + .15, 0, 1.35)
            )

    else:
        sphere(
            "Robot hero head",
            (0, 0, 2.2),
            (.72, .62, .7),
            SILVER
        )

        cube(
            "Robot hero chest",
            (0, 0, 1),
            (1.45, .75, 1),
            BLUE,
            .18
        )

        animate_rot(
            torus(
                "Power core",
                (0, -.4, 1.2),
                .28,
                .06,
                CYAN,
                (math.pi / 2, 0, 0)
            )
        )


# --------------------------------------------------
# SCIENCE SCENES
# --------------------------------------------------

def science(i):

    if i == 1:
        sphere(
            "Scientific core",
            (0, 0, 1.4),
            (.42,) * 3,
            GOLD
        )

        for a in [0, math.pi / 3, -math.pi / 3]:
            animate_rot(
                torus(
                    "Atomic orbit",
                    (0, 0, 1.4),
                    1.15,
                    .025,
                    CYAN,
                    (a, .3, 0)
                )
            )

    elif i == 2:
        cyl(
            "Research sample",
            (0, 0, 1.2),
            .62,
            1.8,
            GREEN
        )

        for n in range(5):
            o = sphere(
                "Molecular particle",
                (math.cos(n) * .9, math.sin(n) * .9, 1.2),
                (.16,) * 3,
                GOLD
            )

            animate_rot(o)

    elif i == 3:
        sphere(
            "Central molecule",
            (0, 0, 1.5),
            (.35,) * 3,
            BLUE
        )

        for n in range(6):
            sphere(
                "Molecule node",
                (
                    math.cos(n) * 1,
                    math.sin(n) * 1,
                    1.5 + n % 2 * .3
                ),
                (.2,) * 3,
                GREEN
            )

    elif i == 4:
        cube(
            "Laboratory pedestal",
            (0, 0, .4),
            (2.4, 1.5, .45),
            DARK
        )

        sphere(
            "Experiment orb",
            (0, 0, 1.65),
            (.8,) * 3,
            CYAN
        )

        for n in range(8):
            o = sphere(
                "Data particle",
                (
                    math.cos(n) * 1.25,
                    math.sin(n) * 1.25,
                    1.5
                ),
                (.07,) * 3,
                GOLD
            )

            animate_loc(
                o,
                (
                    o.location.x * .7,
                    o.location.y * .7,
                    o.location.z + .3
                )
            )

    else:
        sphere(
            "Discovery core",
            (0, 0, 1.5),
            (.65,) * 3,
            GOLD
        )

        for n in range(4):
            animate_rot(
                torus(
                    "Discovery energy ring",
                    (0, 0, 1.5),
                    1.15 + n * .2,
                    .025,
                    CYAN,
                    (n * .4, .2, 0)
                )
            )


# --------------------------------------------------
# SCENE BUILDERS
# --------------------------------------------------

BUILDERS = {
    "ev": ev,
    "space": space,
    "gadget": gadget,
    "robot": robot,
    "science": science
}
# --------------------------------------------------
# BLENDER 5.3 ANIMATION COMPATIBILITY
# --------------------------------------------------

def smooth_animation_curves():
    for obj in bpy.context.scene.objects:

        if not obj.animation_data:
            continue

        action = obj.animation_data.action

        if not action:
            continue

        if hasattr(action, "fcurves"):
            for fc in action.fcurves:
                for key in fc.keyframe_points:
                    key.interpolation = "BEZIER"


# --------------------------------------------------
# OPTIMIZED RENDER SETTINGS
# --------------------------------------------------

def configure_render(scene):

    scene.render.engine = "BLENDER_EEVEE"

    # Preserve vertical 9:16 output.
    scene.render.resolution_x = W
    scene.render.resolution_y = H
    scene.render.resolution_percentage = 70

    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = END

    # EEVEE performance settings.
    if hasattr(scene, "eevee"):
        eevee = scene.eevee

        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = 8

        if hasattr(eevee, "taa_samples"):
            eevee.taa_samples = 8

        if hasattr(eevee, "use_gtao"):
            eevee.use_gtao = False

        if hasattr(eevee, "use_soft_shadows"):
            eevee.use_soft_shadows = False

    # Disable costly effects when available.
    if hasattr(scene, "render") and hasattr(scene.render, "use_compositing"):
        scene.render.use_compositing = False

    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.render.resolution_percentage = 70

    # Keep color management consistent.
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1


# --------------------------------------------------
# RENDER ONE SCENE
# --------------------------------------------------

def render_one(i, scene_data, topic):

    clear()

    kind = category(
        topic,
        scene_data.get("visual_prompt", "")
    )

    print(
        f"Scene {i}/5 uses {kind}; "
        f"{scene_data.get('visual_prompt', '')[:90]}",
        flush=True
    )

    setup(i)
    BUILDERS[kind](i)

    scene = bpy.context.scene

    configure_render(scene)

    prefix = os.path.join(
        OUT,
        f"scene_{i:02}_frame_"
    )

    scene.render.filepath = prefix

    smooth_animation_curves()

    # Remove old frames before rendering.
    for old in glob.glob(prefix + "*.png"):
        os.remove(old)

    print(
        f"Rendering scene {i}: {END} frames...",
        flush=True
    )

    bpy.ops.render.render(animation=True)

    frames = sorted(
        glob.glob(prefix + "*.png")
    )

    if len(frames) != END:
        raise RuntimeError(
            f"Scene {i}: expected {END} frames, got {len(frames)}"
        )

    mp4 = os.path.join(
        OUT,
        f"scene_{i:02}.mp4"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(FPS),
        "-i",
        prefix + "%04d.png",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "ultrafast",
        "-crf",
        "21",
        mp4
    ]

    r = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )

    if r.returncode:
        raise RuntimeError(
            f"FFmpeg scene {i} failed: {r.stderr[-1500:]}"
        )

    # Delete temporary PNG frames after MP4 creation.
    for f in frames:
        os.remove(f)

    print(
        f"Scene {i} complete: {mp4}",
        flush=True
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    td = DATA.get("topic", {})

    topic = (
        td.get("topic", "")
        if isinstance(td, dict)
        else str(td)
    )

    scenes = DATA.get("scenes", [])

    if len(scenes) < 5:
        raise RuntimeError(
            f"Need five scenes; got {len(scenes)}"
        )

    scene_limit = int(os.getenv("SCENE_LIMIT", "5"))

    for i, s in enumerate(scenes[:scene_limit], 1):

        print(
            f"\n=== RENDERING SCENE {i}/5 ===",
            flush=True
        )

        render_one(i, s, topic)

    print(
        "\nBLENDER_SCENES_COMPLETE",
        flush=True
    )


if __name__ == "__main__":
    main()