# CineVibe daily pipeline

CineVibe is a Sri Lankan Facebook page (Buffer channel id `6b0dc1728541f09ecbfa2b30`,
organization "My organization" `6adb2e3a79a82670835a5497`, timezone Asia/Colombo).
It publishes Sinhala-narrated recap reels and longer recap videos cut from the movies
and series in the owner's PC folder `C:\Users\User\Documents\videos`.
Finished files are also saved to `C:\Users\User\Documents\cinevibe`.

## Rules
- REELS + SUMMARY POSTS (owner, 15 Dec 2026): 19 extra Facebook reels in the week 14-20 Dec, ALL from Hijack (the current show), on top of the
  daily Part 1 + Part 2: 3 made on 15 Dec, then 3 a day 16-19 Dec and 4 on Sun 20 Dec, at schedule.json reel1/reel2/reel3 (12:35/17:45/19:15; a 4th at 21:30).
  Reel = vertical 1080x1920, 20-30 s, 9-11 shots of 2.4 s (`cut.sh ... reel START+0.8:2.4`, START = contact-sheet label), one Kore take (voice/p0.wav,
  atempo <= 1.15 to fit), render.py, hook on top, clean captions, last line "CineVibe Follow කරන්න, Share කරන්න!" + when the next part airs.
  Use Hijack scenes NOT in any jobs/*/script.json segments (unused stretches of recapped episodes, side stories: Dubai house, Kai, Marsha/Daniel, COBR, passengers).
  Facebook ONLY (Buffer type "reel", #reels #fbreels), no YouTube Shorts. jobs/<date>_hijack_eNN_<name>_reel. Gore check every shot at 2 fps.
  SUMMARY POST: the day after a series' (or film's) LAST part goes out, post a readable Sinhala story summary at schedule.json `summary` (10:30):
  `python3 tools/summary_cards.py jobs/<date>_<show>_summary/cards.json OUT` -> 5-6 cards (1080x1350, frame + yellow title + 3-5 Sinhala sentences, k/n),
  first card = what the show is, middle = the story in order, last = the ending + Follow/Share; push the cards and create ONE Buffer facebook "post" with
  all cards as image assets ({"image":{"url":raw URL,"metadata":{"altText":...}}}) and a caption telling the whole story in 3-4 short Sinhala paragraphs + hashtags.
  No nudity/gore in card frames. Chernobyl's was posted 15 Dec; Hijack's goes out on 17 Dec (E07 ends 16 Dec), then each later show when it ends.
- DAILY (owner, 5 Dec 2026, from 6 Dec): NO REEL any more (but see REELS above for 14-20 Dec). Every MORNING make TWO EPISODE PARTS (Part 1 + Part 2, each 5-10 min) from ONE episode
  and SCHEDULE both in Buffer + Sonap at that day's `schedule.json` slots `part1` / `part2` (mode `customScheduled`, never `shareNow`).
  Each part is a Sinhala narrated RECAP: short zoomed shots picked from the episode + Sinhala narration + captions, original sound muted.
  Skip the less important scenes (side talk, slow stretches, repeats) so the two parts follow the main story in order. Never upload the episode or long unchanged stretches.
- Narration: Sinhala, Google AI Studio TTS, voice **Kore** (same voice as E Positive; owner approved), model `gemini-2.5-flash-preview-tts`,
  in the Claude app's built-in browser (mcp__remote-devices__Claude_Browser__*) at
  https://aistudio.google.com/u/1/generate-speech?model=gemini-2.5-flash-preview-tts (account /u/1 - the default account returns 403 / needs a paid key).
  Scene box: "A Sri Lankan storyteller narrating a dramatic, suspenseful movie recap in natural spoken Sinhala, clear and steady pace."
  One request per reel (all lines) and one per recap section; `tools/aistudio_helper.js` runs + downloads (wait >=60 s between same-length texts so sizes differ in minute names). Kore speaks ~11-12 Sinhala chars/s.
  WAVs download to C:\Users\User\Downloads as "Generated Audio <Month> <D>, <YYYY> - <h>_<mm><AM|PM>.wav" (same minute -> " (1)", " (2)").
  NOTE (3 Dec): with the Browser pane hidden / PC locked, downloads did NOT reach Downloads until the owner showed the pane (Ctrl+Shift+B) and saved them; check Downloads right after the first request and ask the owner early if nothing lands.
  FALLBACK (5 Dec): if downloads don't land (pane hidden), keep each take as a blob in the page, encode it with WebCodecs AudioEncoder (opus 24 kHz, 64 kbps,
  length-prefixed packets, base64) and return `'CVO|<key>|0|'+b64+'|END|'+'~'*pad` (>=205k chars, <=~255k) from javascript_tool: the result is saved to
  the session's tool-results file; `python3 tools/opus_assemble.py OUTDIR '{"s0":{"packets":N}}'` rebuilds Ogg Opus -> WAV. No owner action needed.
  Match each WAV to its text by size: bytes = 44 + 48000 x duration (24 kHz mono 16-bit; the page's audio.duration).
  Original sound fully MUTED - narration is the only audio. Never publish a video without a voice.
- Editing: short shots of 2-5 s, each with a slow push-in zoom (`tools/cut.sh`).
- (old, not made from 6 Dec) Reel: vertical 1080x1920, 20-30 s (never over 30 s), short Sinhala captions, hook line on top (no emoji in hook/captions - the font has none).
- Episode part: 1280x720, 5:00-10:00 (never under 5:00 or over 10:00), ~14-24 sections of 15-40 s narration in story order, captions, under 95 MB.
  Part 1 = the first half of the episode, Part 2 = the second half (split at a cliffhanger). Hook/title "<Show> <n> කොටස - 1 කොටස" / "... - 2 කොටස".
  Part 1 ends with "2 කොටස අද රෑ 10.30ට" + Follow + Share; Part 2 ends with Follow + Share and a tease of the next episode.
  A long episode (over ~70 min) or a feature film may take 2 days (Part 1+2 today, Part 3+4 tomorrow); never leave a part under 5 min.
  Job ids: <date>_<show>_eNN_part1 / _part2 (type "post"); render with tools/render_post.py. Shots may be 4-6 s to keep the PC copy within ~25 min.
- (old) Short recap jobs (<= 5 min) are only for awaiting_voice jobs made before 6 Dec.
- Every post: Sinhala description (2-4 short lines), Follow + Share line, 8-12 hashtags
  (#CineVibe #SinhalaMovieExplain #MovieRecapSinhala #SriLanka + show tags; reels add #reels #fbreels).
- Every video needs a thumbnail (`tools/thumb.sh`: best frame + big Sinhala title) in `thumbnails/`.
- Never repeat a scene: check `jobs/*/script.json` segments before choosing.
- One episode per day (two parts), shows in order: Chernobyl S01 (E01..E05), Hijack S01, The Day of the Jackal S01, MobLand S01, The Spy S01, Goat (2026).
  A job with status `awaiting_voice` is finished first (voice + render; a long recap is cut down to <=5 min by keeping the strongest sections).
- YOUTUBE (owner, 4 Dec 2026): CineVibe is connected to the Sonap app. Every reel is ALSO published as a YouTube Short and every episode part (and old short recap) as a YouTube video
  on the Sonap CineVibe channel `5e1a4dfe-6398-4cf7-aa0c-4d2837a47797` ONLY (never the other Sonap channels: Honey Bunny Kidz, Mimzi, Doodligo, E Positive, Political Exposed, කලටි පොල්).
  `mcp__Sonap__schedule_post` with channel_ids=[that id], channel_id=that id, github_path=`reels/<file>.mp4` / `posts/<file>.mp4` (the channel's media store is this repo,
  so any size works; media_url is limited to 25 MB), scheduled_at = the same schedule.json slot as Facebook converted to UTC (Colombo - 5:30; if passed, 30 min from now).
  Title (<=100 chars, Sinhala + English): Short `<Sinhala hook> | Chernobyl EP3 Sinhala #Shorts`; part `<Show> EP<n> Part <k> සිංහලෙන් | <Sinhala hook> | Sinhala Movie Recap`.
  Body = the Sinhala description (Follow/Subscribe + Share line, hashtags; Shorts add #Shorts, no #reels/#fbreels). tags = 8-12 SINGLE-WORD tags (Sonap splits multi-word tags into separate hashtags and appends them to the body), e.g. Chernobyl, Sinhala, MovieRecap, CineVibe, HBO.
  Sonap: import_media(channel_id, github_path) first, then schedule_post/publish_content with media_ids.
  Record `sonap_post_id` + `youtube_scheduled_for` in the job's script.json. If Sonap errors, still keep the Buffer post and report the Sonap error.
- Buffer free plan allows 10 scheduled posts at a time - check the queue first.
- Finished files go to `C:\Users\User\Documents\cinevibe\finished` (owner's folder for finals).

## Notes (8 Dec 2026)
- Hijack E02 keyframe seeks on the PC took 20-40 s each (HEVC mp4): instead stream-copy the needed ranges (~0.2 MB/s into _work, ~60 s per minute of video) and do sheets + cut.sh in the cloud.
- AI Studio flash TTS daily quota can be used up (resets ~13:40 Colombo); gemini-2.5-pro-preview-tts (same Kore voice, ?model=gemini-2.5-pro-preview-tts) has its own quota.
- tools/aistudio_opus.js: in-page voice picker + runner + WebCodecs opus encoder; pull with cvNext() and tools/opus_collect.py. With the pane hidden the page is throttled:
  keep polling with short javascript_tool calls (each wakes the page, ~30 s per take); javascript_tool calls time out at 45 s.

## Notes (9 Dec 2026)
- PC copies were fast today: 32 stream-copied ranges (1530 s, 355 MB) cut locally in <60 s and dd'ed into _work at ~7 MB/s; staging 2 tars took ~3 min.
- HEVC 10-bit decode in the cloud is slow (2 cores): run frame extraction / cut.sh in the background (nohup) and never run parallel ffmpeg seeks (load 13 stalls everything).
  Only cut the shots the narration needs: ceil((voice_s + 0.95)/4)+1 per section.
- tools/aistudio_opus.js can be loaded without pasting: eval(trustedTypes.createPolicy('cv'+Date.now(),{createScript:s=>s}).createScript(await (await fetch(RAW_URL)).text()));
  the job list can be fetched the same way (push tts_jobs.json first). AI Studio flash quota was fine for 38 takes.
- English SDH subtitles (mov_text, stream 0:4 on Hijack) extract in seconds on the PC: use them to plan the story.

## PC speed notes (2 slow cores, 180 s per device_bash call)
- Contact sheets: keyframe-only seeks run in parallel, ~5 s/frame with 10-12 at once:
  `ffmpeg -v error -skip_frame nokey -ss T -i SRC -frames:v 1 -vf scale=320:-2 f/T.jpg &` ... `wait`. Tar the frames into $HOME/mnt/cinevibe/_work, stage, tile in the cloud.
- Raw ranges: `ffmpeg -ss A -t 22 -i SRC -map 0:v:0 -c copy -map_chapters -1 $HOME/w/raw/r_A.mkv` (fast, local), then
  `dd bs=16M` into `$HOME/mnt/cinevibe/_work/` (only ~0.45 MB/s, ~0.7 MB per raw second -> keep the day's total raw under ~350 s).
  Reuse file names (`_work/r_00.mkv` ... `r_19.mkv`, overwrite) - deleting there is not allowed. Then stage.
  Copy starts at the keyframe before A: offset = A - (raw duration - requested length).

## Steps (daily run)
1. Pick the next episode/scenes (or the awaiting_voice job); contact sheets; copy + stage raw ranges.
2. Cloud: `bash tools/cut.sh RAW OUT reel|post START:DUR ...` (times relative to the raw file).
3. Write the Sinhala script matching what is on screen (check every section's frames).
4. Voice in AI Studio (Kore), download, stage from Downloads, copy to JOB/voice/ (reel: `voice/p0.wav` with `parts`; recap: `voice/s{i}.wav`).
   Reel: trim silences and `atempo` (<=1.15) so voice + 0.9 s fits the video (<=30 s).
5. Render: reel `python3 tools/render.py JOB BASE OUT`; recap `python3 tools/render_post.py JOB CLIPS_DIR OUT`
   (sections trimmed/slowed to their narration, captions synced per section).
6. Check 5+ frames with Read and volumedetect; fix problems. Thumbnails with tools/thumb.sh.
7. Copy finals to `reels/` / `posts/`, push to `wate-page/cinevibe` main; Buffer `create_post` customScheduled at today's
   schedule.json slots `reel` / `part1` / `part2` (if a slot has passed, 30 min from now; keep Part 2 at least 90 min after Part 1), facebook type `reel` / `post` / `post`, video url
   `https://raw.githubusercontent.com/wate-page/cinevibe/main/<path>` with thumbnailOffset; text = description.
7b. YouTube via Sonap (see YOUTUBE rule): Short = the reel, videos = Part 1 + Part 2, same slots.
8. Copy finals + thumbnails to `C:\Users\User\Documents\cinevibe\finished`; set job status `scheduled` + buffer id + sonap id + times; push.

## CHERNOBYL SINHALA DUB (owner, 7 Dec 2026)
- Extra daily series at the `schedule.json` slots `dub1` 12:30 and `dub2` 17:30 (Hijack etc. keep `part1`/`part2` 20:30/22:30).
  One Chernobyl episode per day, E01 (8 Dec) .. E05, two parts of 5-10 min each.
- Style = Sinhala DUB of the dialogue, not a narrator recap: key scenes play at their own pace (gentle 1.07x zoom, letterbox,
  original sound MUTED) and the characters' lines are spoken in Sinhala, with Sinhala captions; short narrator links (Kore) open, join and close the parts.
  Skip minor scenes. Never upload long stretches without the Sinhala voice; no graphic gore; avoid E01 449-494 s (owner's review clip).
- Dialogue source: the episode's English SDH subtitle stream (PGS image subs): on the PC `ffmpeg -map 0:3 -c copy eNN_sdh.sup` (stream copy, ~90 s),
  stage it, then `python3 tools/pgs_ocr.py eNN_sdh.sup OUTDIR` (tesseract) -> subs.json with start/end/text.
- Plan file (see jobs/2026-12-08_chernobyl_e01_dub_part1/plan.py): P1/P2 lists of segments.
  narr: dict(id, type='narr', file='r_A_L', a, b, text) ; dub: dict(id, type='dub', file, a, b, lines=[(sub_start, voice, sinhala_text), ...]).
  Short, natural spoken Sinhala, about as long as the English line. Voices (AI Studio): K=Kore (narrator + women), C=Charon (Legasov/Akimov/good guys),
  A=Algenib (Dyatlov), O=Orus (Bryukhanov, Shcherbina, officials), F=Fenrir (Fomin, Misha, Stolyarchuk, other men). Keep a voice per character across parts.
- Raw: one stream copy per segment range on the PC (`ffmpeg -nostdin -ss A -t L -c copy`, then dd into _work/eNNdub/), stage in groups under 500 MB.
- Voice: ONE take per segment per voice (that voice's lines joined with blank lines; dub scene prompt asks for a one-second pause between lines).
  In AI Studio: open the "Speaker 1 - <voice>" dropdown + pick the voice by JS (cvVoice), set the textarea by JS (cvRunText), loop all takes in the page,
  encode with WebCodecs opus 32 kbps and pull them with cvNext() (CVN|key|nchunks|packets|i|b64|END| pieces) -> `python3 tools/opus_collect.py TOOL_RESULTS_DIR VOICE_DIR`.
  AI Studio sometimes says "Audio generation stopped unexpectedly": retry; if a take keeps failing, generate it line by line.
- Render: `python3 tools/render_dub.py plan.py P1 VOICE_DIR RAW_DIR OUT.mp4 "<hook>"` (splits each take at its longest pauses, places every line at its
  subtitle time, speeds a line up to 1.2x / slows the scene up to 1.2x when Sinhala runs long, Sinhala captions, loudnorm). Check frames + volumedetect.
- Publish like the parts: Buffer facebook type "post" + Sonap YouTube video, jobs/<date>_chernobyl_eNN_dub_part1|2/script.json.

## Weekly analysis (Monday)
Pull the last 7 days of CineVibe posts with metrics from Buffer (list_posts includeMetrics + get_aggregated_post_metrics),
rank by views/reach and engagement per hour-of-day and weekday, check follower trend if available,
rewrite `schedule.json` slots (different times per day are fine), and log the summary to `reports/<date>.md`.

## Notes (14 Dec 2026)
- CLEAN CAPTIONS (owner, 14 Dec): tools/render.py chunks() now splits captions at sentence ends first, then commas, then balanced word groups;
  a caption never runs one sentence into the next (no "...වෙලා. ඔහුගේ" fragments). Keep narration sentences short (<= ~42 chars between commas/full stops).
- Whole-episode stream copy is fastest: 2 halves (-t 1400 / -ss 1400, video only, ~6 s each on the PC, dd ~30 s each into _work/hj5), stage each half in its own call (~3-6 min, re-call after a timeout).
  Run ffmpeg on the PC in the foreground (nohup jobs die when the device_bash call ends).
- Contact sheets from `fps=1/4` show each label's frame ~2 s after the label, i.e. the middle of a 4 s shot cut at that label (checked by image matching) - cut at the label as usual.
- `while read` loops around cut.sh need `</dev/null` on the ffmpeg call, or ffmpeg eats the shot list.
- AI Studio flash TTS quota ran out after 8 takes at ~08:20 Colombo; gemini-2.5-pro-preview-tts (same Kore voice) did the other 42 without errors, ~12 s per take.
- The owner's PC drive (C:) was 100% full on 14 Dec: device_commit_files of the finals failed until today's _work/hj5 scratch copies were emptied (`: > file`, no delete). Empty each day's raw copies after staging.
- Gore check: look at every shot near Lewis's wounds at 2 fps (not only the 4 s sheet); drop shots that show the bloodied chest, hand or the crime-scene laptop (E05: 48, 60, 1048, 2076, 2300, 2400, 2404, 2420, 2652).

## Notes (15 Dec 2026)
- Hijack E06 (3054 s): 3 stream-copied thirds (-t 1020 / -ss 1020 -t 1020 / -ss 2040), ~6 s each on the PC, dd fast, staging ~3-6 min each (re-call after timeouts).
  b.mkv starts at 1010.8 s, c.mkv at 2032.04 s (keyframe before -ss): label = offset + 4*i.
- The PC drive was full again: truncated old _work tars (e04shots*, e02_part00.tar, e05shots.tar, h4/*, hj4/*) with `: >` -> 3.6 GB free; hj6 copies emptied after staging.
- AI Studio flash TTS did all 45 takes (~14 s each) at 08:00-08:20 Colombo, no quota error.
- Shot choice per section: pick ceil((voice+0.95)/4)+1 shots spread EVENLY over the section's list (not the first N), so the narration's later events still get their pictures.
- Sonap still fails: GitHub Bad credentials (import_media github_path + schedule_post), media_url import = Bad Request. Needs the owner to reconnect GitHub in Sonap.

## Notes (16 Dec 2026)
- Videos folder was reorganised by the owner: Hijack S01 now at `videos/Hijack/Hijack.S01.1080p.WEBRip.x265[eztv.re]/` (S02 also there). Use `find` before assuming a path.
- Hijack E07 (3126 s): thirds -t 1050 / -ss 1050 -t 1050 / -ss 2100; b offset 1040.9, c offset 2092.09 (labels b 1041+4i, c 2092+4i). Staging ~3-5 min per third.
- AI Studio flash did all 49 part takes 08:00-08:15 Colombo, then hit the daily quota; the 3 reel takes went to gemini-2.5-pro-preview-tts (Kore) fine.
- Never rewrite todo.txt while cutall.sh reads it (garbled lines); cut.sh in the cloud: ~3.5 s/shot alone, ~14 s/shot while the collector/other ffmpeg runs.
- Sonap still fails (GitHub Bad credentials; media_url = Bad Request even for a 22 MB copy). Hijack is finished: summary post 17 Dec 10:30, then The Day of the Jackal S01 E01.

## Notes (17 Dec 2026)
- device_bash on the PC failed 5 times in a row at 09:45 Colombo (device_list_dir / stage / commit still worked). Episodes are 0.7-1.5 GB, over the
  400 MB per-file stage limit, so NOTHING can be cut without the PC shell: The Day of the Jackal E01 Parts 1+2 and the 3 Hijack reels were not made on 17 Dec.
  Cause found: device_commit_files said "device disk full" (C: full again, as on 14-15 Dec) - the PC VM shell likely cannot start. Owner must free space on C:.
  Next run: start Jackal E01 (file `videos/The Day Of The Jackal Season 1 Mp4 1080p/The Day Of The Jackal S01E01.mp4`, 1.42 GB, ~60 min).
- Summary cards can be made without the PC from the repo's posts/ videos: crop 767x540 at y=60 (above the burned captions, below the hook).

## Notes (18 Dec 2026)
- device_bash on the PC failed again at 07:45-07:55 Colombo ("Workspace unavailable ... failed to start", then "failed in the device workspace" x3);
  device_list_dir / tiny device_commit_files still worked. Jackal E01 (1.42 GB) is over the 400 MB stage limit, so Jackal E01 Parts 1+2 were NOT made on 18 Dec either.
  _work still holds ~2.5 GB of old scratch copies (hj3/p1.tar, p2.tar, hj/shots.tar, e01dub/*, r_*.mkv, hj2/*.mp4, e02raw/*); truncating them by committing empty files
  over them was blocked by auto mode. Owner: free space on C: (e.g. delete Documents\cinevibe\_work's old .mkv/.mp4/.tar files) and restart the Claude desktop app.
  Next run: still start Jackal E01.

## Notes (20 Dec 2026)
- PC still unreachable (shell wedged 18 Dec, then the device bridge dropped). The owner asked live for today's 4 Hijack reels: made in the cloud like the 18 Dec Sam reel,
  as vertical re-frames of already-voiced part sections (fg crop 1000x640 at 140,72 of the 720p part, blurred bg, yellow hook, "හයිජැක් N - සම්පූර්ණ කතාව / CineVibe පිටුවේ" at the bottom).
  Section times: silencedetect d=0.88 midpoints on the part (check captions against script.json lines; E05 Part 2 is off by one section). Avoid E05 Anna blood-shirt shots.
