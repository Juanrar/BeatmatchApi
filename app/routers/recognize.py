import tempfile
import os

from fastapi import APIRouter, File, HTTPException, UploadFile

from song_recognizer import recognize_song

router = APIRouter()


@router.post("/recognize")
async def recognize(audio: UploadFile = File(...)):
    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = os.path.join(tmpdir, audio.filename or "audio")
        with open(audio_path, "wb") as f:
            f.write(await audio.read())

        try:
            match = recognize_song(audio_path)
        except LookupError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except RuntimeError as e:
            raise HTTPException(status_code=502, detail=str(e))

    return {
        "title": match.title,
        "artist": match.artist,
        "album": match.album,
        "timecode_raw": match.timecode_raw,
        "timecode_seconds": match.timecode_seconds,
    }
