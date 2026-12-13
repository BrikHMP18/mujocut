# MuJoCut

An Agent Skill for making robotics videos from MuJoCo simulations and recorded trajectories. Choose a camera, keep contact and release in view, then check the edit against the replay.

![DeployBench industrial manipulation scenes rendered in MuJoCo](examples/deploybench.gif)

*Silent excerpt from DeployBench. The skill includes a small renderer and a video inspection tool. The full production uses project-specific replays and editing.*

## Use it with an agent

From the robotics project where you want the skill, run the [Skills CLI](https://github.com/vercel-labs/skills) with Node.js 22.20 or later. Select either client or install both.

```sh
npx skills add BrikHMP18/mujocut --skill mujocut --agent codex claude-code
```

In **Codex** invoke `$mujocut`. In **Claude Code** invoke `/mujocut`. Try this request with a scene and trajectory you already have.

> Make a 12-second demo from scene.xml and replay.npz. Start wide enough to see where the part goes. Cut to the wrist at contact, then hold the wide shot long enough to see the fingers withdraw. Show me three frames before the final encode.

See [agent setup and parallel work](docs/setup.md#connect-an-agent) for CLI installation, manual setup, skill discovery, and a sample brief for subagents.

## Try it locally

The scripts work without an agent. Start with Python 3.11 or newer and FFmpeg with `libx264` and `ffprobe`. For platform-specific commands, headless Linux, and optional fonts, see [environment setup](docs/setup.md).

```sh
git clone https://github.com/BrikHMP18/mujocut.git
cd mujocut
python3 -m venv .venv
. .venv/bin/activate
python -m pip install mujoco numpy pillow
```

On a headless Linux machine with EGL, run `export MUJOCO_GL=egl` before rendering.

```sh
python skills/mujocut/scripts/render.py examples/pendulum.xml output/pendulum.mp4 \
  --camera front --seconds 3 --fps 30
python skills/mujocut/scripts/inspect_video.py output/pendulum.mp4 output/sheet.jpg \
  --times 0.2 1 2
```

Open `output/pendulum.mp4` and `output/sheet.jpg`. Expect a three-second silent H.264 clip at 1280 × 720 and a strip of three timestamped frames. Both commands require fresh output paths.

For a recorded rigid-body shot, add `--poses replay.npz` to the render command. Supply `time[N]` in seconds starting at zero and `qpos[N, model.nq]` in the model's joint order. The sample times must cover the last requested frame. Use your project's replay adapter for mocap, deformable geometry or runtime changes in visibility.

[Directing and rendering workflow](skills/mujocut/SKILL.md) · [Installation and troubleshooting](docs/setup.md)

## License

The code, skill, XML example and documentation are available under the [MIT License](LICENSE). The license excludes [the DeployBench GIF](examples/deploybench.gif) and the soundtrack of the original film. The GIF is silent. No music is distributed with MuJoCut.
