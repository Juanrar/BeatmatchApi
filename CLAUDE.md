# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run dev server
uvicorn app.main:app --reload --port 8000

# Interactive docs
# http://localhost:8000/docs
```

No test suite or linter is configured yet.

## Architecture

FastAPI app that wraps a Python audio/video processing prototype as a REST API.

### Key design decision: sys.path injection

`app/main.py` inserts `app/services/` into `sys.path` at startup **before** importing any router. This is intentional — the five prototype modules in `app/services/` use bare imports (`from ffmpeg_utils import run_ffmpeg`) that only resolve if `app/services/` is on the path. Do not remove this or reorder imports in `main.py`.

### app/services/ — prototype code

These files are **copied verbatim** from the prototype and must not be modified:

| File | Key function | Used by |
|---|---|---|
| `song_recognizer.py` | `recognize_song(path) -> SongMatch` | `/recognize` |
| `song_downloader.py` | `download_song(artist, title, outdir) -> str` | `/download` |
| `audio_aligner.py` | `find_audio_offset(vid_path, song_path) -> float` | `/align` |
| `video_composer.py` | `compose_video(video, audio, offset, out) -> None` | `/compose` |
| `audio_extractor.py` | `extract_audio(video_path, outdir, dur) -> str` | (not yet wired to a router) |

`app/services/ffmpeg_utils.py` is **not** from the prototype — it's a cross-platform replacement that reads `FFMPEG_BIN` from the environment (falls back to `shutil.which("ffmpeg")`). The prototype version was Windows-only.

### Error → HTTP mapping

Prototype modules raise typed exceptions; routers convert them:

- `LookupError` → `404` (song not recognized)
- `RuntimeError` → `502` (external service / ffmpeg failure) or `500` (internal ffmpeg in compose/align)

### File handling pattern

- Endpoints that return a file (`/download`, `/compose`) use `tempfile.mkdtemp()` and schedule cleanup via `BackgroundTasks` after `FileResponse` is sent.
- Endpoints that only read files (`/recognize`, `/align`) use `with tempfile.TemporaryDirectory()` — cleanup is automatic.

### Environment variables

Loaded via `app/core/config.py` (pydantic-settings). `song_recognizer.py` also calls `load_dotenv()` internally and reads `ACR_*` vars directly from `os.environ`, so both systems see the same values as long as `.env` is present.

```
ACR_ACCESS_KEY      # ACRCloud key
ACR_ACCESS_SECRET   # ACRCloud secret
ACR_REQURL          # ACRCloud endpoint URL
FFMPEG_BIN          # optional, defaults to ffmpeg in PATH
```
