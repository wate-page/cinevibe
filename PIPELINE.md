# CineVibe daily pipeline

CineVibe is a Sri Lankan Facebook page (Buffer channel id `6b0dc1728541f09ecbfa2b30`,
organization "My organization" `6adb2e3a79a82670835a5497`, timezone Asia/Colombo).
It publishes Sinhala-narrated recap reels and longer recap videos cut from the movies
and series in the owner's PC folder `C:\Users\User\Documents\videos`.
Finished files are also saved to `C:\Users\User\Documents\cinevibe`.

## Rules
- Narration: Sinhala, realistic neural voice `si-LK-SameeraNeural` (edge-tts). Original sound ducked to ~15%.
- Reel: vertical 1080x1920, 15-30 s (never over 30 s), short Sinhala captions burned in, hook line on top.
- Long post: 10-15 min, 1280x720 landscape, Sinhala narration + captions, file under 95 MB (GitHub limit 100 MB).
- Every post: Sinhala description, call to Follow and Share, 8-12 relevant hashtags
  (#CineVibe #SinhalaMovieExplain #MovieRecapSinhala + show-specific + #SriLanka #fbreels for reels).
- Every video needs a thumbnail (best frame + Sinhala title text) saved next to it in `thumbnails/`.
- Never repeat a scene: check `jobs/*/script.json` segments before choosing.
- Work through one show at a time in story order (episode by episode), so viewers follow a series.
- Publish times come from `schedule.json` for that weekday (Buffer `customScheduled`, dueAt with +05:30).
- Buffer free plan allows 10 scheduled posts at a time - check the queue first.

## Steps (daily run)
1. On the PC (device_bash), pick the next scenes; find them with frame contact sheets (`ffmpeg -ss T -frames:v 1` per sample, tile) and read the sheet.
2. Cut on the PC: vertical reel with blurred background (see filter in `tools/cut.sh`), long post at 720p.
3. Stage the cut to the cloud workspace, write `jobs/<date>_<show>_<type>/script.json`, run
   `python3 tools/render.py JOB BASE OUT` (needs edge-tts and network access to speech.platform.bing.com).
4. Copy finals to `reels/` or `posts/`, thumbnails to `thumbnails/`, commit and push to `wate-page/cinevibe` (main).
5. Create the Buffer post with video url `https://raw.githubusercontent.com/wate-page/cinevibe/main/<path>`,
   facebook type `reel` or `post`, the description from script.json, scheduled at today's slot.
6. Write the final mp4 back to `C:\Users\User\Documents\cinevibe` too. Set job status to `scheduled`.

## Weekly analysis (Monday)
Pull the last 7 days of CineVibe posts with metrics from Buffer (list_posts includeMetrics + get_aggregated_post_metrics),
rank by views/reach and engagement per hour-of-day and weekday, check follower trend if available,
rewrite `schedule.json` slots (different times per day are fine), and log the summary to `reports/<date>.md`.
