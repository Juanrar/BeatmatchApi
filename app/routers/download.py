import os
import tempfile

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from fastapi.background import BackgroundTasks
from pydantic import BaseModel

from song_downloader import download_song

router = APIRouter()


class DownloadRequest(BaseModel):
    artist: str = ""
    title: str


@router.post("/download")
async def download(body: DownloadRequest, background_tasks: BackgroundTasks):
    tmpdir = tempfile.mkdtemp()

    try:
        audio_path = download_song(body.artist, body.title, tmpdir)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))

    background_tasks.add_task(_cleanup, tmpdir)
    return FileResponse(
        path=audio_path,
        media_type="audio/mp4",
        filename=os.path.basename(audio_path),
    )


def _cleanup(path: str) -> None:
    import shutil
    shutil.rmtree(path, ignore_errors=True)
