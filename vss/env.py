"""Where everything lives: Blender, ffmpeg, the font, the downloaded voice and speech models."""
import os
import platform
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STYLES = ROOT / "styles"
VIDEOS = ROOT / "videos"
HOME = Path(os.environ.get("VSS_HOME", ROOT / ".tools"))      # everything the installer downloads goes here
FONT = ROOT / "assets" / "fonts" / "Montserrat-Black.otf"
BLENDER_MIN = (5, 0)
CMD = ".\\vss" if platform.system() == "Windows" else "./vss.sh"        # how people start the studio


@lru_cache(None)
def ffmpeg():
    """The system's ffmpeg if there is one, otherwise the copy that came with the Python packages."""
    found = os.environ.get("VSS_FFMPEG") or shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("ffmpeg is missing. Run the installer again (install.sh or install.ps1).")


def _blender_candidates():
    if os.environ.get("VSS_BLENDER"):
        yield Path(os.environ["VSS_BLENDER"])
    system = platform.system()
    if system == "Darwin":
        yield HOME / "Blender.app/Contents/MacOS/Blender"
        yield Path("/Applications/Blender.app/Contents/MacOS/Blender")
        yield Path.home() / "Applications/Blender.app/Contents/MacOS/Blender"
    elif system == "Windows":
        yield from sorted(HOME.glob("blender*/blender.exe"), reverse=True)
        for base in (os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if base:
                yield from sorted(Path(base).glob("**/Blender Foundation/Blender */blender.exe"), reverse=True)
    else:
        yield from sorted(HOME.glob("blender*/blender"), reverse=True)
    if shutil.which("blender"):
        yield Path(shutil.which("blender"))


@lru_cache(None)
def blender():
    """(path, version) of the first Blender that is new enough, or (None, reason)."""
    seen = []
    for path in _blender_candidates():
        if not path.exists():
            continue
        out = subprocess.run([str(path), "--version"], capture_output=True, text=True).stdout
        m = re.search(r"Blender (\d+)\.(\d+)", out)
        if m and (int(m[1]), int(m[2])) >= BLENDER_MIN:
            return str(path), out.splitlines()[0].replace("Blender ", "")
        seen.append(m[0] if m else str(path))
    return None, ("too old: " + ", ".join(seen)) if seen else "not found"


def words_ready():
    """Whisper needs its program and its model, about 480 MB."""
    return have("faster_whisper") and any((HOME / "whisper").rglob("model.bin"))


def have(module):
    from importlib.util import find_spec
    return find_spec(module) is not None
