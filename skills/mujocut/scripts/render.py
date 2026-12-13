"""Render a named MuJoCo camera at a fixed film cadence from dynamics or a rigid trajectory."""

import argparse
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import mujoco as mj
import numpy as np


def load_poses(path, model, last_time):
    """Input times are seconds relative to the beginning of the requested shot."""
    if model.nmocap or model.nflex:
        raise ValueError("Use a project replay adapter for mocap or flex scenes.")
    with np.load(path, allow_pickle=False) as archive:
        times = np.asarray(archive["time"], dtype=float)
        poses = np.asarray(archive["qpos"], dtype=float)
    if times.ndim != 1 or times.size < 2 or poses.shape != (len(times), model.nq):
        raise ValueError(
            f"Expected time[N] and qpos[N,{model.nq}], at least two samples"
        )
    if not (
        np.isfinite(times).all()
        and np.isfinite(poses).all()
        and np.all(np.diff(times) > 0)
    ):
        raise ValueError(
            "Expected finite poses and strictly increasing finite timestamps"
        )
    if abs(times[0]) > 1e-8 or times[-1] + 1e-8 < last_time:
        raise ValueError(f"Recording must cover 0 through {last_time:g} seconds")
    return times, poses


def sample(model, data, recording, t):
    times, poses = recording
    j = min(max(1, np.searchsorted(times, t)), len(times) - 1)
    i = j - 1
    data.qpos[:] = poses[i]
    # MuJoCo's tangent-space interpolation respects free and ball joint quaternions.
    velocity = np.empty(model.nv)
    mj.mj_differentiatePos(model, velocity, times[j] - times[i], poses[i], poses[j])
    mj.mj_integratePos(model, data.qpos, velocity, t - times[i])
    data.time = t


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--poses", type=Path)
    parser.add_argument(
        "--camera",
        help="MJCF camera name. Defaults to the first camera or the free view.",
    )
    parser.add_argument("--seconds", type=float, default=3)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".mp4" or args.output.exists():
        parser.error("Choose a new .mp4 path")
    if not shutil.which("ffmpeg"):
        parser.error("Install FFmpeg with libx264 on PATH")
    w, h = args.width, args.height
    if (
        min(w, h, args.fps) < 1
        or w % 2
        or h % 2
        or not np.isfinite(args.seconds)
        or args.seconds * args.fps < 1
    ):
        parser.error(
            "Use positive even dimensions, positive fps, and at least one frame"
        )
    count = round(args.seconds * args.fps)
    model = mj.MjModel.from_xml_path(str(args.scene))
    data = mj.MjData(model)
    camera = args.camera if args.camera is not None else (0 if model.ncam else -1)
    if (
        args.camera is not None
        and mj.mj_name2id(model, mj.mjtObj.mjOBJ_CAMERA, args.camera) < 0
    ):
        parser.error(
            f"Choose a camera from {[model.camera(i).name for i in range(model.ncam)]}"
        )
    recording = (
        load_poses(args.poses, model, (count - 1) / args.fps) if args.poses else None
    )
    model.vis.global_.offwidth = max(w, model.vis.global_.offwidth)
    model.vis.global_.offheight = max(h, model.vis.global_.offheight)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        dest = Path(tmp) / "render.mp4"
        command = [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-s",
            f"{w}x{h}",
            "-framerate",
            str(args.fps),
            "-i",
            "-",
            "-filter_threads",
            "1",
            "-vf",
            "scale=out_color_matrix=bt709",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(dest),
        ]
        with (
            mj.Renderer(
                model, h, w, max_geom=max(10000, model.ngeom + 1024)
            ) as renderer,
            subprocess.Popen(command, stdin=subprocess.PIPE) as encoder,
        ):
            step = 0
            for k in range(count):
                t = k / args.fps
                if recording is not None:
                    sample(model, data, recording, t)
                else:
                    target = round(t / model.opt.timestep)
                    if target > step:
                        mj.mj_step(model, data, nstep=target - step)
                    step = target
                mj.mj_forward(model, data)
                renderer.update_scene(data, camera=camera)
                encoder.stdin.write(renderer.render().tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg could not encode the shot")
        dest.rename(args.output)
    print(
        f"{args.output} · {count} frames · {w}x{h} · {args.fps} fps · camera {camera}"
    )


if __name__ == "__main__":
    main()
