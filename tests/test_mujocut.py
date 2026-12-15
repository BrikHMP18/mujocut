import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills" / "mujocut" / "scripts"
sys.path.insert(0, str(SCRIPTS))
if sys.platform == "linux" and not os.environ.get("DISPLAY"):
    os.environ.setdefault("MUJOCO_GL", "egl")

import direct
import mujoco as mj
import render


def run(*cmd):
    return subprocess.check_output(cmd, text=True)


class MovieTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.scene = ROOT / "examples" / "pendulum.xml"

    def test_pose_clock(self):
        model = mj.MjModel.from_xml_path(str(self.scene))
        path = self.out / "poses.npz"
        for dtype in [np.float32, np.float64]:
            times = (np.arange(360) / 30).astype(dtype)
            np.savez(path, time=times, qpos=np.arange(len(times))[:, None])
            recording = render.load_poses(path, model, 359 / 30)
            data = mj.MjData(model)
            render.sample(model, data, recording, 359 / 30)
            self.assertAlmostEqual(data.qpos[0], 359)
            with self.assertRaisesRegex(ValueError, "cover"):
                render.load_poses(path, model, 359 / 30 + 1e-5)
        for bad in [[0, 0], [0, np.nan], [0, 2, 1], [1, 2]]:
            np.savez(path, time=bad, qpos=np.zeros((len(bad), 1)))
            with self.assertRaises(ValueError):
                render.load_poses(path, model, 1)

    def test_render_and_inspect(self):
        movie = self.out / "test.mp4"
        cmd = [
            sys.executable,
            SCRIPTS / "render.py",
            self.scene,
            movie,
            "--width",
            "320",
            "--height",
            "180",
            "--camera",
            "front",
            "--seconds",
            "1",
        ]
        run(*cmd)
        before = movie.read_bytes()
        self.assertNotEqual(
            subprocess.run(cmd, check=False, capture_output=True).returncode, 0
        )
        self.assertEqual(movie.read_bytes(), before)
        sheet = self.out / "sheet.png"
        log = run(
            sys.executable,
            SCRIPTS / "inspect_video.py",
            movie,
            sheet,
            "--times",
            "0.99",
            "0.501",
            "0.51",
            "0",
        )
        self.assertIn("0.99 s -> 0.967 s   #29", log)
        self.assertIn("0.501 s -> 0.500 s   #15", log)
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                movie,
                "-vf",
                "scale=400:225",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        frames = np.frombuffer(raw, dtype=np.uint8).reshape(30, 225, 400, 3)
        with Image.open(sheet) as im:
            for i, idx in enumerate([29, 15, 15, 0]):
                x, y = i % 3 * 400, i // 3 * 247
                np.testing.assert_array_equal(
                    np.asarray(im)[y : y + 225, x : x + 400], frames[idx]
                )

    def test_variable_rate_with_audio(self):
        movie = self.out / "uneven.mp4"
        run(
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=320x180:rate=10:duration=1",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=1",
            "-vf",
            "select='eq(n,0)+eq(n,1)+eq(n,7)+eq(n,9)'",
            "-fps_mode",
            "vfr",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            movie,
        )
        log = run(
            sys.executable,
            SCRIPTS / "inspect_video.py",
            movie,
            self.out / "vfr.png",
            "--times",
            "0.4",
            "0.7",
            "0.99",
        )
        self.assertIn("0.4 s -> 0.100 s   #1", log)
        self.assertIn("0.7 s -> 0.700 s   #2", log)
        self.assertIn("0.99 s -> 0.900 s   #3", log)

    def test_contact_evidence(self):
        t = np.arange(41) / 100
        touching = np.zeros((41, 2), dtype=bool)
        touching[1:3] = True  # incidental tap
        touching[9:21, 0] = True
        touching[10:21, 1] = True
        touching[17:19] = False  # brief dropout
        touching[28:35] = True
        takes = direct.interactions(t, touching)
        self.assertEqual(
            takes,
            [
                {"contact": 0.09, "grasp_candidate": 0.15, "release": 0.21},
                {"contact": 0.28, "grasp_candidate": 0.33, "release": 0.35},
            ],
        )
        self.assertEqual(direct.interactions(t[:24], touching[:24]), [])
        touching[:, 1] = False
        self.assertEqual(direct.interactions(t, touching), [])
        with self.assertRaisesRegex(ValueError, "binary"):
            direct.interactions(t, touching[:-1])
        with self.assertRaisesRegex(ValueError, "binary"):
            direct.interactions(t, np.full((len(t), 2), np.nan))

    def test_event_sources(self):
        archive = self.out / "log.npz"
        t = np.arange(21) / 10
        np.savez(archive, time=t, qpos=np.zeros((21, 1)))
        with self.assertRaisesRegex(ValueError, "Poses alone"):
            direct.read_events(archive, t, None, 1)
        events = self.out / "events.json"
        for bad in [
            [],
            {},
            {"contact": 0, "grasp": 0.1, "release": 3},
            {"contact": 0.2, "grasp": 0.1, "release": 1},
        ]:
            events.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                direct.read_events(archive, t, events, 1)
        events.write_text('{"release":1.9, "contact":1.4, "grasp":1.5}')
        evidence = direct.read_events(archive, t, events, 1)
        self.assertEqual(evidence["grasp"], 1.5)
        self.assertEqual(direct.event_frame(1.5 + 1e-14, 30), 45)
        self.assertEqual(direct.event_frame(1.501, 30), 46)
        with self.assertRaisesRegex(ValueError, "Frame rate"):
            direct.timeline(evidence, 2, 1)

    def test_pick_and_place(self):
        scene = ROOT / "examples" / "pick.xml"
        path = self.out / "episode.npz"
        run(sys.executable, ROOT / "examples" / "record_pick.py", path)
        with np.load(path) as raw:
            q = raw["qpos"]
            self.assertGreater(q[:, 6].max() - q[0, 6], 0.08)
            self.assertAlmostEqual(q[-1, 4], 0.11, delta=0.005)
            self.assertAlmostEqual(q[-1, 6], 0.025, delta=0.002)
            self.assertFalse(raw["touching"][-1].any())
            evidence = direct.interactions(raw["time"], raw["touching"])[0]
        folder = self.out / "film"
        cmd = [
            sys.executable,
            SCRIPTS / "direct.py",
            scene,
            path,
            folder,
            "--object",
            "block",
            "--fingers",
            "left",
            "right",
            "--width",
            "320",
            "--height",
            "180",
        ]
        failed = subprocess.run(
            [*cmd, "--cameras", "side"], check=False, capture_output=True, text=True
        )
        self.assertIn("No usable camera", failed.stderr)
        self.assertFalse(folder.exists())
        run(*cmd)
        plan = json.loads((folder / "plan.json").read_text())
        self.assertEqual(plan["event_source"], "touching")
        with Image.open(folder / "scout.jpg") as sheet:
            sheet.verify()
        shots = plan["shots"]
        self.assertEqual(
            [s["role"] for s in shots], ["approach", "interaction", "outcome"]
        )
        self.assertEqual(shots[1]["scores"]["side"], 0)
        self.assertEqual(shots[1]["camera"], "tracking")
        self.assertNotEqual(shots[0]["camera"], shots[1]["camera"])
        pos = 0
        for shot in shots:
            self.assertEqual(pos, shot["first"])
            self.assertGreater(shot["stop"], pos)
            pos = shot["stop"]
        for key, t in evidence.items():
            event = plan["events"][key]
            self.assertEqual(event["source_seconds"], t)
            k = event["output_frame"] + plan["source_start_frame"]
            self.assertLess((k - 1) / 30, t)
            self.assertGreaterEqual(k / 30, t)
            shot = shots[2] if key == "release" else shots[1]
            self.assertTrue({k - 1, k, k + 1} <= set(shot["sample_frames"]))
        self.assertAlmostEqual(plan["object_travel"], 0.22, delta=0.003)
        self.assertNotIn("tracking", shots[2]["scores"])
        # The decoded edit should show motion across the world frame.
        pixels = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                folder / "cut.mp4",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        frames = np.frombuffer(pixels, dtype=np.uint8).reshape(-1, 180, 320, 3)

        def block_x(frame):
            r, g, b = np.moveaxis(frame, 2, 0)
            y, x = np.where((r > 180) & (g < 130) & (b < 80))
            self.assertGreater(len(y), 60)
            return x.mean()

        self.assertGreater(block_x(frames[-1]) - block_x(frames[shots[2]["first"]]), 60)
        probe = json.loads(
            run(
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                folder / "cut.mp4",
            )
        )
        stream = probe["streams"][0]
        self.assertEqual(int(stream["nb_read_frames"]), pos)
        self.assertEqual(stream["avg_frame_rate"], "30/1")
        self.assertEqual(stream["codec_name"], "h264")
        self.assertEqual(stream["pix_fmt"], "yuv420p")
        # Check that trusted times override the flags and change the trim.
        events = self.out / "events.json"
        events.write_text('{"contact":1.5,"grasp":1.6,"release":2.92}')
        preview = self.out / "preview"
        cmd[4] = preview
        run(*cmd, "--events", events, "--preview-only", "--cameras", "wide")
        alternate = json.loads((preview / "plan.json").read_text())
        self.assertEqual(alternate["source_start_frame"], 15)
        self.assertEqual(alternate["events"]["grasp"]["output_frame"], 33)
        self.assertTrue(all(s["camera"] == "wide" for s in alternate["shots"]))
        self.assertFalse((preview / "cut.mp4").exists())


if __name__ == "__main__":
    unittest.main()
