import os
import shlex
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GODOT_DIR = ROOT / "godot_3d"


def find_godot() -> str:
    """Locate the Godot 4 executable from env, repo cache, PATH, or common install dirs."""
    env_path = os.environ.get("GODOT_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    for local_bin in (
        ROOT / ".godot-bin" / "godot",
        ROOT / ".godot-bin" / "godot.exe",
    ):
        if local_bin.exists():
            return str(local_bin)

    for name in (
        "godot",
        "godot4",
        "Godot_v4.7.2-stable_linux.x86_64",
        "Godot_v4.7.2-stable_win64_console.exe",
    ):
        found = shutil.which(name)
        if found:
            return found

    search_roots = [
        Path.home() / "Downloads",
        Path.home() / "Desktop",
        Path("C:/Godot"),
        Path("C:/Program Files/Godot"),
    ]
    for base in search_roots:
        if not base.exists():
            continue
        for exe in base.rglob("*godot*console*.exe"):
            if exe.is_file():
                return str(exe)
        for exe in base.rglob("*godot*.exe"):
            if exe.is_file():
                return str(exe)

    raise FileNotFoundError(
        "Godot executable not found. Set GODOT_PATH or place Godot in .godot-bin/."
    )


def render_godot_movie(script_path: Path, raw_avi: Path, fps: int = 24) -> Path:
    """Render all scenes in a single pass using Godot Movie Maker (--write-movie)."""
    project_file = GODOT_DIR / "project.godot"
    if not project_file.exists():
        raise FileNotFoundError(f"Godot project not found: {project_file}")

    godot_exe = find_godot()
    script_path = Path(script_path).resolve()
    raw_avi = Path(raw_avi).resolve()
    raw_avi.parent.mkdir(parents=True, exist_ok=True)

    # Mirror script.json inside godot_3d/assets/ as a fallback for res:// loading.
    assets_dir = GODOT_DIR / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(script_path, assets_dir / "script.json")

    if raw_avi.exists():
        raw_avi.unlink()

    extra_args = shlex.split(os.environ.get("GODOT_EXTRA_ARGS", ""))
    cmd = [
        godot_exe,
        "--path",
        str(GODOT_DIR),
        *extra_args,
        "--write-movie",
        str(raw_avi),
        "--fixed-fps",
        str(fps),
        "--",
        "--auto-quit",
        f"--script={script_path.as_posix()}",
    ]

    print(
        f"\nRecording 3D scenes in Godot Movie Maker ({fps} FPS)...",
        flush=True,
    )

    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode != 0:
        raise RuntimeError(
            f"Godot 3D rendering failed with exit code {result.returncode}."
        )

    if not raw_avi.exists() or raw_avi.stat().st_size < 10000:
        raise RuntimeError(
            f"Godot did not produce a valid movie file: {raw_avi}"
        )

    return raw_avi
