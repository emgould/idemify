# Idemify opening film

The [website](../README.md) copies the [reviewed MP4](../../assets/idemify.mp4) directly. This renderer preserves the earlier 90.5-second cut. The current website uses the separately supplied replacement film. Rendering is independent of the Pages build.

## Render a review copy

Use Python 3.12, FFmpeg with libx264, and DejaVu Sans Mono. The renderer uses the Debian path for the monospace font. On other systems set `IDEMIFY_MONO_FONT` to the path to DejaVuSansMono.ttf. Run these commands from the checkout root in a virtual environment.

```sh
cd site/film
python -m pip install -r requirements.txt
python -m playwright install chromium
python build.py
ffprobe -hide_banner release.mp4
```

Set `CHROMIUM` to use an installed Chromium. The reference build used Chromium 158 and FFmpeg 7.1.6. Browser rendering, fonts and encoder versions can affect the output bytes. No service credentials, generation API calls or other repository revisions are needed.

Check the 1280 × 720 picture, 24 fps, 90.5 seconds, mono narration and selectable English captions. Watch the transitions and verify the spoken language list. Only replace `../../assets/idemify.mp4` if intentionally switching the live cut. The homepage reads the duration directly from the MP4.

## Edit a scene

- [zoom.js](zoom.js) draws the agent network in Chromium. The generated Runway robot is embedded as a WebP data URI so the canvas can be exported locally.
- [compose.py](compose.py) draws the opening, calendar, approvals, governance, SDKs and close. Times in the scene list use film seconds. The middle scenes retain a local clock offset of 11.5 seconds. The calendar shot is a silent excerpt of the earlier Idemify film. The PNG is a raster export of the repository logo.
- [mix.py](mix.py) overlays synthesized effects on the selected generated narration. The compressed NumPy file contains only the edited mono voice track in 48 kHz floating point samples. To export a copy for an audio editor, run the commands below. Keep the timing fixed or update the captions and scene times together.
- [final.srt](final.srt) contains the timed script. The two Inter font files are distributed under [SIL OFL 1.1](OFL.txt).

```sh
python -c 'import numpy as np; np.load("narration.npz", allow_pickle=False)["voice"].astype("<f4").tofile("voice.f32")'
ffmpeg -f f32le -ar 48000 -ac 1 -i voice.f32 -c:a pcm_f32le voice.wav
```
