"""Decode a movie, report durations and extract timestamped frames for manual review."""

import argparse
import io
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("sheet", type=Path)
    parser.add_argument(
        "--times", nargs="+", type=float, help="Seconds, separated by spaces"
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
    video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
    duration = float(video.get("duration") or metadata["format"]["duration"])
    fps = float(Fraction(video["avg_frame_rate"]))
    streams = [(s["codec_name"], s.get("duration")) for s in metadata["streams"]]
    print(
        f"{video['width']}x{video['height']} · {fps:g} fps · {duration:g} s · streams {streams}"
    )
    times = args.times or [
        min(duration * (i + 0.5) / 9, max(0, duration - 1 / fps)) for i in range(9)
    ]
    if any(not 0 <= t < duration for t in times):
        parser.error("Review times must fall within the video")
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
    subprocess.run(
        [*ff, "-i", args.movie, "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"],
        check=True,
    )
    cols = min(3, len(times))
    height = round(400 * video["height"] / video["width"])
    sheet = Image.new(
        "RGB", (cols * 400, math.ceil(len(times) / cols) * (height + 22)), "#15181c"
    )
    for i, t in enumerate(times):
        frame = subprocess.check_output(
            [
                *ff,
                "-ss",
                str(t),
                "-i",
                args.movie,
                "-map",
                "0:v:0",
                "-frames:v",
                "1",
                "-vf",
                f"scale=400:{height}",
                "-f",
                "image2pipe",
                "-c:v",
                "png",
                "-",
            ]
        )
        if not frame:
            parser.error(f"No frame at or after {t:g} s. Choose an earlier timestamp.")
        x, y = (i % cols) * 400, (i // cols) * (height + 22)
        sheet.paste(Image.open(io.BytesIO(frame)).convert("RGB"), (x, y))
        ImageDraw.Draw(sheet).text((x + 6, y + height + 3), f"{t:.3f} s", fill="white")
    args.sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.sheet, quality=94)
    print(args.sheet)


if __name__ == "__main__":
    main()
