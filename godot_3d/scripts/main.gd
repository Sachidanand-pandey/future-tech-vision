extends Node3D

const SceneBuilder = preload("res://scripts/scene_builder.gd")

var camera: Camera3D
var materials: Dictionary = {}
var scenes_data: Array = []
var topic_str: String = ""

var active_scene: Dictionary = {}
var scene_index: int = 0
var scene_time: float = 0.0
var scene_duration: float = 8.0
var auto_quit: bool = false


func _ready() -> void:
	materials = SceneBuilder.create_palette()

	camera = Camera3D.new()
	camera.name = "CinematicCamera"
	camera.fov = 32.0
	camera.keep_aspect = Camera3D.KEEP_HEIGHT
	camera.near = 0.05
	camera.far = 250.0
	camera.current = true
	add_child(camera)

	var script_path := "res://assets/script.json"
	for arg in OS.get_cmdline_user_args():
		if arg == "--auto-quit":
			auto_quit = true
		elif arg.begins_with("--script="):
			script_path = arg.substr("--script=".length())

	if not _load_script(script_path):
		push_error("Could not load valid script JSON from: %s" % script_path)
		if auto_quit:
			get_tree().quit(1)
		return

	_start_scene(0)


func _load_script(path: String) -> bool:
	if not FileAccess.file_exists(path):
		return false

	var raw := FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(raw)
	if not (parsed is Dictionary):
		return false

	var data := parsed as Dictionary
	var topic_val: Variant = data.get("topic", "")
	if topic_val is Dictionary:
		topic_str = str((topic_val as Dictionary).get("topic", ""))
	else:
		topic_str = str(topic_val)

	var raw_scenes: Variant = data.get("scenes", [])
	if not (raw_scenes is Array) or (raw_scenes as Array).is_empty():
		return false

	scenes_data = raw_scenes as Array
	var total_duration := float(data.get("target_duration_seconds", 40.0))
	if total_duration <= 0.0:
		total_duration = 40.0
	scene_duration = total_duration / float(scenes_data.size())
	return true


func _clear_active_scene() -> void:
	if active_scene.has("root"):
		var node: Node = active_scene["root"]
		if is_instance_valid(node):
			node.queue_free()
	active_scene.clear()


func _start_scene(idx: int) -> void:
	_clear_active_scene()
	scene_index = idx
	scene_time = 0.0
	var sdata: Dictionary = scenes_data[idx]
	active_scene = SceneBuilder.build_scene(self, idx + 1, topic_str, sdata, materials)
	_apply_frame(0.0)


func _apply_frame(progress: float) -> void:
	if active_scene.is_empty():
		return

	# Match Blender's BEZIER ease-in-out interpolation.
	var eased := smoothstep(0.0, 1.0, clampf(progress, 0.0, 1.0))

	var cam_from: Vector3 = active_scene["cam_from"]
	var cam_to: Vector3 = active_scene["cam_to"]
	var target: Vector3 = active_scene["target"]
	camera.position = cam_from.lerp(cam_to, eased)
	camera.look_at(target, Vector3.UP)

	var anims: Array = active_scene.get("anims", [])
	for anim in anims:
		var node: Node3D = anim["node"]
		if not is_instance_valid(node):
			continue
		var kind: String = anim["type"]
		if kind == "loc":
			var p0: Vector3 = anim["from"]
			var p1: Vector3 = anim["to"]
			node.position = p0.lerp(p1, eased)
		elif kind == "rot":
			var base: Vector3 = anim["base"]
			var amount: float = anim["amount"]
			var axis: String = anim["axis"]
			var rot := base
			if axis == "x":
				rot.x += amount * eased
			elif axis == "y":
				rot.y += amount * eased
			else:
				rot.z += amount * eased
			node.rotation = rot
		elif kind == "scale":
			var s0: Vector3 = anim["from"]
			var s1: Vector3 = anim["to"]
			node.scale = s0.lerp(s1, eased)


func _process(delta: float) -> void:
	if scenes_data.is_empty():
		return

	scene_time += delta
	if scene_time >= scene_duration:
		if scene_index + 1 >= scenes_data.size():
			if auto_quit:
				get_tree().quit()
				return
			_start_scene(0)
			return
		_start_scene(scene_index + 1)
		return

	var progress := scene_time / maxf(scene_duration, 0.01)
	_apply_frame(progress)
