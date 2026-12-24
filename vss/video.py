"""Finished pictures + captions + sound -> an MP4 that every phone and every platform plays."""
import subprocess
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from .captions import Captions
from .env import ffmpeg


def read_frame(path, width):
    im = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if im is None:
        raise SystemExit(f"Picture missing or broken: {path}. Run the same render again: it only makes the missing ones.")
    h = width * 16 // 9
    return im if im.shape[1] == width else cv2.resize(im, (width, h), interpolation=cv2.INTER_AREA if im.shape[1] > width else cv2.INTER_CUBIC)


def assemble(project, frames_dir, width, dest, audio=None):
    caps, h = Captions(project, width), width * 16 // 9
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{h}", "-r", str(project.fps), "-i", "-"]
    cmd += ["-i", str(audio)] if audio else []
    cmd += ["-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "16" if width > 720 else "21", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    cmd += ["-c:a", "aac", "-b:a", "256k", "-shortest"] if audio else []
    p = subprocess.Popen(cmd + ["-movflags", "+faststart", str(dest)], stdin=subprocess.PIPE)
    one = lambda i: caps.draw(read_frame(frames_dir / f"{i:05d}.png", width), i / project.fps)
    with ThreadPoolExecutor(4) as pool:
        for a in range(0, project.total, 24):
            for im in pool.map(one, range(a, min(project.total, a + 24))):
                p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg could not write the video.")
    return dest


def frames_of(mp4, width):
    """Decode a finished video back into pictures, small, for checking."""
    h = width * 16 // 9
    p = subprocess.Popen([ffmpeg(), "-v", "error", "-i", str(mp4), "-vf", f"scale={width}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = width * h * 3
    while len(b := p.stdout.read(n)) == n:
        yield np.frombuffer(b, np.uint8).reshape(h, width, 3)


def sheet(images, labels, dest, cols=6, width=270):
    """Many pictures on one page, so a whole video can be looked over in one go."""
    h, tiles = width * 16 // 9, []
    for im, label in zip(images, labels):
        t = cv2.resize(im, (width, h), interpolation=cv2.INTER_AREA)
        for c, w in (((0, 0, 0), 5), ((255, 255, 255), 2)):
            cv2.putText(t, label, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, .75, c, w, cv2.LINE_AA)
        tiles.append(t)
    while len(tiles) % cols:
        tiles.append(np.zeros((h, width, 3), np.uint8))
    cv2.imwrite(str(dest), np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return dest
