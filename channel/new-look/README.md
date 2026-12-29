# Channel art in the new look
- `profile-picture-4096.jpg` (4096×4096): the chosen profile picture, a noodle cup with a noodle ring. For Instagram and YouTube.
- Both the profile picture and the banner are also here as `.png`
- `x-profile-picture-800.png`: the same for X
- `youtube-banner-3840x2160.jpg`: YouTube banner. The title and both faces sit in the middle strip that phones show.
- `watermark-video.png` (1800×300, see-through): matching video watermark for the next episodes
- `profile-simple-1…3`, `profile-simple-preview.jpg`: the first drafts of the simple picture

Make again: `node art.mjs avatar out.png 1 v=c` (chosen picture), `node art.mjs banner out.png`, `node art.mjs avatar out.png .25 'v=c&mark'` (watermark). Add `.3` instead of `1` for a quick small one.
