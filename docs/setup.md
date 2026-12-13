# Setup

Choose the parts you need. Local rendering uses Python, MuJoCo and FFmpeg. The agent integration is optional. Run the shell examples from a clone of MuJoCut unless a step specifies another project.

## Python and MuJoCo

Use Python 3.11 or later. On Debian or Ubuntu, install the [venv package](https://packages.debian.org/stable/python3-venv) if your Python cannot create environments. If you have [uv](https://docs.astral.sh/uv/getting-started/installation/), it can provision [Python 3.12](https://docs.astral.sh/uv/guides/install-python/) and an isolated environment directly.

```sh
uv venv --python 3.12 --seed .venv
. .venv/bin/activate
python -m pip install mujoco numpy pillow
python -c 'import mujoco, numpy, PIL; print(mujoco.__version__, numpy.__version__, PIL.__version__)'
```

Alternatively, replace the first command with `python3 -m venv .venv`. In Windows PowerShell use `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`. Activate the same environment in any terminal that runs the scripts.

For an existing simulation, preserve that project's pinned environment. The [MuJoCo Python package](https://mujoco.readthedocs.io/en/stable/python.html) provides the simulation and rendering APIs. [NumPy](https://numpy.org/install/) handles trajectories and [Pillow](https://pillow.readthedocs.io/en/stable/installation/basic-installation.html) creates the review sheet.

## FFmpeg and graphics

Install the system executables. The [Debian FFmpeg package](https://packages.debian.org/stable/ffmpeg) and [Homebrew formula](https://formulae.brew.sh/formula/ffmpeg) include both tools. Windows users can select a build from the [FFmpeg downloads page](https://ffmpeg.org/download.html) and add its `bin` directory to PATH.

```sh
# Debian or Ubuntu
sudo apt-get update
sudo apt-get install ffmpeg python3-venv
```

```sh
# macOS with Homebrew
brew install ffmpeg
```

Verify both tools and look for the `libx264` encoder.

```sh
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -encoders | grep libx264
```

On Windows, use `findstr libx264` in place of `grep libx264`. A Python FFmpeg wrapper alone cannot satisfy these checks.

For a desktop session, try the default OpenGL backend first. For headless Linux with EGL-capable drivers, set the [MuJoCo backend](https://github.com/google-deepmind/mujoco/blob/main/python/mujoco/rendering/classic/gl_context.py) before Python imports MuJoCo.

```sh
export MUJOCO_GL=egl
python skills/mujocut/scripts/render.py examples/pendulum.xml output/egl-test.mp4 \
  --camera front --seconds 1 --width 640 --height 360
```

If EGL initialization fails, check that the process can access the graphics device and driver libraries. Linux systems with Mesa's OSMesa library installed can try `export MUJOCO_GL=osmesa` in a fresh process for software rendering. Use `unset MUJOCO_GL` to return to automatic selection.

The [three-second check](../README.md#try-it-locally) ran on Linux with Python 3.12.3, MuJoCo 4.1.0, NumPy 2.5.5, Pillow 13.0.0, EGL and FFmpeg 6.1.1. Verify your own output with [ffprobe](https://ffmpeg.org/ffprobe.html).

```sh
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,width,height,pix_fmt,nb_frames,duration \
  -of json output/pendulum.mp4
```

Expect `h264`, 1280 × 720, `yuv420p`, 90 frames and 3 seconds.

## Optional typography

The DeployBench example uses [Space Grotesk](https://fonts.google.com/specimen/Space+Grotesk). The renderer exports a clean shot. For titles in your own edit, download the variable font to a local asset directory and check that Pillow can open it.

```sh
mkdir -p output/fonts
curl -fL 'https://raw.githubusercontent.com/google/fonts/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf' \
  -o output/fonts/SpaceGrotesk.ttf
python -c 'from PIL import ImageFont; print(ImageFont.truetype("output/fonts/SpaceGrotesk.ttf", 44).getname())'
```

Record the font revision or checksum with the edit. Include the [font license](https://github.com/google/fonts/blob/main/ofl/spacegrotesk/OFL.txt) when redistributing the file.

## Connect an agent

### Codex

Follow the [Codex CLI installation guide](https://developers.openai.com/codex/cli). On macOS or Linux, run the installer, then launch the CLI from the project directory.

```sh
curl -fsSL https://chatgpt.com/codex/install.sh | sh
codex --version
codex
```

Sign in when prompted. Start Codex in the project containing the skill. Check `/skills`, then type `$mujocut` followed by the brief. Restart the session if the new entry has not appeared.

### Claude Code

Use the [Claude Code quickstart](https://code.claude.com/docs/en/quickstart) for your platform. These commands install and launch the macOS or Linux client.

```sh
curl -fsSL https://claude.ai/install.sh | bash
claude --version
claude
```

Sign in and open the project. Type `/mujocut` followed by the brief. In either client, make the simulation's Python executable or virtual environment explicit if the agent runs in a different shell.

### Discovery and manual installation

The [Agent Skills specification](https://agentskills.io/specification) defines the skill folder. Each client decides where to discover it. This checkout uses relative symlinks to a single [source directory](../skills/mujocut).

| Client | Within a project | Across projects | Invocation |
|---|---|---|---|
| [Codex](https://developers.openai.com/codex/skills) | `.agents/skills/mujocut` | `~/.agents/skills/mujocut` | `$mujocut` |
| [Claude Code](https://code.claude.com/docs/en/skills#choose-where-skills-load) | `.claude/skills/mujocut` | `~/.claude/skills/mujocut` | `/mujocut` |

The checkout also exposes `.codex/skills/mujocut` for clients scanning the Codex project configuration directory. [Codex keeps the user-level `$CODEX_HOME/skills` path for compatibility](https://github.com/openai/codex/blob/e783d554bf5d22ceae0503ac223119072b65203e/codex-rs/ext/skills/src/host_roots.rs#L142-L167). Prefer `.agents/skills` for new Codex installs.

For another project, use the [Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) command in the README or copy the complete `skills/mujocut` directory to one of the destinations above. Keep its `scripts`, `references` and `agents` folders together. A checkout without symlink support can use the same copy method in the target project. For other Agent Skills clients, use the client's documented directory and invocation syntax.

### Parallel production

If the video is already cut, give one scriptwriter the [timed copy brief](../skills/mujocut/references/titles.md). The lead prepares the font and audio while the writer works, then overlays all lines in one encode. This path needs no simulation or GPU renderer.

For a larger film, explicitly request [Codex subagents](https://developers.openai.com/codex/subagents) or [Claude Code subagents](https://code.claude.com/docs/en/sub-agents). A single agent is enough for the pendulum example. Give every worker the same skill path and replay identity, and give each one a distinct output directory.

> Use MuJoCut to make a ten-second cut from the supplied episode. Delegate two tasks in parallel. Have one agent read the event log and save the contact, release and withdrawal times to output/events/. Have the second inspect the available cameras and render low-resolution candidate angles to output/views/. Keep physics and controller settings unchanged. Wait for both reports. As lead, select the angles that show release clearly, render the final cut yourself, and inspect the transitions. Save the frame ranges, camera names and checks under output/final/.

Only the camera worker needs the renderer during scouting. Keep full-resolution renders sequential on a shared GPU. In Codex CLI, `/subagents` shows running workers. Claude Code can delegate to a built-in subagent directly. Save reusable project-specific roles in `.claude/agents/` if you need them.
