# Aaj Ki News: daily reel run

Schedule: 7:40, 10:40, 13:40, 16:40, 19:40, 22:40 IST (nothing midnight to 7 AM).
Each run makes **2 fresh Hindi news reels**. Post reel A right away; post reel B ~75 minutes later (use send_later to wake yourself), so they don't compete.

## Story mix
- Punjab is a priority (elections are coming): in every run at least one of the two reels should be Punjab news if there's any genuine fresh Punjab story (politics/elections, govt decisions, farmers, law & order facts, Punjab sports/people). Sources: The Tribune, Hindustan Times Punjab/Chandigarh, Indian Express Chandigarh, Babushahi, Dainik Bhaskar/Jagran Punjab, PTI, Punjab govt/Election Commission releases.
- Election content: strictly neutral, no party favouritism, no unverified poll claims; quote parties' statements as statements.
- The other reel: biggest national/world-with-India-angle story.

## Accounts (Windsor.ai for Social Media connector)
- Instagram: connector `instagram`, account `17841463722088385` (@aaajkinewss), action `create_video_post`
- Facebook Page: connector `facebook_organic`, account `1531256993397005` (Aaj Ki News), action `create_reel`

## Steps
1. Clone this repo (`jaspreetsingh9088/aajkinews-reels`, push access). Read `posted.log` so you never repeat a story already posted.
2. Search the web for the most important Indian news of the last ~12 hours (national, politics, economy, sports, world-with-India-angle). Pick ONE story not in `posted.log`. Verify it in at least 2 reliable outlets (PTI/ANI, The Hindu, Indian Express, NDTV, Hindustan Times, AIR, PIB, Reuters, BBC). Skip anything unconfirmed, rumours, communal/inflammatory angles, graphic violence, crime naming private individuals, or court matters where facts are disputed. Stay neutral: no opinion, no clickbait claims.
3. Write a story JSON (list with one object) at `/tmp/today.json`:
   `{"out":"<repo>/reels/YYYY-MM-DD/<HHMM>-<slug>.mp4","tag":"<short Hindi tag>","headline":"<Hindi, max ~45 chars, punchy, accurate>","body":["<Hindi fact 1>","<fact 2>","<fact 3>"],"source":"<Outlet 1, Outlet 2>","seconds":15,"style":<0-5>,"image":"/tmp/photo.jpg","image_credit":"<from commons.py>"}`
   - **style**: 0 classic, 1 light, 2 split, 3 ticker, 4 card, 5 bold. Never reuse the style of the previous 2 posts (see posted.log).
   - **photo (optional but preferred)**: `python3 -I tools/commons.py "<english search words>" /tmp/photo.jpg` finds a CC0/PD/CC BY/CC BY-SA photo on Wikimedia Commons and prints image, image_credit and page. Use it only if it really fits the story (the place, the leader, the institution). If it returns null or nothing fits, leave out image and image_credit. NEVER take photos from news sites, Google Images, or social media: that causes copyright strikes.
   - **several photos (preferred when available, user asked on 14 Dec)**: try 2-3 different Commons searches per story (place, person, institution) and pass `"images":[{"path":"/tmp/p1.jpg","credit":"..."},...]` instead of image/image_credit. The reel changes photo every few seconds (crossfade + slow zoom) and shows each photo's credit while it is on screen; the first photo becomes the cover. List every credit and Commons link in the caption. Commons often answers 429 from this network: retry once, then go with fewer photos or none.
   - The headline is visible from the first frame (hook): make it the strongest accurate line, no clickbait.
   Write simple Hindi in your own words (never copy a sentence from a source). Numbers and names must match the sources exactly.
4. Render: `python3 -I tools/reel.py /tmp/today.json` (makes original synthesized music, 1080x1920 30fps video, and `<name>-cover.jpg` thumbnail). Check with ffprobe that it is 1080x1920, ~15s, has audio.
5. Commit the mp4, the cover jpg and the appended `posted.log` line (`YYYY-MM-DD HH:MM IST | style N | slug | headline`), push to `main`. Wait ~60-90s for GitHub Pages to update.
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
   [if photo] फ़ोटो: <image_credit>, <commons page URL>
   ग्राफ़िक्स और म्यूज़िक: आज की न्यूज़ (AI टूल की मदद से)

   #आजकीन्यूज़ #HindiNews <4-6 specific hashtags>
   ```
8. Post: Instagram `create_video_post` with `video_url`, `caption`, `share_to_feed: true`, `cover_url` = Pages URL of the cover jpg. Facebook `create_reel` with `video_url`, `description`. If Instagram says the media isn't ready / download failed, wait 60s and retry once.
9. Report: one short Hinglish line with the headline and whether both posts succeeded. If something failed, say what failed.

## Rules
- Music and visuals are always the original generated ones from `tools/`. Never use copyrighted music, clips, logos or news-channel footage.
- Never post the same story twice; max 2 reels per run.
- Photo credit (author + license + Commons link) must stay on the video and in the caption: CC BY / BY-SA require it.
- Don't hide AI use (credit line stays in the caption). The reels are text graphics, not photorealistic AI imagery, so Meta's "AI info" label isn't required.
