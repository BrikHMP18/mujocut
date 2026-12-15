"""Decode a movie, report durations and extract timestamped frames for manual review."""

import argparse
import itertools
import json
import math
import subprocess
from bisect import bisect_right
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("sheet", type=Path)
    parser.add_argument(
        "--times",
        nargs="+",
        type=float,
        help="Playback seconds from the first video frame. Labels show actual frame times.",
    )
    args = parser.parse_args()
    if args.sheet.exists() or args.sheet.suffix.lower() not in (
        ".jpg",
        ".jpeg",
        ".png",
    ):
        parser.error("Choose a new .jpg or .png for the sheet")
    metadata = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                args.movie,
            ]
        )
    )
    video = next((s for s in metadata["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        parser.error("No video stream")
    ff = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-threads",
        "2",
        "-filter_threads",
        "1",
    ]
    # Use presentation timestamps, including for variable-rate video. Decode
    # by frame number so FFmpeg cannot seek forward to a different image.
    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "frame=best_effort_timestamp,duration,pkt_duration",
            "-of",
            "json",
            args.movie,
        ]
    )
    index = json.loads(probe)["frames"]
    pts = [f.get("best_effort_timestamp") for f in index]
    if not pts or None in pts or any(b < a for a, b in itertools.pairwise(pts)):
        parser.error("Expected video frames with ordered presentation timestamps")
    tick = Fraction(video["time_base"])
    starts = [float((p - pts[0]) * tick) for p in pts]
    # Some VFR streams report a duration ending at the last frame's start.
    tail = index[-1].get("duration") or index[-1].get("pkt_duration")
    if tail:
        duration = float((pts[-1] - pts[0] + int(tail)) * tick)
    else:
        duration = float(video.get("duration") or metadata["format"]["duration"])
    if duration <= starts[-1]:
        parser.error("Cannot determine final frame duration")
    streams = [(s["codec_name"], s.get("duration")) for s in metadata["streams"]]
    print(
        f"{video['width']}x{video['height']} · {len(pts) / duration:g} fps · {duration:g} s · streams {streams}"
    )
    times = args.times or [duration * (i + 0.5) / 9 for i in range(9)]
    if any(not 0 <= t < duration for t in times):
        parser.error("Review times must fall within the video")
    indices = [bisect_right(starts, t) - 1 for t in times]
    selected = sorted(set(indices))
    height = max(1, round(400 * video["height"] / video["width"]))
    expr = "+".join(f"eq(n,{idx})" for idx in selected)
    command = [
        *ff,
        "-noautorotate",
        "-i",
        args.movie,
        "-map",
        "0:v:0",
        "-vf",
        f"select='{expr}',scale=400:{height}",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-",
    ]
    if any(s["codec_type"] == "audio" for s in metadata["streams"]):
        command.extend(["-map", "0:a", "-f", "null", "-"])
    pixels = subprocess.check_output(command)
    size = 400 * height * 3
    if len(pixels) != size * len(selected):
        parser.error("Decoded frames do not match the timestamp index")
    frames = {
        idx: Image.frombytes("RGB", (400, height), pixels[j * size : (j + 1) * size])
        for j, idx in enumerate(selected)
    }
    cols = min(3, len(times))
    sheet = Image.new(
        "RGB", (cols * 400, math.ceil(len(times) / cols) * (height + 22)), "#15181c"
    )
    for i, idx in enumerate(indices):
        x, y = (i % cols) * 400, (i // cols) * (height + 22)
        sheet.paste(frames[idx], (x, y))
        label = f"{starts[idx]:.3f} s   #{idx}"
        print(f"{times[i]:g} s -> {label}")
        ImageDraw.Draw(sheet).text((x + 6, y + height + 3), label, fill="white")
    args.sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.sheet, quality=94)
    print(args.sheet)


if __name__ == "__main__":
    main()
