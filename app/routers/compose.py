import os
import tempfile

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.background import BackgroundTasks
from fastapi.responses import FileResponse

from video_composer import compose_video

router = APIRouter()


@router.post("/compose")
async def compose(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    audio: UploadFile = File(...),
    offset_seconds: float = Form(...),
):
    tmpdir = tempfile.mkdtemp()

    try:
        video_path = os.path.join(tmpdir, video.filename or "video.mp4")
        audio_path = os.path.join(tmpdir, audio.filename or "audio.m4a")
        output_path = os.path.join(tmpdir, "output.mp4")

        with open(video_path, "wb") as f:
            f.write(await video.read())
        with open(audio_path, "wb") as f:
            f.write(await audio.read())

        compose_video(video_path, audio_path, offset_seconds, output_path)
    except RuntimeError as e:
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=str(e))

    background_tasks.add_task(_cleanup, tmpdir)
    return FileResponse(
        path=output_path,
        media_type="video/mp4",
        filename="beatmatch_output.mp4",
    )


def _cleanup(path: str) -> None:
    import shutil
    shutil.rmtree(path, ignore_errors=True)
