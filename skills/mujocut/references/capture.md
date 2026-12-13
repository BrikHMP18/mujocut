# Capture and replay

## Setup

Use a local Python environment. On Ubuntu with system Python, install FFmpeg, venv and EGL if missing, then create a virtual environment in the working project.

```sh
sudo apt-get install ffmpeg python3-venv libegl1
python3 -m venv .venv
. .venv/bin/activate
python -m pip install mujoco numpy pillow
python -c 'import mujoco, numpy, PIL; print(mujoco.__version__, numpy.__version__, PIL.__version__)'
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -encoders | grep libx264
```

Use an existing project lockfile for an established simulation. On a headless Linux machine with an EGL driver set `MUJOCO_GL=egl` before importing MuJoCo. Use the default platform renderer on a desktop where it works. Test one second before a long render. Limit CPU threads and simultaneous GPU contexts on a shared workstation.

From the skill folder, with an existing local model and fresh output paths, run

```sh
python scripts/render.py scene.xml preview.mp4 --seconds 3 --fps 30 --width 1280 --height 720
python scripts/inspect_video.py preview.mp4 preview.jpg --times 0.2 1 2
```

Add `--camera name` to choose a fixed or body-mounted MJCF camera. The default is the first MJCF camera, then the free view if none exist. This basic mode advances the model from reset without external actions. Uncontrolled arms can fall. For robot demonstrations capture a real rollout first.

## Recording contract

Store immutable copies after each physics step, including state zero. For an ordinary rigid-body replay, write a NumPy archive with `np.savez("episode.npz", time=times, qpos=poses)`. Use a strictly increasing array of seconds starting at zero, and a matching matrix of shape (frames, model.nq). Copy arrays as you record them. Run

```sh
python scripts/render.py scene.xml take.mp4 --poses episode.npz --seconds 3 --camera top
```

Use the same model, joint order, initial state and asset versions. The helper interpolates adjacent poses in joint tangent space and calls forward kinematics. It cannot recover contacts, torques, score or controller actions from qpos. For a mocap target, flex scene, hidden objects, changing equality constraints, materials, camera parameters or task-managed visibility, use the original project adapter and record the additional state. Never interpolate across resets or object recycling.

## Synchronized views

Set the state once per source timestamp. Restore mocap and visibility before calling `mj_forward`. For each camera, call `renderer.update_scene(data, camera=name)`, then copy the RGB result. Render all views before the next physics step. Use separate renderers for different aspect ratios. Keep native viewpoints separate from any cinematic colour treatment. Save an index of source timestamps.

In the folding example, for output frame k below 81, source time was 3.65 + k/30 seconds. From frame 81 onward, it was 10.65 + (k−81)/30. All cameras cut on the same frame. Screw sorting used 1.45 + k/30. Both sampled the nearest 200 Hz state. A continuous second clock for insets would have shown the wrong grasp.

When debugging shake, compare the workpiece axis in gripper coordinates at each solver step, inspect contact pairs and measure the swing while the hand waits. If the simulation is stable but the movie jumps, check repeated timestamps, dropped frames, quaternion interpolation and camera clipping before changing anything else.
