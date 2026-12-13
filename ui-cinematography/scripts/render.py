# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.26,<3", "opencv-python-headless>=4.9,<5", "imageio-ffmpeg>=0.5,<1"]
# ///
"""Render stills, recordings or a JSON shot list into a new MP4."""

import argparse
import json
import shutil
import subprocess
import tempfile
from contextlib import ExitStack
from pathlib import Path

import cv2 as cv
import imageio_ffmpeg as ff
import numpy as np


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ease(t):
    return 1.59 * t * (1 - t) ** 2 + 3 * t * t * (1 - t) + t**3


def source(path, fps, start, stack):
    """Return a frame reader. Only stills may repeat indefinitely."""
    if start < 0:
        raise ValueError("Choose a nonnegative start time.")
    if path.is_dir():
        offset = round(start * fps)
        return lambda i: cv.imread(str(path / f"{i + offset}.png"))
    if not path.is_file():
        raise ValueError(f"Missing input: {path}")
    if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
        still = cv.imread(str(path))
        return lambda i: still
    frames = ff.read_frames(
        str(path),
        pix_fmt="bgr24",
        input_params=["-protocol_whitelist", "file,pipe", "-ss", str(start)],
        output_params=["-vf", f"fps={fps}"],
    )
    stack.callback(frames.close)
    width, height = next(frames)["size"]

    def read(_):
        data = next(frames, None)
        if data is not None:
            return np.frombuffer(data, np.uint8).reshape(height, width, 3)

    return read


def frame(reader, path, i):
    img = reader(i)
    if img is None:
        raise ValueError(f"Cannot read frame {i} of {path}. Check the file or shorten the shot.")
    return img


def compose(shot, root, size, fps, index, final):
    w, h = size
    count = round(shot.get("seconds", 3) * fps)
    if not isinstance(shot.get("panels"), list):
        raise TypeError("Each shot needs a panels array.")
    paths = [root / name for name in shot["panels"]]
    if len(paths) not in (1, 2) or count < 2:
        raise ValueError("Use one or two panels per shot and at least two frames.")
    with ExitStack() as stack:
        readers = [source(p, fps, shot.get("start", 0), stack) for p in paths]
        first = [frame(r, p, 0) for r, p in zip(readers, paths)]
        shapes = [img.shape[:2] for img in first]
        # Scene units are fractions of a card height. The camera moves independently.
        widths = [x / y for y, x in shapes]
        gap = shot.get("gap", 0.055)
        drift = shot.get("drift", 0.028 if len(paths) == 2 else 0)
        tilt = shot.get("tilt", 0.62 if h > w else 0.87)
        zoom = shot.get("zoom", 1)
        radius = shot.get("radius", 0.045)
        dx, dy = shot.get("pan", [(-1) ** index * 0.085, 0.018])
        if gap < 0 or not 0 <= tilt <= 1.1 or not 0 < zoom <= 4 or not 0 <= radius <= 0.5:
            raise ValueError("Check gap, tilt, zoom and radius.")
        total = sum(widths) + gap * (len(widths) - 1)
        left = [-total / 2, -total / 2 + widths[0] + gap]
        span = max(total, w / h) * 1.28
        lens = np.array(
            [
                [1 - 0.067 * tilt, 0.468 * tilt, 0],
                [-0.23 * tilt, 1 - 0.34 * tilt, 0],
                [0.15105 * tilt, -0.35625 * tilt, 1.0],
            ]
        )

        def corners(j, q, lift):
            # Move only on the tilted plane's local Y axis. Preserve the edge gap.
            x = left[j] / span - dx * (q - 0.5)
            y = (-0.5 + (2 * j - 1) * drift * (lift - 0.5)) / span - dy * (q - 0.5)
            u, v = widths[j] / span, 1 / span
            rect = np.array([[x, y], [x + u, y], [x + u, y + v], [x, y + v]], np.float32)
            return cv.perspectiveTransform(rect[None], lens)[0]

        bounds = np.vstack([corners(j, t, t) for j in range(len(paths)) for t in (0, 1)])
        center = (bounds.max(0) + bounds.min(0)) / 2
        scale = 0.94 * zoom * min(np.array(size) / np.ptp(bounds, axis=0))
        # Area-filter high-DPI captures before the oblique warp to avoid shimmering type.
        sizes = []
        for sh, sw in shapes:
            k = min(1, 1.3 * scale / span / sh)
            sizes.append((max(2, round(sh * k)), max(2, round(sw * k))))
        masks = []
        for sh, sw in sizes:
            mask = np.zeros((sh, sw), np.uint8)
            rad = round(min(sh, sw) * radius)
            cv.rectangle(mask, (rad, 0), (sw - 1 - rad, sh - 1), 255, -1)
            cv.rectangle(mask, (0, rad), (sw - 1, sh - 1 - rad), 255, -1)
            for x in (rad, sw - 1 - rad):
                for y in (rad, sh - 1 - rad):
                    cv.circle(mask, (x, y), rad, 255, -1, cv.LINE_AA)
            masks.append(mask)

        x = (np.arange(w, dtype=np.float32)[None, :] + 0.5) / w - 0.5
        y = (np.arange(h, dtype=np.float32)[:, None] + 0.5) / h - 0.5
        edge = x * x + y * y
        stage = cv.merge(
            [np.clip((17 - 31 * edge) * c, 0, 255).astype(np.uint8) for c in (1.07, 0.98, 0.96)]
        )
        shade = 1 - 0.78 * edge
        depth = (0.265 * x - 0.625 * y * h / w) * tilt
        near, far = shot.get("focus", [0.035, -0.035])
        cut = 1 if final else 0.85
        for i in range(count):
            t = i / (count - 1)
            q = ease(cut * t) / ease(cut)
            lift = 0.32 * q + 0.68 * smooth(cut * t) / smooth(cut)
            image = stage.copy()
            for j, (sh, sw) in enumerate(sizes):
                src = first[j] if i == 0 else frame(readers[j], paths[j], i)
                if src.shape[:2] != shapes[j]:
                    raise ValueError("Capture a fixed rectangle throughout the shot.")
                if (sh, sw) != shapes[j]:
                    src = cv.resize(src, (sw, sh), interpolation=cv.INTER_AREA)
                dst = (corners(j, q, lift) - center) * scale + np.array(size) / 2
                mat = cv.getPerspectiveTransform(
                    np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]]), dst.astype(np.float32)
                )
                alpha = cv.warpPerspective(masks[j], mat, size).astype(np.float32) / 255
                card = cv.warpPerspective(src, mat, size, borderMode=cv.BORDER_REPLICATE)
                shadow = cv.GaussianBlur(
                    cv.resize(alpha, (w // 8, h // 8)), (0, 0), max(1, w / 560)
                )
                light = 1 - 0.9 * cv.resize(shadow, size)
                base = cv.multiply(image, cv.merge([light] * 3), dtype=cv.CV_8U)
                image = cv.blendLinear(base, card, 1 - alpha, alpha)
            focus = float(near + (far - near) * smooth((t - 0.12) / 0.58))
            blur = shot.get("iris", 0.78) * (
                np.maximum(abs(depth - focus) - 0.042, 0) * 26 + edge * 4
            )
            # Crossfade adjacent blur scales to keep text sharp in the focus band.
            low = image
            for factor in (2, 4, 8, 16, 32):
                low = cv.pyrDown(low)
                weight = np.clip(blur * (w / 1920) * 2 / factor - (0 if factor == 2 else 0.5), 0, 1)
                image = cv.blendLinear(image, cv.resize(low, size), 1 - weight, weight)
            glow = cv.resize(cv.pyrDown(low), size)
            gain = 1
            if final:
                fade = min(0.92 * fps, count * 0.4)
                gain -= float(smooth((i - count + 1 + fade) / fade))
            lit = cv.addWeighted(image, 0.97, glow, 0.10, -3)
            yield cv.multiply(lit, cv.merge([shade * gain] * 3), dtype=cv.CV_8U)


def review(movie, lengths, fps, sheet):
    """Check decoded frames and save the opening, middle and last clear view of each shot."""
    marks = []
    pos = 0
    for j, n in enumerate(lengths):
        end = n - 1
        if j == len(lengths) - 1:
            end = max(0, end - round(min(0.92 * fps, n * 0.4)))
        marks.extend([pos, pos + end // 2, pos + end])
        pos += n
    frames = {}
    video = cv.VideoCapture(str(movie))
    try:
        for i in range(pos):
            ok, img = video.read()
            if not ok:
                raise ValueError(f"Missing encoded frame {i}")
            if i in marks:
                h, w = img.shape[:2]
                frames[i] = cv.resize(img, (420, round(420 * h / w)), interpolation=cv.INTER_AREA)
        if img.mean() > 3 or video.read()[0]:
            raise ValueError("Check final fade and frame count.")
    finally:
        video.release()
    grid = np.vstack(
        [np.hstack([frames[k] for k in marks[j : j + 3]]) for j in range(0, len(marks), 3)]
    )
    with sheet.open("xb") as f:
        f.write(cv.imencode(".jpg", grid)[1].tobytes())


def render(args):
    out = args.output.resolve()
    if out.exists() or out.suffix.lower() != ".mp4":
        raise ValueError("Choose a new .mp4 output path.")
    if args.review and out.with_suffix(".jpg").exists():
        raise ValueError("Choose a new name for the review sheet.")
    root = Path.cwd()
    if len(args.inputs) == 1 and args.inputs[0].suffix.lower() == ".json":
        recipe = args.inputs[0]
        shots = json.loads(recipe.read_text(encoding="utf-8"))
        root = recipe.parent
    else:
        shots = [{"panels": [str(p)], "seconds": args.seconds} for p in args.inputs]
    w, h = map(int, args.size.lower().split("x"))
    fps = args.fps
    if not shots or not 1 <= fps <= 120 or any(x % 2 or not 128 <= x <= 8192 for x in (w, h)):
        raise ValueError("Use nonempty shots, 1–120 fps and even dimensions from 128 to 8192.")
    if not isinstance(shots, list) or not all(isinstance(s, dict) for s in shots):
        raise ValueError("Provide a JSON array of shots.")
    lengths = [round(s.get("seconds", 3) * fps) for s in shots]
    total = sum(lengths)
    duration = total / fps
    cmd = [ff.get_ffmpeg_exe(), "-v", "error", "-nostdin"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}"]
    cmd += ["-r", str(fps), "-i", "pipe:0"]
    track = args.music or args.audio_from
    if track:
        if not track.is_file() or args.music_start < 0:
            raise ValueError("Check the local audio source and start time.")
        cmd += ["-protocol_whitelist", "file,pipe"]
        if args.music:
            cmd += ["-ss", str(args.music_start)]
        cmd += ["-i", str(track.resolve()), "-map", "0:v", "-map", "1:a:0", "-t", str(duration)]
        if args.music:
            end = min(0.95, duration * 0.3)
            fade = f"afade=t=in:d=0.1,afade=t=out:st={duration - end}:d={end}"
            cmd += ["-c:a", "aac", "-b:a", "256k", "-af", fade]
        else:
            cmd += ["-c:a", "copy"]
    else:
        cmd += ["-an"]
    cmd += ["-vf", "scale=out_color_matrix=bt709,format=yuv420p"]
    cmd += ["-c:v", "libx264", "-preset", "fast", "-crf", "14", "-colorspace", "bt709"]
    cmd += ["-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        movie = Path(tmp) / "film.mp4"
        with subprocess.Popen(cmd + [str(movie)], stdin=subprocess.PIPE) as encoder:
            for index, shot in enumerate(shots):
                print(f"Shot {index + 1}/{len(shots)}", flush=True)
                for img in compose(shot, root, (w, h), fps, index, index == len(shots) - 1):
                    encoder.stdin.write(img)
        if encoder.returncode:
            raise SystemExit("Encoding failed.")
        if args.review:
            review(movie, lengths, fps, out.with_suffix(".jpg"))
        with movie.open("rb") as src, out.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    print(f"{out} · {total} frames · {duration:g} s")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("inputs", nargs="+", type=Path)
    cli.add_argument("-o", "--output", required=True, type=Path)
    cli.add_argument("--size", default="1920x1080")
    cli.add_argument("--fps", type=int, default=50)
    cli.add_argument("--seconds", type=float, default=3, help="Seconds per positional input")
    cli.add_argument(
        "--review", action="store_true", help="Check all frames and write a JPG contact sheet"
    )
    sound = cli.add_mutually_exclusive_group()
    sound.add_argument("--music", type=Path)
    sound.add_argument("--audio-from", type=Path, help="Reuse a matching AAC mix unchanged")
    cli.add_argument("--music-start", type=float, default=0)
    try:
        render(cli.parse_args())
    except (ValueError, KeyError, TypeError, OSError, cv.error) as error:
        cli.error(str(error))
