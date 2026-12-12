# Aaj Ki News: daily reel run

Each scheduled run makes **1 fresh Hindi news reel** and posts it to Instagram and the Facebook Page.

## Accounts (Windsor.ai for Social Media connector)
- Instagram: connector `instagram`, account `17841463722088385` (@aaajkinewss), action `create_video_post`
- Facebook Page: connector `facebook_organic`, account `1531256993397005` (Aaj Ki News), action `create_reel`

## Steps
1. Clone this repo (`jaspreetsingh9088/aajkinews-reels`, push access). Read `posted.log` so you never repeat a story already posted.
2. Search the web for the most important Indian news of the last ~12 hours (national, politics, economy, sports, world-with-India-angle). Pick ONE story not in `posted.log`. Verify it in at least 2 reliable outlets (PTI/ANI, The Hindu, Indian Express, NDTV, Hindustan Times, AIR, PIB, Reuters, BBC). Skip anything unconfirmed, rumours, communal/inflammatory angles, graphic violence, crime naming private individuals, or court matters where facts are disputed. Stay neutral: no opinion, no clickbait claims.
3. Write a story JSON (list with one object) at `/tmp/today.json`:
   `{"out":"<repo>/reels/YYYY-MM-DD/<slot>-<slug>.mp4","tag":"<short Hindi tag>","headline":"<Hindi, max ~45 chars>","body":["<Hindi fact 1>","<fact 2>","<fact 3>"],"source":"<Outlet 1, Outlet 2>","seconds":15}`
   Write simple Hindi in your own words (never copy a sentence from a source). Numbers and names must match the sources exactly.
4. Render: `python3 -I tools/reel.py /tmp/today.json` (makes original synthesized music and 1080x1920 30fps video). Check with ffprobe that it is 1080x1920, ~15s, has audio.
5. Commit the mp4 and the appended `posted.log` line (`YYYY-MM-DD HH:MM IST | slug | headline`), push to `main`. Wait ~60-90s for GitHub Pages to update.
6. Public URL: `https://jaspreetsingh9088.github.io/aajkinews-reels/reels/YYYY-MM-DD/<file>.mp4` (fallback if Pages fails: `https://raw.githubusercontent.com/jaspreetsingh9088/aajkinews-reels/main/reels/...`).
7. Caption (Hindi), same for both, Instagram adds `ऐसी ही ख़बरों के लिए फ़ॉलो करें @aaajkinewss`, Facebook uses `ऐसी ही ख़बरों के लिए पेज फ़ॉलो करें।`:
   ```
   <headline> <1-2 relevant emoji>

   • <fact 1>
   • <fact 2>
   • <fact 3>

   <a genuine question to the audience> कमेंट में बताइए 👇
   <follow line>

   स्रोत: <outlets>
   ग्राफ़िक्स और म्यूज़िक: आज की न्यूज़ (AI टूल की मदद से)

   #आजकीन्यूज़ #HindiNews <4-6 specific hashtags>
   ```
8. Post: Instagram `create_video_post` with `video_url`, `caption`, `share_to_feed: true`, `thumb_offset: 4000`. Facebook `create_reel` with `video_url`, `description`. If Instagram says the media isn't ready / download failed, wait 60s and retry once.
9. Report: one short Hinglish line with the headline and whether both posts succeeded. If something failed, say what failed.

## Rules
- Music and visuals are always the original generated ones from `tools/`. Never use copyrighted music, clips, logos or news-channel footage.
- Never post the same story twice; max 1 reel per run.
- Don't hide AI use (credit line stays in the caption). The reels are text graphics, not photorealistic AI imagery, so Meta's "AI info" label isn't required.
