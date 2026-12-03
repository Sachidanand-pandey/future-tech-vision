extends RefCounted

# Procedural 3D Technology Scene Builder for Future Tech Vision (Godot 4.7+)
# Ports all 10 technology categories and variants from blender_render_scenes.py.


static func b2g(bx: float, by: float, bz: float) -> Vector3:
	# Convert Blender coordinates (X right, Y depth, Z up) to Godot (X right, Y up, -Z depth).
	return Vector3(bx, bz, -by)


static func b2g_v(v: Vector3) -> Vector3:
	return Vector3(v.x, v.z, -v.y)


static func b2g_size(sx: float, sy: float, sz: float) -> Vector3:
	return Vector3(sx, sz, sy)


static func make_material(
		r: float,
		g: float,
		b: float,
		metallic: float = 0.0,
		roughness: float = 0.3,
		emission: float = 0.0
) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	var srgb := Color(r, g, b, 1.0).linear_to_srgb()
	mat.albedo_color = srgb
	mat.metallic = metallic
	mat.roughness = roughness
	if emission > 0.0:
		mat.emission_enabled = true
		mat.emission = srgb
		mat.emission_energy_multiplier = emission
	return mat


static func create_palette() -> Dictionary:
	return {
		"BLUE": make_material(0.015, 0.12, 0.55, 0.55, 0.24, 0.2),
		"CYAN": make_material(0.015, 0.65, 0.90, 0.25, 0.20, 2.0),
		"DARK": make_material(0.012, 0.018, 0.035, 0.70, 0.28, 0.0),
		"SILVER": make_material(0.48, 0.55, 0.65, 0.80, 0.22, 0.0),
		"GREEN": make_material(0.025, 0.65, 0.22, 0.25, 0.25, 1.2),
		"GOLD": make_material(0.95, 0.42, 0.045, 0.55, 0.24, 0.2),
		"WHITE": make_material(0.80, 0.88, 1.00, 0.15, 0.25, 0.0),
		"PURPLE": make_material(0.25, 0.045, 0.70, 0.45, 0.25, 0.8),
		"RED": make_material(0.80, 0.025, 0.035, 0.30, 0.25, 0.4),
		"EARTH": make_material(0.015, 0.12, 0.48, 0.15, 0.55, 0.0),
		"ORANGE": make_material(1.00, 0.19, 0.015, 0.25, 0.25, 0.5),
	}


static func _has_keyword(lower: String, word: String) -> bool:
	if word.length() <= 3:
		var rx := RegEx.new()
		rx.compile("\\b" + word + "\\b")
		return rx.search(lower) != null
	return lower.contains(word)


static func detect_kind(text: String) -> String:
	var lower := text.to_lower()
	var keywords := {
		"robot": [
			"robot", "humanoid", "android", "robotic", "mechanical arm",
			"automation", "machine learning", "artificial intelligence",
			"artificial neural", "ai assistant", "origami", "swarm",
		],
		"space": [
			"space", "planet", "mars", "moon", "lunar", "satellite", "rocket",
			"orbit", "orbital", "astronaut", "galaxy", "universe", "telescope",
			"spacecraft", "space station", "thruster",
		],
		"battery": [
			"battery", "solid-state", "solid state", "energy storage",
			"lithium", "charging", "power cell", "electric vehicle",
			"electric car", "ev", "electric motor", "supercapacitor",
		],
		"chip": [
			"chip", "processor", "semiconductor", "microchip", "photonic",
			"quantum computer", "quantum computing", "data center",
			"computer", "gpu", "cpu", "neural processor", "neuromorphic",
		],
		"phone": [
			"phone", "smartphone", "smart glasses", "wearable",
			"augmented reality", "virtual reality", "display",
			"foldable", "headset", "tablet", "contact lens",
		],
		"drone": [
			"drone", "flying car", "air taxi", "autonomous aircraft",
			"electric aircraft", "uav", "robotic aircraft", "aviation",
		],
		"medical": [
			"medical", "health", "biotech", "biotechnology", "gene",
			"dna", "surgery", "medicine", "hospital", "prosthetic",
			"nanotechnology", "nanobot", "bioprinting", "bionic", "biosensor",
		],
		"solar": [
			"solar", "wind turbine", "renewable", "clean energy",
			"hydrogen", "fusion energy", "power grid", "climate",
			"carbon capture", "photosynthesis", "piezoelectric", "radiative",
		],
		"network": [
			"internet", "5g", "6g", "network", "communication",
			"fiber optic", "wireless", "cloud computing", "cybersecurity",
			"data transmission", "laser", "quantum network",
		],
		"science": [
			"molecule", "atom", "chemical", "material", "metamaterial",
			"physics", "scientific", "experiment", "laboratory", "crystal",
			"magnetic", "superconductor", "graphene", "aerogel", "acoustic",
		],
	}

	var best_kind := "science"
	var best_score := 0
	for kind in keywords.keys():
		var score := 0
		for word in keywords[kind]:
			if _has_keyword(lower, word):
				score += 1
		if score > best_score:
			best_score = score
			best_kind = kind
	return best_kind


static func make_rng(topic: String, prompt: String, index: int) -> RandomNumberGenerator:
	var rng := RandomNumberGenerator.new()
	var combined := "%s|%s|%d" % [topic, prompt, index]
	rng.seed = int(combined.hash())
	return rng


static func add_cube(
		parent: Node3D,
		node_name: String,
		bloc: Vector3,
		bscale: Vector3,
		mat: Material
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var mesh := BoxMesh.new()
	mesh.size = b2g_size(bscale.x, bscale.y, bscale.z)
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = b2g_v(bloc)
	parent.add_child(mi)
	return mi


static func add_sphere(
		parent: Node3D,
		node_name: String,
		bloc: Vector3,
		bscale: Vector3,
		mat: Material
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var mesh := SphereMesh.new()
	mesh.radius = 1.0
	mesh.height = 2.0
	mesh.radial_segments = 24
	mesh.rings = 14
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = b2g_v(bloc)
	mi.scale = b2g_size(bscale.x, bscale.y, bscale.z)
	parent.add_child(mi)
	return mi


static func add_cylinder(
		parent: Node3D,
		node_name: String,
		bloc: Vector3,
		radius: float,
		depth: float,
		mat: Material,
		brot: Vector3 = Vector3.ZERO
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = depth
	mesh.radial_segments = 32
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = b2g_v(bloc)
	mi.rotation = Vector3(brot.x, brot.z, -brot.y)
	parent.add_child(mi)
	return mi


static func add_torus(
		parent: Node3D,
		node_name: String,
		bloc: Vector3,
		radius: float,
		thickness: float,
		mat: Material,
		brot: Vector3 = Vector3.ZERO
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var mesh := TorusMesh.new()
	mesh.inner_radius = maxf(0.005, radius - thickness)
	mesh.outer_radius = radius + thickness
	mesh.rings = 36
	mesh.ring_segments = 12
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = b2g_v(bloc)
	mi.rotation = Vector3(brot.x, brot.z, -brot.y)
	parent.add_child(mi)
	return mi


static func add_cone(
		parent: Node3D,
		node_name: String,
		bloc: Vector3,
		radius: float,
		depth: float,
		mat: Material
) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.0
	mesh.bottom_radius = radius
	mesh.height = depth
	mesh.radial_segments = 32
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = b2g_v(bloc)
	parent.add_child(mi)
	return mi


static func add_link_cylinder(
		parent: Node3D,
		node_name: String,
		b_start: Vector3,
		b_finish: Vector3,
		radius: float,
		mat: Material
) -> MeshInstance3D:
	var g_start := b2g_v(b_start)
	var g_finish := b2g_v(b_finish)
	var dir := g_finish - g_start
	var length := dir.length()
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = maxf(0.001, length)
	mesh.radial_segments = 16
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = (g_start + g_finish) * 0.5
	if length > 0.0001:
		var unit := dir / length
		if unit.dot(Vector3.UP) < -0.9999:
			mi.basis = Basis(Vector3.RIGHT, PI)
		else:
			mi.basis = Basis(Quaternion(Vector3.UP, unit))
	parent.add_child(mi)
	return mi


static func anim_loc(anims: Array, node: Node3D, b_start: Vector3, b_finish: Vector3) -> void:
	anims.append({
		"type": "loc",
		"node": node,
		"from": b2g_v(b_start),
		"to": b2g_v(b_finish),
	})


static func anim_rot(anims: Array, node: Node3D, b_axis: String, amount: float) -> void:
	var g_axis := "y"
	var g_amount := amount
	if b_axis == "x":
		g_axis = "x"
	elif b_axis == "y":
		g_axis = "z"
		g_amount = -amount
	anims.append({
		"type": "rot",
		"node": node,
		"axis": g_axis,
		"base": node.rotation,
		"amount": g_amount,
	})


static func anim_scale(anims: Array, node: Node3D, b_start: Vector3, b_end: Vector3) -> void:
	anims.append({
		"type": "scale",
		"node": node,
		"from": b2g_size(b_start.x, b_start.y, b_start.z),
		"to": b2g_size(b_end.x, b_end.y, b_end.z),
	})


static func _add_omni_light(
		parent: Node3D,
		light_name: String,
		bloc: Vector3,
		energy: float,
		color: Color
) -> void:
	var light := OmniLight3D.new()
	light.name = light_name
	light.position = b2g_v(bloc)
	light.light_energy = energy
	light.light_color = color
	light.omni_range = 28.0
	light.omni_attenuation = 0.8
	parent.add_child(light)


static func _setup_environment(parent: Node3D, index: int, kind: String, mats: Dictionary) -> Dictionary:
	var bg_col := Color(0.015, 0.032, 0.085)
	var ambient_energy := 0.72
	if kind == "space" or kind == "drone":
		bg_col = Color(0.008, 0.016, 0.068)
		ambient_energy = 0.58
	elif kind == "medical" or kind == "science":
		bg_col = Color(0.025, 0.055, 0.115)
		ambient_energy = 0.85

	var world_env := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = bg_col
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = bg_col.lightened(0.35)
	env.ambient_light_energy = ambient_energy
	world_env.environment = env
	parent.add_child(world_env)

	var sun := DirectionalLight3D.new()
	sun.name = "KeySunLight"
	var sun_pos := b2g(4.0, -5.0, 7.0)
	sun.transform = Transform3D(Basis.looking_at(b2g(0.0, 0.0, 1.5) - sun_pos, Vector3.UP), sun_pos)
	sun.light_color = Color(0.84, 0.90, 1.0)
	sun.light_energy = 1.25
	sun.shadow_enabled = true
	parent.add_child(sun)

	_add_omni_light(parent, "MainCinematicLight", Vector3(4.0, -5.0, 7.0), 4.2, Color(0.72, 0.84, 1.0))
	_add_omni_light(parent, "BlueRimLight", Vector3(-4.0, 1.0, 5.0), 3.4, Color(0.18, 0.42, 1.0))
	_add_omni_light(parent, "WarmFillLight", Vector3(2.0, 4.0, 4.0), 2.8, Color(1.0, 0.45, 0.18))

	var floor_mat: Material = mats["DARK"] if index % 2 == 1 else mats["BLUE"]
	add_cube(parent, "EnvironmentFloor", Vector3(0.0, 0.0, -0.45), Vector3(200.0, 200.0, 0.4), floor_mat)

	if index in [1, 3, 5]:
		add_cylinder(parent, "CinematicPlatform", Vector3(0.0, 0.0, -0.15), 2.8, 0.18, mats["BLUE"])
		add_torus(parent, "PlatformLightStrip", Vector3(0.0, 0.0, -0.045), 2.55, 0.025, mats["CYAN"])

	var cam_starts := [
		Vector3(6.5, -11.0, 5.0),
		Vector3(-6.0, -10.0, 4.0),
		Vector3(3.5, -10.0, 6.0),
		Vector3(7.5, -8.5, 3.7),
		Vector3(-4.5, -11.0, 5.5),
	]
	var cam_ends := [
		Vector3(5.0, -9.5, 4.5),
		Vector3(-4.0, -8.5, 4.8),
		Vector3(2.2, -8.0, 4.0),
		Vector3(5.5, -9.5, 5.2),
		Vector3(-2.5, -9.0, 4.2),
	]

	return {
		"cam_from": b2g_v(cam_starts[index - 1]),
		"cam_to": b2g_v(cam_ends[index - 1]),
		"target": b2g(0.0, 0.0, 1.5),
	}


static func _build_robot(parent: Node3D, index: int, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		var body := add_cube(parent, "RobotTorso", Vector3(0.0, 0.0, 1.55), Vector3(1.05, 0.65, 1.2), mats["SILVER"])
		var head := add_sphere(parent, "RobotHead", Vector3(0.0, 0.0, 2.55), Vector3(0.58, 0.5, 0.58), mats["DARK"])
		add_cube(parent, "RobotVisor", Vector3(0.0, -0.47, 2.58), Vector3(0.72, 0.045, 0.16), mats["CYAN"])

		for x in [-0.78, 0.78]:
			var arm := add_cube(parent, "RobotArm", Vector3(x, 0.0, 1.55), Vector3(0.25, 0.3, 0.9), mats["SILVER"])
			anim_rot(anims, arm, "y", 0.22 if x > 0.0 else -0.22)
			add_sphere(parent, "RobotShoulder", Vector3(x, 0.0, 1.95), Vector3(0.22, 0.22, 0.22), mats["BLUE"])

		for x in [-0.3, 0.3]:
			var leg := add_cube(parent, "RobotLeg", Vector3(x, 0.0, 0.55), Vector3(0.28, 0.38, 0.85), mats["DARK"])
			anim_loc(anims, leg, Vector3(x, 0.0, 0.55), Vector3(x + (0.08 if x > 0.0 else -0.08), 0.0, 0.55))

		anim_rot(anims, head, "z", 0.16)
		anim_loc(anims, body, Vector3(0.0, 0.0, 1.55), Vector3(0.0, 0.0, 1.7))

	elif index % 3 == 2:
		add_cylinder(parent, "RobotWrist", Vector3(0.0, 0.0, 0.8), 0.35, 0.65, mats["SILVER"])
		var palm := add_cube(parent, "MechanicalPalm", Vector3(0.0, 0.0, 1.35), Vector3(0.8, 0.35, 0.5), mats["DARK"])
		for n in range(5):
			var x := -0.36 + float(n) * 0.18
			var finger := add_cube(parent, "MechanicalFinger", Vector3(x, -0.02, 1.85), Vector3(0.105, 0.14, 0.55), mats["SILVER"])
			anim_rot(anims, finger, "x", 0.22)
		anim_rot(anims, palm, "z", 0.12)

	else:
		add_sphere(parent, "RobotSensorHousing", Vector3(0.0, 0.0, 1.5), Vector3(1.0, 0.6, 0.8), mats["DARK"])
		add_sphere(parent, "OpticalSensor", Vector3(0.0, -0.52, 1.5), Vector3(0.34, 0.12, 0.34), mats["CYAN"])
		var ring := add_torus(parent, "ScanningRing", Vector3(0.0, -0.61, 1.5), 0.65, 0.035, mats["GREEN"], Vector3(PI * 0.5, 0.0, 0.0))
		anim_rot(anims, ring, "z", TAU)

		for n in range(8):
			var bp := Vector3(cos(float(n)) * 1.35, sin(float(n)) * 1.1, 1.5 + float(n % 2))
			var particle := add_sphere(parent, "SensorDataPoint", bp, Vector3(0.06, 0.06, 0.06), mats["CYAN"])
			anim_loc(anims, particle, bp, Vector3(bp.x * 0.55, bp.y * 0.55, bp.z))


static func _build_space(parent: Node3D, index: int, rng: RandomNumberGenerator, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		var planet := add_sphere(parent, "BluePlanet", Vector3(0.0, 0.0, 1.6), Vector3(1.55, 1.55, 1.55), mats["EARTH"])
		anim_rot(anims, planet, "z", 0.5)
		var ring := add_torus(parent, "PlanetOrbitalRing", Vector3(0.0, 0.0, 1.6), 2.05, 0.025, mats["CYAN"], Vector3(1.1, 0.2, 0.0))
		anim_rot(anims, ring, "z", 0.8)
		for n in range(18):
			var pos := Vector3(rng.randf_range(-4.0, 4.0), rng.randf_range(-1.0, 3.0), rng.randf_range(0.3, 5.0))
			add_sphere(parent, "DistantStar", pos, Vector3(0.025, 0.025, 0.025), mats["WHITE"])

	elif index % 3 == 2:
		var core := add_cylinder(parent, "SatelliteBody", Vector3(0.0, 0.0, 1.6), 0.38, 0.9, mats["GOLD"], Vector3(0.0, PI * 0.5, 0.0))
		anim_rot(anims, core, "x", 0.25)
		for x in [-1.4, 1.4]:
			var panel := add_cube(parent, "SatelliteSolarPanel", Vector3(x, 0.0, 1.6), Vector3(1.25, 0.08, 0.9), mats["BLUE"])
			anim_rot(anims, panel, "y", 0.15)
			for n in range(4):
				add_cube(parent, "SolarPanelCell", Vector3(x - 0.38 + float(n) * 0.25, -0.05, 1.6), Vector3(0.025, 0.025, 0.78), mats["CYAN"])

	else:
		var rocket := add_cylinder(parent, "RocketBody", Vector3(0.0, 0.0, 1.4), 0.34, 2.0, mats["WHITE"])
		add_cone(parent, "RocketNose", Vector3(0.0, 0.0, 2.65), 0.34, 0.55, mats["RED"])
		for x in [-0.32, 0.32]:
			var fin := add_cube(parent, "RocketFin", Vector3(x, 0.0, 0.75), Vector3(0.16, 0.5, 0.65), mats["RED"])
			anim_rot(anims, fin, "y", 0.08)
		var flame := add_cone(parent, "RocketFlame", Vector3(0.0, 0.0, 0.15), 0.22, 0.7, mats["ORANGE"])
		anim_loc(anims, flame, Vector3(0.0, 0.0, 0.15), Vector3(0.0, 0.0, -0.45))
		anim_loc(anims, rocket, Vector3(0.0, 0.0, 1.4), Vector3(0.0, 0.0, 2.0))


static func _build_battery(parent: Node3D, index: int, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		var cell := add_cylinder(parent, "BatteryCell", Vector3(0.0, 0.0, 1.35), 0.78, 1.9, mats["GREEN"])
		add_cylinder(parent, "BatteryTopCap", Vector3(0.0, 0.0, 2.36), 0.68, 0.16, mats["SILVER"])
		for n in range(4):
			var ring := add_torus(parent, "ChargingRing", Vector3(0.0, 0.0, 0.55 + float(n) * 0.42), 0.88, 0.025, mats["CYAN"])
			anim_rot(anims, ring, "z", TAU)
		anim_rot(anims, cell, "z", 0.18)

	elif index % 3 == 2:
		add_cube(parent, "BatteryBase", Vector3(0.0, 0.0, 0.45), Vector3(2.8, 1.2, 0.18), mats["DARK"])
		for n in range(7):
			var x := -1.15 + float(n) * 0.38
			var mod := add_cube(parent, "BatteryModule", Vector3(x, 0.0, 1.0), Vector3(0.29, 0.82, 0.52), mats["GREEN"])
			anim_loc(anims, mod, Vector3(x, 0.0, 1.0), Vector3(x, 0.0, 1.42 + float(n % 2) * 0.12))

	else:
		for n in range(3):
			add_cube(parent, "EnergyStorageUnit", Vector3(-1.2 + float(n) * 1.2, 0.0, 1.1), Vector3(0.8, 0.65, 1.5), mats["BLUE"])
			add_cube(parent, "BatteryIndicator", Vector3(-1.2 + float(n) * 1.2, -0.34, 1.2), Vector3(0.48, 0.035, 0.85), mats["GREEN"])
		for n in range(12):
			var bp := Vector3(-1.5 + float(n % 6) * 0.6, -0.1, 2.0 + float(n % 3) * 0.15)
			var particle := add_sphere(parent, "EnergyParticle", bp, Vector3(0.07, 0.07, 0.07), mats["CYAN"])
			anim_loc(anims, particle, bp, Vector3(bp.x, -0.1, 0.6 + float(n % 3) * 0.15))


static func _build_chip(parent: Node3D, index: int, rng: RandomNumberGenerator, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		var chip := add_cube(parent, "Microprocessor", Vector3(0.0, 0.0, 1.4), Vector3(1.6, 0.35, 1.6), mats["DARK"])
		add_cube(parent, "ProcessorCore", Vector3(0.0, -0.2, 1.4), Vector3(0.85, 0.08, 0.85), mats["GOLD"])
		for n in range(8):
			var x := -0.7 + float(n) * 0.2
			for y in [-0.95, 0.95]:
				var bp := Vector3(x, y, 1.4)
				var pin := add_cube(parent, "ProcessorContact", bp, Vector3(0.07, 0.12, 0.12), mats["SILVER"])
				anim_loc(anims, pin, bp, Vector3(x, y, 1.48))
		anim_rot(anims, chip, "z", 0.12)

	elif index % 3 == 2:
		add_cube(parent, "CircuitBoard", Vector3(0.0, 0.0, 0.8), Vector3(3.0, 0.15, 2.4), mats["GREEN"])
		for n in range(7):
			var x := -1.2 + float(n) * 0.4
			var bp := Vector3(x, -0.1, 1.2)
			var trace := add_cube(parent, "CircuitPathway", bp, Vector3(0.045, 0.035, 1.3), mats["GOLD"])
			anim_loc(anims, trace, bp, Vector3(x, -0.1, 1.45))
		for n in range(8):
			add_sphere(parent, "CircuitSignal", Vector3(rng.randf_range(-1.2, 1.2), -0.18, rng.randf_range(0.2, 2.0)), Vector3(0.07, 0.07, 0.07), mats["CYAN"])

	else:
		add_sphere(parent, "QuantumCore", Vector3(0.0, 0.0, 1.5), Vector3(0.55, 0.55, 0.55), mats["PURPLE"])
		for n in range(4):
			var ring := add_torus(parent, "QuantumOrbit", Vector3(0.0, 0.0, 1.5), 1.0 + float(n) * 0.25, 0.025, mats["CYAN"], Vector3(float(n) * 0.45, float(n) * 0.25, 0.0))
			anim_rot(anims, ring, "z", TAU)
		for n in range(12):
			var bp := Vector3(cos(float(n)) * 1.5, sin(float(n)) * 1.5, 1.5 + sin(float(n * 2)) * 0.5)
			var node := add_sphere(parent, "QuantumNode", bp, Vector3(0.08, 0.08, 0.08), mats["GOLD"])
			anim_loc(anims, node, bp, Vector3(bp.x * 0.75, bp.y * 0.75, bp.z))


static func _build_phone(parent: Node3D, index: int, rng: RandomNumberGenerator, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		var phone := add_cube(parent, "SmartphoneBody", Vector3(0.0, 0.0, 1.4), Vector3(1.45, 0.18, 2.65), mats["DARK"])
		add_cube(parent, "PhoneDisplay", Vector3(0.0, -0.105, 1.4), Vector3(1.31, 0.025, 2.48), mats["BLUE"])
		add_sphere(parent, "InterfaceLight", Vector3(0.0, -0.19, 2.0), Vector3(0.38, 0.06, 0.38), mats["CYAN"])
		anim_rot(anims, phone, "z", 0.12)

	elif index % 3 == 2:
		for x in [-0.65, 0.65]:
			add_cube(parent, "GlassesLens", Vector3(x, 0.0, 1.65), Vector3(0.95, 0.12, 0.65), mats["BLUE"])
			add_torus(parent, "LensFrame", Vector3(x, -0.08, 1.65), 0.42, 0.035, mats["CYAN"], Vector3(PI * 0.5, 0.0, 0.0))
		add_cube(parent, "GlassesBridge", Vector3(0.0, 0.0, 1.65), Vector3(0.35, 0.12, 0.12), mats["SILVER"])
		var arm := add_cube(parent, "GlassesArm", Vector3(0.0, 0.45, 1.65), Vector3(1.8, 0.09, 0.1), mats["DARK"])
		anim_rot(anims, arm, "z", 0.08)

	else:
		for n in range(3):
			var bp := Vector3(-0.95 + float(n) * 0.95, 0.0, 1.7 + float(n % 2) * 0.35)
			var panel_mat: Material = mats["PURPLE"] if n == 1 else mats["BLUE"]
			var panel := add_cube(parent, "FloatingPanel", bp, Vector3(0.72, 0.06, 1.15), panel_mat)
			anim_loc(anims, panel, bp, Vector3(bp.x, 0.0, bp.z + 0.18))
		for n in range(10):
			add_sphere(parent, "InterfaceParticle", Vector3(rng.randf_range(-1.5, 1.5), -0.2, rng.randf_range(0.5, 2.8)), Vector3(0.045, 0.045, 0.045), mats["CYAN"])


static func _build_drone(parent: Node3D, mats: Dictionary, anims: Array) -> void:
	var body := add_cube(parent, "DroneBody", Vector3(0.0, 0.0, 1.8), Vector3(1.1, 0.45, 0.32), mats["DARK"])
	add_sphere(parent, "DroneCamera", Vector3(0.0, -0.28, 1.65), Vector3(0.22, 0.12, 0.18), mats["CYAN"])
	for x in [-1.0, 1.0]:
		for y in [-0.75, 0.75]:
			add_cube(parent, "DroneArm", Vector3(x * 0.65, y * 0.55, 1.8), Vector3(0.95, 0.1, 0.1), mats["SILVER"])
			add_cylinder(parent, "DroneMotor", Vector3(x * 1.1, y * 0.9, 1.8), 0.15, 0.18, mats["GOLD"])
			var prop := add_cube(parent, "Propeller", Vector3(x * 1.1, y * 0.9, 1.92), Vector3(0.9, 0.07, 0.025), mats["CYAN"])
			anim_rot(anims, prop, "z", TAU * 8.0)
	anim_loc(anims, body, Vector3(0.0, 0.0, 1.8), Vector3(0.15, 0.0, 2.15))


static func _build_medical(parent: Node3D, index: int, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		for n in range(28):
			var z := 0.3 + float(n) * 0.09
			var angle := float(n) * 0.42
			var x1 := cos(angle) * 0.7
			var y1 := sin(angle) * 0.7
			var x2 := cos(angle + PI) * 0.7
			var y2 := sin(angle + PI) * 0.7
			add_sphere(parent, "DNAStrandA", Vector3(x1, y1, z), Vector3(0.09, 0.09, 0.09), mats["CYAN"])
			add_sphere(parent, "DNAStrandB", Vector3(x2, y2, z), Vector3(0.09, 0.09, 0.09), mats["PURPLE"])
			if n % 3 == 0:
				var bridge := add_cube(parent, "DNARung", Vector3((x1 + x2) * 0.5, (y1 + y2) * 0.5, z), Vector3(1.25, 0.045, 0.045), mats["GOLD"])
				bridge.rotation.y = angle

	elif index % 3 == 2:
		var capsule := add_cylinder(parent, "MedicalCapsule", Vector3(0.0, 0.0, 1.3), 0.48, 1.5, mats["WHITE"])
		add_cylinder(parent, "CapsuleHalf", Vector3(0.0, 0.0, 1.68), 0.485, 0.75, mats["RED"])
		anim_rot(anims, capsule, "z", 0.3)
		for n in range(12):
			add_sphere(parent, "MolecularParticle", Vector3(cos(float(n)) * 1.2, sin(float(n)) * 1.2, 1.3 + float(n % 3) * 0.25), Vector3(0.08, 0.08, 0.08), mats["GREEN"])

	else:
		add_cylinder(parent, "SurgicalBase", Vector3(0.0, 0.0, 0.5), 0.7, 0.3, mats["DARK"])
		var arm1 := add_cylinder(parent, "SurgicalArm1", Vector3(0.0, 0.0, 1.15), 0.18, 1.1, mats["SILVER"])
		var arm2 := add_cylinder(parent, "SurgicalArm2", Vector3(0.5, 0.0, 1.8), 0.12, 0.85, mats["CYAN"])
		anim_rot(anims, arm1, "y", 0.2)
		anim_rot(anims, arm2, "x", 0.15)
		add_sphere(parent, "SurgicalTip", Vector3(0.5, -0.02, 2.25), Vector3(0.15, 0.15, 0.15), mats["GOLD"])


static func _build_solar(parent: Node3D, index: int, rng: RandomNumberGenerator, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		for x in [-1.1, 0.0, 1.1]:
			var panel := add_cube(parent, "SolarPanel", Vector3(x, 0.0, 1.1), Vector3(0.95, 0.08, 1.65), mats["BLUE"])
			anim_rot(anims, panel, "y", 0.12)
			for n in range(5):
				add_cube(parent, "SolarCellLine", Vector3(x - 0.36 + float(n) * 0.18, -0.05, 1.1), Vector3(0.025, 0.025, 1.45), mats["CYAN"])

	elif index % 3 == 2:
		add_cylinder(parent, "TurbineTower", Vector3(0.0, 0.0, 1.4), 0.13, 2.7, mats["SILVER"])
		add_sphere(parent, "TurbineHub", Vector3(0.0, 0.0, 2.8), Vector3(0.25, 0.25, 0.25), mats["WHITE"])
		for n in range(3):
			var angle := float(n) * TAU / 3.0
			var blade := add_cube(parent, "TurbineBlade", Vector3(cos(angle) * 0.85, 0.0, 2.8 + sin(angle) * 0.85), Vector3(0.12, 0.09, 1.4), mats["WHITE"])
			blade.rotation.z = angle
			anim_rot(anims, blade, "y", 0.18)

	else:
		for x in [-0.8, 0.8]:
			add_cylinder(parent, "HydrogenTank", Vector3(x, 0.0, 1.35), 0.48, 1.9, mats["SILVER"])
			add_torus(parent, "TankRing", Vector3(x, 0.0, 1.35), 0.5, 0.025, mats["CYAN"])
		for n in range(10):
			var bp := Vector3(rng.randf_range(-1.4, 1.4), -0.3, rng.randf_range(0.4, 2.7))
			var particle := add_sphere(parent, "EnergyParticle", bp, Vector3(0.06, 0.06, 0.06), mats["GREEN"])
			anim_loc(anims, particle, bp, Vector3(bp.x * 0.6, bp.y, bp.z + 0.3))


static func _build_network(parent: Node3D, mats: Dictionary, anims: Array) -> void:
	var nodes: Array[Vector3] = []
	for n in range(12):
		var angle := float(n) * TAU / 12.0
		var bp := Vector3(cos(angle) * 1.45, sin(angle) * 0.8, 1.5 + sin(angle * 2.0) * 0.55)
		var node := add_sphere(parent, "NetworkNode", bp, Vector3(0.13, 0.13, 0.13), mats["CYAN"])
		nodes.append(bp)
		anim_loc(anims, node, bp, Vector3(bp.x * 0.85, bp.y * 0.85, bp.z + 0.12))

	for n in range(nodes.size()):
		var start := nodes[n]
		var finish := nodes[(n + 1) % nodes.size()]
		add_link_cylinder(parent, "DataConnection", start, finish, 0.025, mats["BLUE"])

	var core := add_sphere(parent, "NetworkHub", Vector3(0.0, 0.0, 1.5), Vector3(0.45, 0.45, 0.45), mats["PURPLE"])
	anim_rot(anims, core, "z", TAU)


static func _build_science(parent: Node3D, index: int, mats: Dictionary, anims: Array) -> void:
	if index % 3 == 1:
		add_sphere(parent, "AtomicNucleus", Vector3(0.0, 0.0, 1.5), Vector3(0.4, 0.4, 0.4), mats["GOLD"])
		for angle in [0.0, PI / 3.0, -PI / 3.0]:
			var ring := add_torus(parent, "ElectronOrbit", Vector3(0.0, 0.0, 1.5), 1.1, 0.025, mats["CYAN"], Vector3(angle, 0.35, 0.0))
			anim_rot(anims, ring, "z", TAU)

	elif index % 3 == 2:
		var positions: Array[Vector3] = []
		for n in range(8):
			var angle := float(n) * TAU / 8.0
			var bp := Vector3(cos(angle) * 1.0, sin(angle) * 0.8, 1.5 + sin(angle * 2.0) * 0.3)
			positions.append(bp)
			add_sphere(parent, "MoleculeAtom", bp, Vector3(0.2, 0.2, 0.2), mats["GREEN"])
		for n in range(positions.size()):
			add_link_cylinder(parent, "MolecularBond", positions[n], positions[(n + 1) % positions.size()], 0.045, mats["SILVER"])

	else:
		add_cube(parent, "ExperimentPlatform", Vector3(0.0, 0.0, 0.45), Vector3(2.5, 1.6, 0.35), mats["DARK"])
		var orb := add_sphere(parent, "EnergySphere", Vector3(0.0, 0.0, 1.65), Vector3(0.78, 0.78, 0.78), mats["PURPLE"])
		for n in range(3):
			var ring := add_torus(parent, "EnergyField", Vector3(0.0, 0.0, 1.65), 1.15 + float(n) * 0.2, 0.025, mats["CYAN"], Vector3(float(n) * 0.45, 0.2, 0.0))
			anim_rot(anims, ring, "z", TAU)
		anim_scale(anims, orb, Vector3(0.75, 0.75, 0.75), Vector3(0.9, 0.9, 0.9))


static func build_scene(root: Node3D, index: int, topic: String, scene_data: Dictionary, mats: Dictionary) -> Dictionary:
	var prompt := str(scene_data.get("visual_prompt", ""))
	var kind := detect_kind("%s %s" % [topic, prompt])
	var rng := make_rng(topic, prompt, index)

	print("Scene %d: detected visual type = %s" % [index, kind])

	var scene_root := Node3D.new()
	scene_root.name = "Scene_%02d" % index
	root.add_child(scene_root)

	var cam_info := _setup_environment(scene_root, index, kind, mats)
	var anims: Array = []

	match kind:
		"robot":
			_build_robot(scene_root, index, mats, anims)
		"space":
			_build_space(scene_root, index, rng, mats, anims)
		"battery":
			_build_battery(scene_root, index, mats, anims)
		"chip":
			_build_chip(scene_root, index, rng, mats, anims)
		"phone":
			_build_phone(scene_root, index, rng, mats, anims)
		"drone":
			_build_drone(scene_root, mats, anims)
		"medical":
			_build_medical(scene_root, index, mats, anims)
		"solar":
			_build_solar(scene_root, index, rng, mats, anims)
		"network":
			_build_network(scene_root, mats, anims)
		_:
			_build_science(scene_root, index, mats, anims)

	return {
		"root": scene_root,
		"anims": anims,
		"cam_from": cam_info["cam_from"],
		"cam_to": cam_info["cam_to"],
		"target": cam_info["target"],
	}
