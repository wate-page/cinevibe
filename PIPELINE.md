# CineVibe daily pipeline

CineVibe is a Sri Lankan Facebook page (Buffer channel id `6b0dc1728541f09ecbfa2b30`,
organization "My organization" `6adb2e3a79a82670835a5497`, timezone Asia/Colombo).
It publishes Sinhala-narrated recap reels and longer recap videos cut from the movies
and series in the owner's PC folder `C:\Users\User\Documents\videos`.
Finished files are also saved to `C:\Users\User\Documents\cinevibe`.

## Rules
- START DATE: automatic daily runs begin on 2026-12-02 (Asia/Colombo). A run on 2026-12-01 must stop at once and only report that it skipped (that day is the owner's review day).
- Narration: Sinhala, Google AI Studio TTS, voice **Kore** (same voice as E Positive), model `gemini-2.5-flash-preview-tts`,
  generated in the Claude app's built-in browser at https://aistudio.google.com/u/1/generate-speech?model=gemini-2.5-flash-preview-tts
  (account /u/1; the thilan87189 account returns 403 / needs a paid key). Download the WAVs into the job's `voice/` folder:
  reel = one WAV per line `voice/l{i}.wav`; long post = a few WAVs per story section listed in script.json `parts`
  (`{"wav": "voice/p0.wav", "lines": [...]}`). Set `"tts": "aistudio", "voice": "Kore"` in script.json.
  edge-tts `si-LK-SameeraNeural` is only the fallback. Original sound fully MUTED - narration is the only audio.
- Editing: short shots of 2-5 s, each with a slow push-in zoom (`tools/cut.sh` does this).
- Reel: vertical 1080x1920, 15-30 s (never over 30 s), short Sinhala captions burned in, hook line on top.
- Long post: 10-15 min, 1280x720 landscape, Sinhala narration + captions, file under 95 MB (GitHub limit 100 MB).
- Every post: Sinhala description, call to Follow and Share, 8-12 relevant hashtags
  (#CineVibe #SinhalaMovieExplain #MovieRecapSinhala + show-specific + #SriLanka #fbreels for reels).
- Every video needs a thumbnail (best frame + Sinhala title text) saved next to it in `thumbnails/`.
- Never repeat a scene: check `jobs/*/script.json` segments before choosing.
- Work through one show at a time in story order (episode by episode), so viewers follow a series.
- Publish immediately when the run finishes (Buffer mode `shareNow`) - the run itself is timed at the best slot. `schedule.json` records the best slots found by the weekly analysis.
- Buffer free plan allows 10 scheduled posts at a time - check the queue first.

## Steps (daily run)
1. On the PC (device_bash, 2 slow cores, 180 s per call), pick the next scenes; find them with frame contact sheets (one `ffmpeg -ss T -i SRC -frames:v 1` per sample, then tile) and read the sheet.
2. On the PC only stream-copy the raw range: `ffmpeg -ss A -t B -i SRC -map 0:v:0 -c copy -map_chapters -1 raw.mkv` (seconds, fast). The copy starts at the keyframe before A: offset = A - (raw duration - B).
3. Stage raw.mkv to the cloud workspace and run `bash tools/cut.sh raw.mkv base.mp4 reel|post START:DUR ...` there (times relative to raw.mkv), write `jobs/<date>_<show>_<type>/script.json`, run
   `python3 tools/render.py JOB BASE OUT` (uses the AI Studio WAVs in JOB/voice; edge-tts only as fallback).
4. Copy finals to `reels/` or `posts/`, thumbnails to `thumbnails/`, commit and push to `wate-page/cinevibe` (main).
5. Create the Buffer post with video url `https://raw.githubusercontent.com/wate-page/cinevibe/main/<path>`,
   facebook type `reel` or `post`, schedulingType automatic, mode `shareNow`, text = description from script.json.
6. Write the final mp4 back to `C:\Users\User\Documents\cinevibe` too. Set job status to `published` with the Buffer post id. Also make a thumbnail (best frame + Sinhala title) and pass it as the video thumbnail where Buffer allows.

## Weekly analysis (Monday)
Pull the last 7 days of CineVibe posts with metrics from Buffer (list_posts includeMetrics + get_aggregated_post_metrics),
rank by views/reach and engagement per hour-of-day and weekday, check follower trend if available,
rewrite `schedule.json` slots (different times per day are fine), and log the summary to `reports/<date>.md`.
