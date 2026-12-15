"""Scout cameras and cut a continuous manipulation replay around logged events."""

import argparse
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw
from render import encode, load_poses, sample


def interactions(times, touching, hold=0.05):
    """Debounce two logged finger contacts in seconds, even at irregular rates."""
    if touching.shape != (len(times), 2) or not np.isin(touching, [0, 1]).all():
        raise ValueError("Expected binary touching[N,2] aligned with time")
    contact = bilateral = grasp = clear = None
    result = []
    for t, any_touch, both in zip(times, touching.any(axis=1), touching.all(axis=1)):
        if any_touch:
            clear = None
            if contact is None:
                contact = t
        elif contact is not None:
            if clear is None:
                clear = t
            if t - clear >= hold - 1e-9:
                if grasp is not None:
                    result.append(
                        {
                            "contact": float(contact),
                            "grasp_candidate": float(grasp),
                            "release": float(clear),
                        }
                    )
                contact = grasp = clear = None
        if not both:
            bilateral = None
        elif bilateral is None:
            bilateral = t
        elif grasp is None and t - bilateral >= hold - 1e-9:
            grasp = t
    return result


def read_events(archive, times, events, take):
    if events is not None:
        if take != 1:
            raise ValueError("Use --take only with recorded touching flags")
        values = json.loads(events.read_text())
        if not isinstance(values, dict) or set(values) != {
            "contact",
            "grasp",
            "release",
        }:
            raise ValueError("Supply contact, grasp and release in source seconds")
        a, b, c = [values[name] for name in ("contact", "grasp", "release")]
        if (
            not all(type(v) in (int, float) for v in [a, b, c])
            or not 0 <= a <= b < c <= times[-1]
        ):
            raise ValueError(
                "Expected 0 <= contact <= grasp < release within the recording"
            )
        return {"contact": a, "grasp": b, "release": c}
    with np.load(archive, allow_pickle=False) as data:
        if "touching" not in data:
            raise ValueError(
                "Supply --events or recorded touching[N,2]. Poses alone cannot establish contact."
            )
        takes = interactions(times, data["touching"])
    if not 1 <= take <= len(takes):
        raise ValueError(
            f"Found {len(takes)} complete two-finger interactions. Check --take or supply --events."
        )
    return takes[take - 1]


def event_frame(t, fps):
    # Repeated physics steps accumulate small clock errors at frame boundaries.
    return math.ceil(t * fps - 1e-8)


def timeline(events, last, fps, transfer=False):
    """Frame-aligned intervals. Keep cuts away from contact and release."""
    contact, release = events["contact"], events["release"]
    grasp = events["grasp"] if "grasp" in events else events["grasp_candidate"]
    start = max(0, math.floor((contact - 1) * fps))
    stop = math.floor(min(last, release + 1) * fps + 1e-8) + 1
    close = math.floor((contact - 0.25) * fps)
    wide = math.ceil((release + 0.3) * fps)
    if close - start < 0.5 * fps:
        close = start
    # Following the hand throughout a transfer can make the object look
    # stationary. Establish the world frame again before release.
    after_pick = event_frame(grasp + 0.45, fps)
    if transfer and after_pick + 0.6 * fps < release * fps:
        wide = after_pick
    if stop - wide < 0.5 * fps:
        wide = stop
    if (
        event_frame(grasp, fps) >= event_frame(release, fps)
        or event_frame(release, fps) >= stop
    ):
        raise ValueError("Frame rate or recording too short to show grasp and release")
    return [
        (a, b, role)
        for a, b, role in [
            (start, close, "approach"),
            (close, wide, "interaction"),
            (wide, stop, "outcome"),
        ]
        if b > a
    ]


def subjects(model, names):
    """Map geom IDs to object and finger body subtrees."""
    labels = np.zeros(model.ngeom, dtype=np.int8)
    for label, name in enumerate(names, 1):
        body = mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, name)
        if body <= 0:
            raise ValueError(f"Unknown or world body: {name}")
        members = {body}
        for i in range(body + 1, model.nbody):
            if model.body_parentid[i] in members:
                members.add(i)
        mask = np.isin(model.geom_bodyid, list(members))
        if not mask.any() or labels[mask].any():
            raise ValueError(f"Need separate body subtrees with geoms: {name}")
        labels[mask] = label
    return labels


def visibility(seg, labels, close, require_fingers=False):
    """Measure visible surfaces, including occlusion by other geometry."""
    ids, types = seg[:, :, 0], seg[:, :, 1]
    valid = (types == mj.mjtObj.mjOBJ_GEOM) & (ids >= 0) & (ids < len(labels))
    parts = np.zeros_like(ids)
    parts[valid] = labels[ids[valid]]
    h, w = parts.shape
    counts = np.bincount(parts.ravel(), minlength=4)
    if counts[1] < 4 or ((close or require_fingers) and min(counts[2:]) < 2):
        return 0.0
    y, x = np.where(parts == 1)
    margin = min(x.min() / w, y.min() / h, 1 - (x.max() + 1) / w, 1 - (y.max() + 1) / h)
    if margin <= 0:
        return 0.0
    area = counts[1] / (h * w)
    target = 0.045 if close else 0.006
    size = min(area / target, target / area) ** 0.5
    center = 1 - math.hypot(x.mean() / w - 0.5, y.mean() / h - 0.5)
    fingers = min(1.0, min(counts[2:]) / (h * w * 0.005))
    return float(min(1.0, margin / 0.06) * size * (0.55 * center + 0.45 * fingers))


class CameraScout:
    """Reuse a single replay state across all views of the same instant."""

    def __init__(self, model, recording, args):
        self.model = model
        self.data = mj.MjData(model)
        self.recording = recording
        self.args = args
        self.labels = subjects(model, [args.object, *args.fingers])

    def restore(self, t):
        sample(self.model, self.data, self.recording, t)
        mj.mj_forward(self.model, self.data)
        return self.data

    def displacement(self, events):
        obj = self.labels == 1
        start = self.restore(events["contact"]).geom_xpos[obj].mean(axis=0)
        end = self.restore(events["release"]).geom_xpos[obj].mean(axis=0)
        travel = float(np.linalg.norm(end - start))
        return travel, travel > 2 * self.model.geom_rbound[obj].max()

    def candidates(self, times, close, fixed):
        model = self.model
        allowed = self.args.cameras
        aspect = self.args.width / self.args.height
        if allowed:
            for name in allowed:
                if mj.mj_name2id(model, mj.mjtObj.mjOBJ_CAMERA, name) < 0:
                    raise ValueError(f"Unknown camera: {name}")
            return {name: name for name in allowed}
        views = {
            model.camera(i).name or f"camera[{i}]": i
            for i in range(model.ncam)
            if not fixed
            or (
                model.cam_bodyid[i] == 0
                and model.cam_mode[i] == mj.mjtCamLight.mjCAMLIGHT_FIXED
            )
        }
        # Frame the swept volume, keeping the synthetic viewpoints fixed in world space.
        focus = self.labels > 0
        radii = model.geom_rbound[focus, None]
        low, high = np.full(3, np.inf), np.full(3, -np.inf)
        for t in times:
            data = self.restore(t)
            centers = data.geom_xpos[focus]
            low = np.minimum(low, (centers - radii).min(axis=0))
            high = np.maximum(high, (centers + radii).max(axis=0))
        span = max(
            (high[0] - low[0]) / aspect, (high[1] - low[1]) / aspect, high[2] - low[2]
        )
        for az in (45, 90, 135, 225, 270, 315):
            cam = mj.MjvCamera()
            cam.lookat[:] = (low + high) / 2
            cam.azimuth = az
            cam.elevation = -22
            cam.distance = (
                (0.65 if close else 1.15)
                * span
                / math.tan(math.radians(model.vis.global_.fovy / 2))
            )
            views[f"auto/{az}"] = cam
        return views

    def select(self, renderer, frames, protected, *, close, fixed):
        times = [i / self.args.fps for i in frames]
        views = self.candidates(times, close, fixed)
        scores = {name: [] for name in views}
        renderer.enable_segmentation_rendering()
        for frame, t in zip(frames, times):
            data = self.restore(t)
            for name, cam in views.items():
                renderer.update_scene(data, camera=cam)
                scores[name].append(
                    visibility(
                        renderer.render(), self.labels, close, frame in protected
                    )
                )
        renderer.disable_segmentation_rendering()
        # A great opening image must never hide a missed contact.
        ranks = {
            name: round(0.65 * min(v) + 0.35 * sum(v) / len(v), 6)
            if min(v) > 0
            else 0.0
            for name, v in scores.items()
        }
        best = max(ranks, key=ranks.get)
        if not ranks[best]:
            raise ValueError(
                f"No usable camera at all samples of frames {frames[0]}..{frames[-1]}. Check body names, occlusion and cameras."
            )
        cam = views[best]
        info = {"camera": best, "scores": ranks, "sample_frames": frames}
        if isinstance(cam, mj.MjvCamera):
            info["view"] = {
                "azimuth": cam.azimuth,
                "elevation": cam.elevation,
                "distance": cam.distance,
                "lookat": cam.lookat.tolist(),
            }
        return cam, info


def direct(args, folder):
    model = mj.MjModel.from_xml_path(str(args.scene))
    recording = load_poses(args.poses, model, 0)
    events = read_events(args.poses, recording[0], args.events, args.take)
    fps = args.fps
    scout = CameraScout(model, recording, args)
    travel, transfer = scout.displacement(events)
    shots = timeline(events, recording[0][-1], fps, transfer)
    start = shots[0][0]
    event_frames = {name: event_frame(t, fps) for name, t in events.items()}
    plan = {
        "fps": fps,
        "size": [args.width, args.height],
        "source_start_frame": start,
        "object": args.object,
        "fingers": args.fingers,
        "object_travel": float(travel),
        "event_source": "project" if args.events else "touching",
        "take": args.take,
        "events": {
            name: {"source_seconds": t, "output_frame": event_frames[name] - start}
            for name, t in events.items()
        },
        "shots": [],
    }
    protected = {i for k in event_frames.values() for i in (k - 1, k, k + 1)}
    scale = min(320 / args.width, 320 / args.height)
    w, h = max(1, round(args.width * scale)), max(1, round(args.height * scale))
    model.vis.global_.offwidth = max(w, model.vis.global_.offwidth)
    model.vis.global_.offheight = max(h, model.vis.global_.offheight)
    cameras = []
    stills = []
    with mj.Renderer(model, h, w, max_geom=max(10000, model.ngeom + 1024)) as renderer:
        for a, b, role in shots:
            frames = set(range(a, b, max(1, fps // 4))) | {b - 1}
            frames.update(i for i in protected if a <= i < b)
            cam, info = scout.select(
                renderer,
                sorted(frames),
                protected,
                close=role == "interaction",
                fixed=transfer and role == "outcome",
            )
            cameras.extend([cam] * (b - a))
            plan["shots"].append(
                dict(role=role, first=a - start, stop=b - start, **info)
            )
            for k in sorted(
                {a, b - 1, (a + b) // 2}
                | {v for v in event_frames.values() if a <= v < b}
            ):
                data = scout.restore(k / fps)
                renderer.update_scene(data, camera=cam)
                names = " ".join(n for n, v in event_frames.items() if v == k)
                stills.append(
                    (
                        Image.fromarray(renderer.render()),
                        f"{info['camera']}  #{k - start}  {names}",
                    )
                )
    cell = max(w, 320)
    sheet = Image.new(
        "RGB", (3 * cell, math.ceil(len(stills) / 3) * (h + 22)), "#15181c"
    )
    draw = ImageDraw.Draw(sheet)
    for i, (image, label) in enumerate(stills):
        x, y = i % 3 * cell, i // 3 * (h + 22)
        sheet.paste(image, (x + (cell - w) // 2, y))
        draw.text((x + 5, y + h + 3), label, fill="white")
    sheet.save(folder / "scout.jpg", quality=94)
    (folder / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    if not args.preview_only:
        encode(
            model,
            recording,
            folder / "cut.mp4",
            args.width,
            args.height,
            fps,
            start,
            cameras,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("poses", type=Path)
    parser.add_argument(
        "output", type=Path, help="New directory for plan, previews and movie"
    )
    parser.add_argument("--object", required=True, help="MJCF body name")
    parser.add_argument("--fingers", required=True, nargs=2, metavar=("LEFT", "RIGHT"))
    parser.add_argument(
        "--events", type=Path, help="JSON with contact, grasp and release in seconds"
    )
    parser.add_argument(
        "--take", type=int, default=1, help="One-based complete interaction number"
    )
    parser.add_argument(
        "--cameras", nargs="+", help="Restrict scouting to named MJCF cameras"
    )
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        parser.error("Choose a fresh output directory")
    if min(args.width, args.height, args.fps) < 1 or args.width % 2 or args.height % 2:
        parser.error("Use positive even dimensions and positive fps")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with TemporaryDirectory(dir=args.output.parent) as tmp:
            folder = Path(tmp) / "edit"
            folder.mkdir()
            direct(args, folder)
            folder.rename(args.output)
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))
    print(args.output)


if __name__ == "__main__":
    main()
