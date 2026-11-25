
import bpy
import sys
import os
import json
import math
import glob
import random
import hashlib
import subprocess

from mathutils import Vector

# ============================================================
# FUTURE TECH VISION - CINEMATIC 3D SCENE GENERATOR
# Blender 5.3+
# Input: script.json
# Output: scene_01.mp4 ... scene_05.mp4
# ============================================================

# -------------------- INPUT --------------------

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

if len(args) != 2:
    raise SystemExit(
        "Usage: blender -b -P blender_render_scenes.py -- script.json output_dir"
    )

script_path, OUT = args

# Convert both paths to absolute paths.
script_path = os.path.abspath(script_path)
OUT = os.path.abspath(OUT)

os.makedirs(OUT, exist_ok=True)

with open(script_path, "r", encoding="utf-8") as file:
    DATA = json.load(file)

FPS = 24
WIDTH = 540
HEIGHT = 960
SCENE_COUNT = 5

TARGET_DURATION = float(DATA.get("target_duration_seconds", 40))

if TARGET_DURATION <= 0:
    raise RuntimeError("target_duration_seconds must be greater than zero.")

SCENE_DURATION = TARGET_DURATION / SCENE_COUNT
END = max(96, int(math.ceil(SCENE_DURATION * FPS)))

# Keep all five clips the same length.
END = int(math.ceil(END / 2) * 2)

# -------------------- RANDOMNESS --------------------

def make_rng(topic, prompt, index):
    value = f"{topic}|{prompt}|{index}"
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    seed = int(digest[:8], 16)
    return random.Random(seed)


# -------------------- MATERIALS --------------------

def make_material(name, color, metallic=0.0, roughness=0.3,
                  emission=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True

    shader = material.node_tree.nodes.get("Principled BSDF")

    if shader:
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness

        if emission > 0:
            if "Emission Color" in shader.inputs:
                shader.inputs["Emission Color"].default_value = (*color, 1)
            elif "Emission" in shader.inputs:
                shader.inputs["Emission"].default_value = (*color, 1)

            if "Emission Strength" in shader.inputs:
                shader.inputs["Emission Strength"].default_value = emission

    return material


BLUE = make_material("Electric blue", (0.015, 0.12, 0.55), 0.55, 0.24, 0.2)
CYAN = make_material("Neon cyan", (0.015, 0.65, 0.9), 0.25, 0.2, 2.0)
DARK = make_material("Dark graphite", (0.012, 0.018, 0.035), 0.7, 0.28)
SILVER = make_material("Titanium silver", (0.48, 0.55, 0.65), 0.8, 0.22)
GREEN = make_material("Energy green", (0.025, 0.65, 0.22), 0.25, 0.25, 1.2)
GOLD = make_material("Warm gold", (0.95, 0.42, 0.045), 0.55, 0.24, 0.2)
WHITE = make_material("Soft white", (0.8, 0.88, 1.0), 0.15, 0.25)
PURPLE = make_material("Violet", (0.25, 0.045, 0.7), 0.45, 0.25, 0.8)
RED = make_material("Signal red", (0.8, 0.025, 0.035), 0.3, 0.25, 0.4)
EARTH = make_material("Planet blue", (0.015, 0.12, 0.48), 0.15, 0.55)
ORANGE = make_material("Orange", (1.0, 0.19, 0.015), 0.25, 0.25, 0.5)


# -------------------- BASIC OBJECT HELPERS --------------------

def assign(obj, material):
    obj.data.materials.append(material)
    return obj


def smooth(obj):
    if obj.type == "MESH":
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
    return obj


def add_bevel(obj, amount=0.05):
    if amount > 0:
        modifier = obj.modifiers.new("Rounded edges", "BEVEL")
        modifier.width = amount
        modifier.segments = 3
    return obj


def cube(name, location, scale, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    assign(obj, material)
    add_bevel(obj, bevel)
    return obj


def sphere(name, location, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=32,
        ring_count=20,
        location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    assign(obj, material)
    smooth(obj)
    return obj


def cylinder(name, location, radius, depth, material,
             rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48,
        radius=radius,
        depth=depth,
        location=location,
        rotation=rotation
    )
    obj = bpy.context.object
    obj.name = name
    assign(obj, material)
    add_bevel(obj, 0.025)
    smooth(obj)
    return obj


def torus(name, location, radius, thickness, material,
          rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48,
        minor_segments=12,
        major_radius=radius,
        minor_radius=thickness,
        location=location,
        rotation=rotation
    )
    obj = bpy.context.object
    obj.name = name
    assign(obj, material)
    smooth(obj)
    return obj


def cone(name, location, radius, depth, material):
    bpy.ops.mesh.primitive_cone_add(
        vertices=48,
        radius1=radius,
        radius2=0,
        depth=depth,
        location=location
    )
    obj = bpy.context.object
    obj.name = name
    assign(obj, material)
    add_bevel(obj, 0.02)
    smooth(obj)
    return obj


def animate_location(obj, start, finish, first=1, last=None):
    if last is None:
        last = END

    obj.location = start
    obj.keyframe_insert(data_path="location", frame=first)

    obj.location = finish
    obj.keyframe_insert(data_path="location", frame=last)


def animate_rotation(obj, axis="z", amount=math.tau):
    axis_index = {"x": 0, "y": 1, "z": 2}[axis]

    obj.rotation_euler[axis_index] = 0
    obj.keyframe_insert(data_path="rotation_euler", frame=1)

    obj.rotation_euler[axis_index] = amount
    obj.keyframe_insert(data_path="rotation_euler", frame=END)


def animate_scale(obj, start_scale, end_scale):
    obj.scale = start_scale
    obj.keyframe_insert(data_path="scale", frame=1)

    obj.scale = end_scale
    obj.keyframe_insert(data_path="scale", frame=END)


# -------------------- SCENE CLEANUP --------------------

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    # Remove unused meshes and materials between scenes.
    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.cameras,
        bpy.data.lights
    ):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


# -------------------- PROMPT UNDERSTANDING --------------------

KEYWORDS = {
    "robot": [
        "robot", "humanoid", "android", "robotic", "mechanical arm",
        "automation", "machine learning", "artificial intelligence",
        "artificial neural", "ai assistant"
    ],
    "space": [
        "space", "planet", "mars", "moon", "satellite", "rocket",
        "orbit", "astronaut", "galaxy", "universe", "telescope",
        "spacecraft", "space station"
    ],
    "battery": [
        "battery", "solid-state", "solid state", "energy storage",
        "lithium", "charging", "power cell", "electric vehicle",
        "electric car", "ev", "electric motor"
    ],
    "chip": [
        "chip", "processor", "semiconductor", "microchip",
        "quantum computer", "quantum computing", "data center",
        "computer", "gpu", "cpu", "neural processor"
    ],
    "phone": [
        "phone", "smartphone", "smart glasses", "wearable",
        "augmented reality", "virtual reality", "display",
        "foldable", "headset", "tablet"
    ],
    "drone": [
        "drone", "flying car", "air taxi", "autonomous aircraft",
        "electric aircraft", "uav", "robotic aircraft"
    ],
    "medical": [
        "medical", "health", "biotech", "biotechnology", "gene",
        "dna", "surgery", "medicine", "hospital", "prosthetic",
        "nanotechnology", "nanobot"
    ],
    "solar": [
        "solar", "wind turbine", "renewable", "clean energy",
        "hydrogen", "fusion energy", "power grid", "climate",
        "carbon capture"
    ],
    "network": [
        "internet", "5g", "6g", "network", "communication",
        "fiber optic", "wireless", "cloud computing", "cybersecurity",
        "data transmission"
    ],
    "science": [
        "molecule", "atom", "chemical", "material", "physics",
        "scientific", "experiment", "laboratory", "crystal",
        "magnetic", "superconductor"
    ]
}


def detect_kind(text):
    text = text.lower()

    scores = {}

    for kind, words in KEYWORDS.items():
        score = 0

        for word in words:
            if word in text:
                score += 1

        scores[kind] = score

    best = max(scores, key=scores.get)

    if scores[best] == 0:
        return "science"

    return best


# -------------------- CAMERA AND ENVIRONMENT --------------------

def add_area_light(name, location, energy, color, size):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.color = color
    light.data.shape = "DISK"
    light.data.size = size

    direction = Vector((0, 0, 1.5)) - light.location
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light


def setup_environment(index, rng, kind):
    scene = bpy.context.scene

    world = bpy.data.worlds.new(f"World_{index}") if not scene.world else scene.world
    scene.world = world
    world.use_nodes = True

    background = world.node_tree.nodes.get("Background")

    if kind in ("space", "drone"):
        background.inputs["Color"].default_value = (0.002, 0.004, 0.025, 1)
        background.inputs["Strength"].default_value = 0.12
    elif kind in ("medical", "science"):
        background.inputs["Color"].default_value = (0.012, 0.025, 0.05, 1)
        background.inputs["Strength"].default_value = 0.3
    else:
        background.inputs["Color"].default_value = (0.004, 0.009, 0.025, 1)
        background.inputs["Strength"].default_value = 0.22

    # Different environment floor colors.
    floor_material = DARK if index % 2 else BLUE

    cube(
        "Environment floor",
        (0, 0, -0.45),
        (200, 200, 0.4),
        floor_material,
        0.01
    )

    # A subtle circular platform, not used for every scene.
    if index in (1, 3, 5):
        cylinder(
            "Cinematic platform",
            (0, 0, -0.15),
            2.8,
            0.18,
            BLUE
        )
        torus(
            "Platform light strip",
            (0, 0, -0.045),
            2.55,
            0.025,
            CYAN
        )

    add_area_light(
        "Main cinematic light",
        (4, -5, 7),
        1250,
        (0.72, 0.84, 1.0),
        5
    )

    add_area_light(
        "Blue rim light",
        (-4, 1, 5),
        1050,
        (0.12, 0.35, 1.0),
        4
    )

    add_area_light(
        "Warm fill light",
        (2, 4, 4),
        850,
        (1.0, 0.42, 0.16),
        3
    )

    # Camera movement differs for every scene.
    camera_positions = [
        (6.5, -11, 5.0),
        (-6.0, -10, 4.0),
        (3.5, -10, 6.0),
        (7.5, -8.5, 3.7),
        (-4.5, -11, 5.5)
    ]

    camera_ends = [
        (5.0, -9.5, 4.5),
        (-4.0, -8.5, 4.8),
        (2.2, -8.0, 4.0),
        (5.5, -9.5, 5.2),
        (-2.5, -9.0, 4.2)
    ]

    bpy.ops.object.camera_add(location=camera_positions[index - 1])
    camera = bpy.context.object
    camera.name = "Cinematic moving camera"
    camera.data.lens = 48
    camera.data.sensor_fit = "VERTICAL"
    scene.camera = camera

    target = Vector((0, 0, 1.5))

    for frame, position in (
        (1, camera_positions[index - 1]),
        (END, camera_ends[index - 1])
    ):
        camera.location = position
        camera.rotation_euler = (
            target - camera.location
        ).to_track_quat("-Z", "Y").to_euler()

        camera.keyframe_insert(data_path="location", frame=frame)
        camera.keyframe_insert(data_path="rotation_euler", frame=frame)

    return camera


# -------------------- VISUAL BUILDERS --------------------

def build_robot(index, rng):
    if index % 3 == 1:
        # Humanoid robot.
        body = cube("Robot torso", (0, 0, 1.55), (1.05, 0.65, 1.2), SILVER, 0.16)
        head = sphere("Robot head", (0, 0, 2.55), (0.58, 0.5, 0.58), DARK)
        cube("Robot glowing visor", (0, -0.47, 2.58), (0.72, 0.045, 0.16), CYAN)

        for x in (-0.78, 0.78):
            arm = cube("Robot arm", (x, 0, 1.55), (0.25, 0.3, 0.9), SILVER)
            animate_rotation(arm, "y", 0.22 if x > 0 else -0.22)

            sphere("Robot shoulder", (x, 0, 1.95), (0.22, 0.22, 0.22), BLUE)

        for x in (-0.3, 0.3):
            leg = cube("Robot leg", (x, 0, 0.55), (0.28, 0.38, 0.85), DARK)
            animate_location(
                leg,
                (x, 0, 0.55),
                (x + (0.08 if x > 0 else -0.08), 0, 0.55)
            )

        animate_rotation(head, "z", 0.16)
        animate_location(body, (0, 0, 1.55), (0, 0, 1.7))

    elif index % 3 == 2:
        # Robotic hand.
        cylinder("Robot wrist", (0, 0, 0.8), 0.35, 0.65, SILVER)
        palm = cube("Mechanical palm", (0, 0, 1.35), (0.8, 0.35, 0.5), DARK)

        for n in range(5):
            x = -0.36 + n * 0.18
            finger = cube(
                "Mechanical finger",
                (x, -0.02, 1.85),
                (0.105, 0.14, 0.55),
                SILVER
            )
            animate_rotation(finger, "x", 0.22)

        animate_rotation(palm, "z", 0.12)

    else:
        # Robotic sensor and scanning system.
        sphere("Robot sensor housing", (0, 0, 1.5), (1.0, 0.6, 0.8), DARK)
        sphere("Optical sensor", (0, -0.52, 1.5), (0.34, 0.12, 0.34), CYAN)

        ring = torus(
            "Scanning ring",
            (0, -0.61, 1.5),
            0.65,
            0.035,
            GREEN,
            (math.pi / 2, 0, 0)
        )
        animate_rotation(ring, "z", math.tau)

        for n in range(8):
            particle = sphere(
                "Sensor data point",
                (math.cos(n) * 1.35, math.sin(n) * 1.1, 1.5 + n % 2),
                (0.06, 0.06, 0.06),
                CYAN
            )
            animate_location(
                particle,
                particle.location.copy(),
                (particle.location.x * 0.55, particle.location.y * 0.55, particle.location.z)
            )


def build_space(index, rng):
    if index % 3 == 1:
        # Rotating planet and orbit.
        planet = sphere("Detailed blue planet", (0, 0, 1.6), (1.55, 1.55, 1.55), EARTH)
        animate_rotation(planet, "z", 0.5)

        ring = torus(
            "Planet orbital ring",
            (0, 0, 1.6),
            2.05,
            0.025,
            CYAN,
            (1.1, 0.2, 0)
        )
        animate_rotation(ring, "z", 0.8)

        for n in range(18):
            star = sphere(
                "Distant star",
                (
                    rng.uniform(-4, 4),
                    rng.uniform(-1, 3),
                    rng.uniform(0.3, 5)
                ),
                (0.025, 0.025, 0.025),
                WHITE
            )

    elif index % 3 == 2:
        # Satellite with solar panels.
        core = cylinder(
            "Satellite main body",
            (0, 0, 1.6),
            0.38,
            0.9,
            GOLD,
            (0, math.pi / 2, 0)
        )
        animate_rotation(core, "x", 0.25)

        for x in (-1.4, 1.4):
            panel = cube(
                "Satellite solar panel",
                (x, 0, 1.6),
                (1.25, 0.08, 0.9),
                BLUE
            )
            animate_rotation(panel, "y", 0.15)

            for n in range(4):
                cube(
                    "Solar panel cell",
                    (x - 0.38 + n * 0.25, -0.05, 1.6),
                    (0.025, 0.025, 0.78),
                    CYAN,
                    0
                )

    else:
        # Rocket launch.
        rocket = cylinder("Rocket body", (0, 0, 1.4), 0.34, 2.0, WHITE)
        cone("Rocket nose", (0, 0, 2.65), 0.34, 0.55, RED)

        for x in (-0.32, 0.32):
            fin = cube("Rocket fin", (x, 0, 0.75), (0.16, 0.5, 0.65), RED)
            animate_rotation(fin, "y", 0.08)

        flame = cone("Rocket engine flame", (0, 0, 0.15), 0.22, 0.7, ORANGE)
        animate_location(flame, (0, 0, 0.15), (0, 0, -0.45))

        animate_location(rocket, (0, 0, 1.4), (0, 0, 2.0))


def build_battery(index, rng):
    if index % 3 == 1:
        # Large battery cell.
        cell = cylinder("Battery cell", (0, 0, 1.35), 0.78, 1.9, GREEN)
        cylinder("Battery top cap", (0, 0, 2.36), 0.68, 0.16, SILVER)

        for n in range(4):
            ring = torus(
                "Charging energy ring",
                (0, 0, 0.55 + n * 0.42),
                0.88,
                0.025,
                CYAN
            )
            animate_rotation(ring, "z", math.tau)

        animate_rotation(cell, "z", 0.18)

    elif index % 3 == 2:
        # Exploded battery modules.
        cube("Battery base", (0, 0, 0.45), (2.8, 1.2, 0.18), DARK)

        for n in range(7):
            x = -1.15 + n * 0.38
            module = cube(
                "Battery module",
                (x, 0, 1.0),
                (0.29, 0.82, 0.52),
                GREEN,
                0.05
            )
            animate_location(
                module,
                (x, 0, 1.0),
                (x, 0, 1.42 + (n % 2) * 0.12)
            )

    else:
        # Energy transfer visualization.
        for n in range(3):
            battery = cube(
                "Energy storage unit",
                (-1.2 + n * 1.2, 0, 1.1),
                (0.8, 0.65, 1.5),
                BLUE
            )

            cube(
                "Battery indicator",
                (-1.2 + n * 1.2, -0.34, 1.2),
                (0.48, 0.035, 0.85),
                GREEN
            )

        for n in range(12):
            particle = sphere(
                "Energy transfer particle",
                (-1.5 + (n % 6) * 0.6, -0.1, 2.0 + (n % 3) * 0.15),
                (0.07, 0.07, 0.07),
                CYAN
            )
            animate_location(
                particle,
                particle.location.copy(),
                (particle.location.x, -0.1, 0.6 + (n % 3) * 0.15)
            )


def build_chip(index, rng):
    if index % 3 == 1:
        # Large microprocessor.
        chip = cube("Microprocessor package", (0, 0, 1.4), (1.6, 0.35, 1.6), DARK, 0.12)
        cube("Processor core", (0, -0.2, 1.4), (0.85, 0.08, 0.85), GOLD)

        for n in range(8):
            x = -0.7 + n * 0.2
            for y in (-0.95, 0.95):
                pin = cube("Processor contact", (x, y, 1.4), (0.07, 0.12, 0.12), SILVER)
                animate_location(
                    pin,
                    pin.location.copy(),
                    (x, y, 1.4 + 0.08)
                )

        animate_rotation(chip, "z", 0.12)

    elif index % 3 == 2:
        # Circuit board.
        cube("Circuit board", (0, 0, 0.8), (3.0, 0.15, 2.4), GREEN)

        for n in range(7):
            x = -1.2 + n * 0.4
            trace = cube(
                "Circuit pathway",
                (x, -0.1, 1.2),
                (0.045, 0.035, 1.3),
                GOLD,
                0
            )
            animate_location(
                trace,
                trace.location.copy(),
                (x, -0.1, 1.45)
            )

        for n in range(8):
            sphere(
                "Circuit signal",
                (rng.uniform(-1.2, 1.2), -0.18, rng.uniform(0.2, 2.0)),
                (0.07, 0.07, 0.07),
                CYAN
            )

    else:
        # Quantum / neural computing concept.
        core = sphere("Quantum processing core", (0, 0, 1.5), (0.55, 0.55, 0.55), PURPLE)

        for n in range(4):
            ring = torus(
                "Quantum orbit",
                (0, 0, 1.5),
                1.0 + n * 0.25,
                0.025,
                CYAN,
                (n * 0.45, n * 0.25, 0)
            )
            animate_rotation(ring, "z", math.tau)

        for n in range(12):
            node = sphere(
                "Quantum node",
                (
                    math.cos(n) * 1.5,
                    math.sin(n) * 1.5,
                    1.5 + math.sin(n * 2) * 0.5
                ),
                (0.08, 0.08, 0.08),
                GOLD
            )
            animate_location(
                node,
                node.location.copy(),
                (node.location.x * 0.75, node.location.y * 0.75, node.location.z)
            )


def build_phone(index, rng):
    if index % 3 == 1:
        # Smartphone.
        phone = cube("Smartphone body", (0, 0, 1.4), (1.45, 0.18, 2.65), DARK, 0.16)
        cube("Phone glass display", (0, -0.105, 1.4), (1.31, 0.025, 2.48), BLUE, 0.08)
        sphere("Interface light", (0, -0.19, 2.0), (0.38, 0.06, 0.38), CYAN)
        animate_rotation(phone, "z", 0.12)

    elif index % 3 == 2:
        # Smart glasses.
        for x in (-0.65, 0.65):
            cube("Smart glasses lens", (x, 0, 1.65), (0.95, 0.12, 0.65), BLUE, 0.16)
            torus(
                "Lens frame",
                (x, -0.08, 1.65),
                0.42,
                0.035,
                CYAN,
                (math.pi / 2, 0, 0)
            )

        cube("Glasses bridge", (0, 0, 1.65), (0.35, 0.12, 0.12), SILVER)
        arm = cube("Glasses side arm", (0, 0.45, 1.65), (1.8, 0.09, 0.1), DARK)
        animate_rotation(arm, "z", 0.08)

    else:
        # Floating digital interface.
        for n in range(3):
            panel = cube(
                "Floating digital panel",
                (-0.95 + n * 0.95, 0, 1.7 + (n % 2) * 0.35),
                (0.72, 0.06, 1.15),
                PURPLE if n == 1 else BLUE,
                0.07
            )
            animate_location(
                panel,
                panel.location.copy(),
                (panel.location.x, 0, panel.location.z + 0.18)
            )

        for n in range(10):
            sphere(
                "Interface data particle",
                (rng.uniform(-1.5, 1.5), -0.2, rng.uniform(0.5, 2.8)),
                (0.045, 0.045, 0.045),
                CYAN
            )


def build_drone(index, rng):
    # Quad-rotor drone with rotating propellers.
    body = cube("Drone central body", (0, 0, 1.8), (1.1, 0.45, 0.32), DARK, 0.12)
    sphere("Drone camera", (0, -0.28, 1.65), (0.22, 0.12, 0.18), CYAN)

    for x in (-1, 1):
        for y in (-0.75, 0.75):
            arm = cube("Drone arm", (x * 0.65, y * 0.55, 1.8), (0.95, 0.1, 0.1), SILVER)
            cylinder("Drone motor", (x * 1.1, y * 0.9, 1.8), 0.15, 0.18, GOLD)

            propeller = cube(
                "Spinning propeller",
                (x * 1.1, y * 0.9, 1.92),
                (0.9, 0.07, 0.025),
                CYAN,
                0.01
            )
            animate_rotation(propeller, "z", math.tau * 8)

    animate_location(body, (0, 0, 1.8), (0.15, 0, 2.15))


def build_medical(index, rng):
    if index % 3 == 1:
        # DNA double helix.
        for n in range(28):
            z = 0.3 + n * 0.09
            angle = n * 0.42

            x1 = math.cos(angle) * 0.7
            y1 = math.sin(angle) * 0.7
            x2 = math.cos(angle + math.pi) * 0.7
            y2 = math.sin(angle + math.pi) * 0.7

            sphere("DNA strand A", (x1, y1, z), (0.09, 0.09, 0.09), CYAN)
            sphere("DNA strand B", (x2, y2, z), (0.09, 0.09, 0.09), PURPLE)

            if n % 3 == 0:
                bridge = cube(
                    "DNA connecting rung",
                    ((x1 + x2) / 2, (y1 + y2) / 2, z),
                    (1.25, 0.045, 0.045),
                    GOLD,
                    0
                )
                bridge.rotation_euler[2] = angle

    elif index % 3 == 2:
        # Medical capsule / molecular model.
        capsule = cylinder("Medical capsule", (0, 0, 1.3), 0.48, 1.5, WHITE)
        cylinder("Capsule color half", (0, 0, 1.68), 0.485, 0.75, RED)
        animate_rotation(capsule, "z", 0.3)

        for n in range(12):
            sphere(
                "Molecular particle",
                (
                    math.cos(n) * 1.2,
                    math.sin(n) * 1.2,
                    1.3 + (n % 3) * 0.25
                ),
                (0.08, 0.08, 0.08),
                GREEN
            )

    else:
        # Robotic surgical arm.
        base = cylinder("Surgical robot base", (0, 0, 0.5), 0.7, 0.3, DARK)
        arm1 = cylinder("Surgical arm segment", (0, 0, 1.15), 0.18, 1.1, SILVER)
        arm2 = cylinder("Surgical instrument", (0.5, 0, 1.8), 0.12, 0.85, CYAN)

        animate_rotation(arm1, "y", 0.2)
        animate_rotation(arm2, "x", 0.15)

        sphere("Surgical tool tip", (0.5, -0.02, 2.25), (0.15, 0.15, 0.15), GOLD)


def build_solar(index, rng):
    if index % 3 == 1:
        # Solar panel array.
        for x in (-1.1, 0, 1.1):
            panel = cube("Solar panel", (x, 0, 1.1), (0.95, 0.08, 1.65), BLUE)
            animate_rotation(panel, "y", 0.12)

            for n in range(5):
                cube(
                    "Solar cell line",
                    (x - 0.36 + n * 0.18, -0.05, 1.1),
                    (0.025, 0.025, 1.45),
                    CYAN,
                    0
                )

    elif index % 3 == 2:
        # Wind turbine.
        tower = cylinder("Wind turbine tower", (0, 0, 1.4), 0.13, 2.7, SILVER)
        hub = sphere("Wind turbine hub", (0, 0, 2.8), (0.25, 0.25, 0.25), WHITE)

        for n in range(3):
            angle = n * math.tau / 3
            blade = cube(
                "Wind turbine blade",
                (math.cos(angle) * 0.85, 0, 2.8 + math.sin(angle) * 0.85),
                (0.12, 0.09, 1.4),
                WHITE
            )
            blade.rotation_euler[1] = -angle
            animate_rotation(blade, "y", 0.18)

    else:
        # Hydrogen / clean energy storage.
        for x in (-0.8, 0.8):
            cylinder("Hydrogen storage tank", (x, 0, 1.35), 0.48, 1.9, SILVER)
            torus("Tank indicator ring", (x, 0, 1.35), 0.5, 0.025, CYAN)

        for n in range(10):
            particle = sphere(
                "Energy particle",
                (rng.uniform(-1.4, 1.4), -0.3, rng.uniform(0.4, 2.7)),
                (0.06, 0.06, 0.06),
                GREEN
            )
            animate_location(
                particle,
                particle.location.copy(),
                (particle.location.x * 0.6, particle.location.y, particle.location.z + 0.3)
            )


def build_network(index, rng):
    # Glowing connected network nodes.
    nodes = []

    for n in range(12):
        angle = n * math.tau / 12
        position = (
            math.cos(angle) * 1.45,
            math.sin(angle) * 0.8,
            1.5 + math.sin(angle * 2) * 0.55
        )

        node = sphere("Network node", position, (0.13, 0.13, 0.13), CYAN)
        nodes.append(position)

        animate_location(
            node,
            position,
            (position[0] * 0.85, position[1] * 0.85, position[2] + 0.12)
        )

    for n in range(len(nodes)):
        start = nodes[n]
        finish = nodes[(n + 1) % len(nodes)]

        middle = (
            (start[0] + finish[0]) / 2,
            (start[1] + finish[1]) / 2,
            (start[2] + finish[2]) / 2
        )

        direction = Vector(finish) - Vector(start)
        length = direction.length

        link = cylinder(
            "Data connection",
            middle,
            0.025,
            length,
            BLUE
        )
        link.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()

    core = sphere("Network central hub", (0, 0, 1.5), (0.45, 0.45, 0.45), PURPLE)
    animate_rotation(core, "z", math.tau)


def build_science(index, rng):
    if index % 3 == 1:
        # Atomic structure.
        sphere("Atomic nucleus", (0, 0, 1.5), (0.4, 0.4, 0.4), GOLD)

        for angle in (0, math.pi / 3, -math.pi / 3):
            ring = torus(
                "Electron orbit",
                (0, 0, 1.5),
                1.1,
                0.025,
                CYAN,
                (angle, 0.35, 0)
            )
            animate_rotation(ring, "z", math.tau)

    elif index % 3 == 2:
        # Molecular structure.
        positions = []

        for n in range(8):
            angle = n * math.tau / 8
            position = (
                math.cos(angle) * 1.0,
                math.sin(angle) * 0.8,
                1.5 + math.sin(angle * 2) * 0.3
            )
            positions.append(position)
            sphere("Molecule atom", position, (0.2, 0.2, 0.2), GREEN)

        for n in range(len(positions)):
            start = Vector(positions[n])
            finish = Vector(positions[(n + 1) % len(positions)])
            direction = finish - start

            bond = cylinder(
                "Molecular bond",
                (start + finish) / 2,
                0.045,
                direction.length,
                SILVER
            )
            bond.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()

    else:
        # Scientific experiment chamber.
        cube("Experiment platform", (0, 0, 0.45), (2.5, 1.6, 0.35), DARK)
        orb = sphere("Experiment energy sphere", (0, 0, 1.65), (0.78, 0.78, 0.78), PURPLE)

        for n in range(3):
            ring = torus(
                "Experiment energy field",
                (0, 0, 1.65),
                1.15 + n * 0.2,
                0.025,
                CYAN,
                (n * 0.45, 0.2, 0)
            )
            animate_rotation(ring, "z", math.tau)

        animate_scale(orb, (0.75, 0.75, 0.75), (0.9, 0.9, 0.9))


# -------------------- BUILD DISPATCH --------------------

BUILDERS = {
    "robot": build_robot,
    "space": build_space,
    "battery": build_battery,
    "chip": build_chip,
    "phone": build_phone,
    "drone": build_drone,
    "medical": build_medical,
    "solar": build_solar,
    "network": build_network,
    "science": build_science
}


def build_scene_visual(index, topic, scene_data):
    prompt = str(scene_data.get("visual_prompt", ""))
    combined_text = f"{topic} {prompt}"

    kind = detect_kind(combined_text)
    rng = make_rng(topic, prompt, index)

    print(
        f"Scene {index}: detected visual type = {kind}",
        flush=True
    )
    print(
        f"Visual prompt: {prompt[:250]}",
        flush=True
    )

    setup_environment(index, rng, kind)

    BUILDERS[kind](index, rng)


# -------------------- ANIMATION SMOOTHING --------------------

def smooth_animation():
    for obj in bpy.context.scene.objects:
        animation_data = obj.animation_data

        if not animation_data:
            continue

        action = animation_data.action

        if not action:
            continue

        # Blender 5.x compatibility.
        if hasattr(action, "fcurves"):
            for curve in action.fcurves:
                for point in curve.keyframe_points:
                    point.interpolation = "BEZIER"


# -------------------- RENDER SETTINGS --------------------

def configure_render(scene):
    available_engines = (
        scene.render.bl_rna.properties["engine"].enum_items.keys()
    )

    if "BLENDER_EEVEE_NEXT" in available_engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in available_engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        raise RuntimeError("No supported EEVEE render engine found.")

    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 70

    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = END

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2

    scene.render.use_file_extension = True
    scene.render.film_transparent = False

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1

    # Keep render settings compatible across Blender versions.
    if hasattr(scene, "eevee"):
        eevee = scene.eevee

        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = 8

        if hasattr(eevee, "taa_samples"):
            eevee.taa_samples = 8

        if hasattr(eevee, "use_gtao"):
            eevee.use_gtao = True

        if hasattr(eevee, "gtao_distance"):
            eevee.gtao_distance = 3

        if hasattr(eevee, "gtao_factor"):
            eevee.gtao_factor = 1.25


# -------------------- FFMPEG ENCODING --------------------

def encode_scene(index, prefix, frame_count):
    output_mp4 = os.path.join(OUT, f"scene_{index:02}.mp4")

    command = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-framerate",
        str(FPS),
        "-start_number",
        "1",
        "-i",
        prefix + "%04d.png",
        "-frames:v",
        str(frame_count),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "ultrafast",
        "-crf",
        "21",
        "-movflags",
        "+faststart",
        output_mp4
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"FFmpeg failed for scene {index}:\n{result.stderr[-2500:]}"
        )

    if not os.path.exists(output_mp4):
        raise RuntimeError(f"FFmpeg did not create {output_mp4}")

    if os.path.getsize(output_mp4) < 10000:
        raise RuntimeError(f"Scene {index} video file is unexpectedly small.")

    return output_mp4


# -------------------- RENDER ONE SCENE --------------------

def render_one(index, scene_data, topic):
    clear_scene()

    build_scene_visual(index, topic, scene_data)

    scene = bpy.context.scene
    configure_render(scene)

    scene.frame_set(1)
    smooth_animation()

    prefix = os.path.join(
        OUT,
        f"scene_{index:02}_frame_"
    )

    scene.render.filepath = prefix

    frames = sorted(glob.glob(prefix + "*.png"))

    if len(frames) == END:
        print(
            f"Scene {index}: reusing {len(frames)} existing frames.",
            flush=True
        )
    else:
        for old_file in frames:
            os.remove(old_file)

        old_mp4 = os.path.join(OUT, f"scene_{index:02}.mp4")

        if os.path.exists(old_mp4):
            os.remove(old_mp4)

        print(
            f"Rendering scene {index}/5: {END} frames at {FPS} FPS",
            flush=True
        )

        bpy.ops.render.render(animation=True)

        frames = sorted(glob.glob(prefix + "*.png"))

        if len(frames) != END:
            raise RuntimeError(
                f"Scene {index}: expected {END} frames, found {len(frames)}"
            )

    print(
        f"Encoding scene {index}/5...",
        flush=True
    )

    output_mp4 = encode_scene(index, prefix, END)

    # Remove temporary PNG files after successful encoding.
    for frame in frames:
        try:
            os.remove(frame)
        except OSError:
            pass

    print(
        f"SCENE_{index:02}_COMPLETE: {output_mp4}",
        flush=True
    )


# -------------------- MAIN --------------------

def main():
    topic_value = DATA.get("topic", "")

    if isinstance(topic_value, dict):
        topic = str(topic_value.get("topic", ""))
    else:
        topic = str(topic_value)

    scenes = DATA.get("scenes", [])

    if len(scenes) != SCENE_COUNT:
        raise RuntimeError(
            f"Expected exactly {SCENE_COUNT} scenes, received {len(scenes)}."
        )

    for index, scene_data in enumerate(scenes, start=1):
        if not isinstance(scene_data, dict):
            raise RuntimeError(f"Scene {index} must be a JSON object.")

        if not str(scene_data.get("visual_prompt", "")).strip():
            raise RuntimeError(
                f"Scene {index} is missing its visual_prompt."
            )

    print("=" * 55, flush=True)
    print("FUTURE TECH VISION - BLENDER RENDERER", flush=True)
    print(f"Topic: {topic}", flush=True)
    print(f"Total duration: {TARGET_DURATION:.2f} seconds", flush=True)
    print(f"Each scene: {END / FPS:.2f} seconds", flush=True)
    print(f"Frames per scene: {END}", flush=True)
    print("=" * 55, flush=True)

    for index, scene_data in enumerate(scenes, start=1):
        print(
            f"\n========== SCENE {index}/5 ==========",
            flush=True
        )

        render_one(index, scene_data, topic)

    print("\nALL FIVE SCENES RENDERED SUCCESSFULLY.", flush=True)
    print("BLENDER_SCENES_COMPLETE", flush=True)


if __name__ == "__main__":
    main()
