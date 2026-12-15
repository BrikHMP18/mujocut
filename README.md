# MuJoCut

An Agent Skill for making robotics videos from MuJoCo simulations and recorded trajectories. Scout cameras, cut around recorded contacts and check the result against the replay.

![DeployBench industrial manipulation scenes rendered in MuJoCo](examples/deploybench.gif)

*Silent excerpt from DeployBench. The [tabletop example](#automatic-pick-and-place-edit) below runs end to end with the bundled tools. The full production uses project-specific replays and editing.*

## Use it with an agent

From the robotics project where you want the skill, run the [Skills CLI](https://github.com/vercel-labs/skills) with Node.js 22.20 or later. Select either client or install both.

```sh
npx skills add BrikHMP18/mujocut --skill mujocut --agent codex claude-code
```

In **Codex** invoke `$mujocut`. In **Claude Code** invoke `/mujocut`. Try this request with a scene and trajectory you already have.

> Make a 12-second demo from scene.xml and replay.npz. Start wide enough to see where the part goes. Cut to the wrist at contact, then hold the wide shot long enough to see the fingers withdraw. Show me three frames before the final encode.

## Automatic pick-and-place edit

This example uses a Cartesian gripper to pick up a block, move it to the green target and let go. The block is a free body. The controller drives the gripper and records the two finger contacts at every physics step.

From the repository root, use the [local environment](#try-it-locally) and fresh output paths.

```sh
python examples/record_pick.py output/pick.npz
python skills/mujocut/scripts/direct.py examples/pick.xml output/pick.npz output/preview \
  --object block --fingers left right --preview-only
```

Open `output/preview/scout.jpg`. Check that the fingers stay visible around contact and the wide view shows the transfer. For the full edit, run

```sh
python skills/mujocut/scripts/direct.py examples/pick.xml output/pick.npz output/film \
  --object block --fingers left right
python skills/mujocut/scripts/inspect_video.py output/film/cut.mp4 output/review.jpg \
  --times 0.94 0.97 1 1.5 2 2.94 3.2 3.5 3.8
```

The output includes a silent H.264 cut, preview sheet and `plan.json` with camera scores, source times and output frames. Two fingers touching an object mark a possible grasp. Check the lift, transfer and release against the recorded poses. To use your own episode, see the [event format and camera options](skills/mujocut/references/capture.md#automatic-cut).

## Edit a finished cut

![SpaceBench orbital approach, a missed intercept and a successful capture](examples/spacebench.gif)

*Silent 14.9-second excerpt from [SpaceBench](https://github.com/BrikHMP18/spacebench). The first line sets up the approach. The next line appears as contact sends the vehicle spinning. The second attempt shows the expert matching its motion.*

Try this request with a clean master and a shot list.

> Use MuJoCut with one scriptwriter subagent. Have the writer return timed lines and screen positions from the shot list. Keep the gripper and contact visible. Apply the titles to the clean master in one pass and keep the audio intact.

See the [scriptwriter brief and overlay example](skills/mujocut/references/titles.md) for the SpaceBench timing and type sizes. The [GIF recipe](skills/mujocut/references/finish.md#make-a-silent-readme-loop) reproduces this excerpt from the finished film.

## Agent setup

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

## Tests

Run `python -m unittest discover -s tests -v` in the rendering environment. The suite simulates the pick, checks contact handling and camera selection, decodes the edit and compares review images with the source frames. It also covers irregular frame timing, audio, partial trajectories and float32 clocks.

## License

The code, skill, XML examples and documentation are available under the [MIT License](LICENSE). The license excludes the [DeployBench GIF](examples/deploybench.gif), the [SpaceBench GIF](examples/spacebench.gif) and the original soundtracks. Both GIFs are silent. No music is distributed with MuJoCut.
