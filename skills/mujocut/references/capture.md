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

## Automatic cut

Use `scripts/direct.py` for one object and two fingers with distinct MJCF **body** names. Each name includes its descendant geoms. Confirm model identity, body names and the recording contract above. Use the project adapter if restoring these poses alone gives the wrong image.

Choose one source of event evidence.

- **Physics samples.** Include a binary `touching[N,2]` in the pose archive. Each column records actual contact between one finger and the object at the corresponding pose. Record at physics rate, without gaps or resets. Match the contact state to the pose, for example by refreshing derived state with `mj_forward` on a separate recording copy. Exclude proximity-only pairs. The first touch starts a sequence. After 50 ms of continuous bilateral contact the script marks `grasp_candidate`. A release starts at the first clear sample with at least 50 ms clear afterwards. A shorter interruption stays in the same sequence. Use `--take 2` for the second complete sequence. A pinch can slip. Check the object against the gripper and the landing surface before claiming success.
- **Project events.** Pass `--events events.json` with one verified set of source seconds, for example `{"contact": 1.25, "grasp": 1.41, "release": 3.65}`. This overrides contact inference. Never fabricate event times from qpos. Without either source, render a named camera and review the replay manually.

From the skill directory, replace the body names with those in the model.

```sh
python scripts/direct.py scene.xml episode.npz preview --object part --fingers pad_l pad_r --preview-only
python scripts/direct.py scene.xml episode.npz final --object part --fingers pad_l pad_r
python scripts/inspect_video.py final/cut.mp4 check.jpg
```

Use fresh output directories. Keep the same options for preview and final. Set `--width`, `--height` and `--fps` for the delivery format. To limit the search to existing cameras, add e.g. `--cameras front wrist`. Otherwise six fixed viewpoints around the motion compete with the scene cameras. The script scores low-resolution segmentation masks for visible area, centering, edge clearance and finger visibility. It samples roughly four times a second plus the event frames and neighbors. The close view and event samples require both fingers to be visible. A zero score rejects the view. If every view fails, check the body mapping and supply a clearer camera or use a manual edit.

For a long enough transfer, the edit returns to a fixed view after the pickup so the viewer can see the object move across the workspace. The heuristic compares the displacement of the mean object geom position between contact and release with the largest object geom diameter. `--cameras` takes precedence over the fixed-view preference.

Inspect `scout.jpg` for screen direction, cut continuity, finger occlusion and the final resting place. A high score cannot rule out an obstruction between samples. The silent `cut.mp4` keeps a continuous source clock with about one second of context on each side when available. For longer withdrawals use a manual cut.

In `plan.json`, shot bounds `[first, stop)` and event `output_frame` use zero-based output frames. The first output frame at or after each event is marked. Source time for output frame k is `(source_start_frame + k) / fps`. Camera sample indices are source frames. For final review pass playback seconds `k / fps` to `inspect_video.py --times` for the marked frames and their neighbors. The sheet labels the actual displayed frame number and presentation time relative to the first video frame.

## Synchronized views

Set the state once per source timestamp. Restore mocap and visibility before calling `mj_forward`. For each camera, call `renderer.update_scene(data, camera=name)`, then copy the RGB result. Render all views before the next physics step. Use separate renderers for different aspect ratios. Keep native viewpoints separate from any cinematic colour treatment. Save an index of source timestamps.

In the folding example, for output frame k below 81, source time was 3.65 + k/30 seconds. From frame 81 onward, it was 10.65 + (k−81)/30. All cameras cut on the same frame. Screw sorting used 1.45 + k/30. Both sampled the nearest 200 Hz state. A continuous second clock for insets would have shown the wrong grasp.

When debugging shake, compare the workpiece axis in gripper coordinates at each solver step, inspect contact pairs and measure the swing while the hand waits. If the simulation is stable but the movie jumps, check repeated timestamps, dropped frames, quaternion interpolation and camera clipping before changing anything else.
