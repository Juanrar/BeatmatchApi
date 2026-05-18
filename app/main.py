import sys
from pathlib import Path

# Expose modules/ so copied prototype files can resolve their own imports (e.g. ffmpeg_utils)
sys.path.insert(0, str(Path(__file__).parent.parent / "modules"))

from fastapi import FastAPI

from app.routers import align, compose, download, recognize

app = FastAPI(title="BeatMatch API", version="1.0.0")

app.include_router(recognize.router, prefix="/api")
app.include_router(download.router, prefix="/api")
app.include_router(align.router, prefix="/api")
app.include_router(compose.router, prefix="/api")
