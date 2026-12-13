# Finish and delivery

## Edit

Work in integer frames. The total is the sum of shot lengths minus the overlap at each cut. At 30 fps the eight shots in the example sum to 2,028 frames. Seven 24-frame overlaps leave 1,860 frames, or 62 seconds. Use a smooth easing curve such as u²(3−2u) for a camera settling into a close view. Apply it to normalized animation time. Leave robot motion on its own clock.

For text over an existing cut, use the [scriptwriter brief and title workflow](titles.md). Retain the font license if distributing a font. Verify solver claims against the project documentation, including experimental limitations.

Pillow can draw anti-aliased text and masks over RGB frames. Feed RGB24 directly to FFmpeg at the declared frame rate, convert to BT.709 and encode H.264 with yuv420p. For large scenes keep the number of buffered frames bounded. Render blocks separately, log their durations and check encoder exit codes before reusing a clip. A missing MP4 moov atom often means a writer has not finished or was interrupted.

## Music

Choose a phrase and mark the first strong beat. For beat i use round(fps × (anchor + i × 60 / BPM)). Compute every frame from the anchor to avoid rounding drift. The example used an authorized local recording, 115 BPM, and 17 changes starting at 51.2 seconds. A short crossfade just ahead of the attack preserved the transient. Keep time for the natural ending. A shorter edit needs a new phrase edit rather than speeding up the music.

After checking both sources have the intended length, mux the clean picture and an already encoded AAC mix. Preserve the original sources.

```sh
ffmpeg -n -i picture.mp4 -i mix.m4a -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart master.mp4
ffmpeg -hide_banner -i master.mp4 -vn -af ebur128=peak=true -f null -
python scripts/inspect_video.py master.mp4 frames.jpg --times 1 2 3
```

Check the decoded AAC true peak for clipping. Compare video and audio durations, inspect first and last frames, and confirm audio continues through the last transition. The example measured about −16 LUFS integrated. Treat this as an example, not a delivery specification.

## Make a silent README loop

Take the approved, titled export so the loop shows the same text as the film. Use playback seconds from that export. The SpaceBench example pairs the failed approach at 1.10–10.70 s with the successful capture at 27.45–32.75 s. The two attempts are separate runs. Reset each clip's timestamps before joining them.

Run from the folder containing the 75 s `overview.mp4`. Write a fresh candidate and keep the full video private.

```sh
ffmpeg -n -v error -threads 1 -ss 1.10 -t 9.60 -i overview.mp4 \
  -threads 1 -ss 27.45 -t 5.30 -i overview.mp4 -filter_complex_threads 1 \
  -filter_complex "[0:v]setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];\
[v0][v1]concat=n=2:v=1:a=0,fps=10,scale=576:324:flags=lanczos,split[a][b];\
[a]palettegen=max_colors=144:stats_mode=diff[p];\
[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle[out]" \
  -map '[out]' -an -loop 0 preview.gif
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration preview.gif
```

Expect one GIF stream, 576 × 324, 149 frames and 14.9 s. For other films, preserve the source aspect ratio and choose excerpts that show the consequence of contact. Limit the selected duration and scale before generating the palette to keep memory use low.

## Make a README gallery

For a grid of small previews, use the clean master and put labels in the Markdown. Take times from that master. A retimed export with title cards runs on a different clock. Pick one recognizable action per loop, trim away adjacent dissolves and check the return from last frame to first. Never reverse a grasp to hide a cut.

The [SpaceBench gallery recipe](https://github.com/BrikHMP18/spacebench/blob/main/docs/trailer.md#readme-gallery) uses six 320 × 180 loops at 12 fps, about 5 MiB combined. Link each preview to its full run and give it action-specific alt text. Decode every GIF and check the combined download size before publishing.

## Review and handoff

- Look for black borders, frozen or duplicate frames, hard exposure jumps and obscured text. Check the decoded streams. A static shot can legitimately contain repeated frames.
- Include the decisive contact, release and motion away from the workpiece on the review sheet. Look at the same interval from all three sensors. Do not certify physics or task success from a montage.
- Save the frame list, camera IDs, pose cache schema and rates, model and code revisions, exact font, encoder flags, hashes of all input files and version information. Separate the shot renderer from the editor. Regenerate a candidate in a clean directory and verify it before replacing the master.
- Keep the clean master and the final export separately. Record how source times map to playback times. A short master can still drive a longer edit through retiming and title cards.
- When cleanup is requested, verify the current export and its inputs first. Keep the cue sheet, required fonts, audio sources, pose tracks, event logs and rebuild commands. Remove only superseded drafts, disposable previews and caches. Prefer recoverable removal for older cuts.
- If the user requests parallel work, assign separate owners for capture, edit, audio and verification. Agree on resolution, cadence, shot boundaries and directory ownership. Only one owner assembles and replaces the final output. Limit GPU concurrency.
