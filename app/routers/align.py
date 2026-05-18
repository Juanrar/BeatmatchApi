import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile

from audio_aligner import find_audio_offset

router = APIRouter()


@router.post("/align")
async def align(
    video_audio: UploadFile = File(...),
    song_audio: UploadFile = File(...),
):
    with tempfile.TemporaryDirectory() as tmpdir:
        video_path = os.path.join(tmpdir, video_audio.filename or "video_audio")
        song_path = os.path.join(tmpdir, song_audio.filename or "song_audio")

        with open(video_path, "wb") as f:
            f.write(await video_audio.read())
        with open(song_path, "wb") as f:
            f.write(await song_audio.read())

        try:
            offset = find_audio_offset(video_path, song_path)
        except RuntimeError as e:
            raise HTTPException(status_code=500, detail=str(e))

    return {"offset_seconds": offset}
