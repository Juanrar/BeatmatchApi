# BeatMatch API — Especificación

Backend FastAPI que expone la lógica del prototipo Python como API REST.
El cliente principal será la app Flutter, pero los endpoints deben ser usables desde cualquier cliente HTTP.

---

## Stack

- **Python 3.10+**
- **FastAPI** — framework HTTP
- **Uvicorn** — ASGI server
- **ffmpeg** instalado en el servidor y en PATH
- Las mismas dependencias del prototipo: `yt-dlp`, `scipy`, `numpy`, `requests`, `python-dotenv`

### Dependencias a agregar al requirements.txt

```
fastapi
uvicorn[standard]
python-multipart   # para recibir archivos en los endpoints
requests
python-dotenv
yt-dlp
scipy
numpy
```

---

## Módulos a portar del prototipo

Copiar estos archivos tal cual desde el repositorio del prototipo — no modificarlos:

| Archivo | Rol en la API |
|---|---|
| `audio_extractor.py` | Usado por `POST /recognize` para extraer el sample |
| `song_recognizer.py` | Usado por `POST /recognize` para llamar a ACRCloud |
| `song_downloader.py` | Usado por `POST /download` |
| `audio_aligner.py` | Usado por `POST /align` |
| `video_composer.py` | Usado por `POST /compose` |

**No portar** `ffmpeg_utils.py` (Windows-centric) ni `main.py` (CLI). En el servidor, ffmpeg estará en PATH directamente; reemplazar las llamadas a `find_ffmpeg()` por `"ffmpeg"` hardcodeado o por una variable de entorno `FFMPEG_BIN`.

---

## Variables de entorno

```
ACR_ACCESS_KEY=...
ACR_ACCESS_SECRET=...
ACR_REQURL=https://...
FFMPEG_BIN=ffmpeg        # opcional, default "ffmpeg"
```

---

## Endpoints

### `POST /api/recognize`

Recibe un fragmento de audio, devuelve los datos de la canción reconocida.

**Request:** `multipart/form-data`
| Campo | Tipo | Descripción |
|---|---|---|
| `audio` | file | Fragmento de audio (WAV, MP3, M4A). Idealmente 20 segundos mono. |

**Response 200:**
```json
{
  "title": "Blinding Lights",
  "artist": "The Weeknd",
  "album": "After Hours",
  "timecode_raw": "01:23",
  "timecode_seconds": 83
}
```

**Errores:**
- `422` — No se envió el archivo
- `404` — Canción no reconocida (`LookupError` del recognizer)
- `502` — Error al contactar ACRCloud (`RuntimeError`)

---

### `POST /api/download`

Busca y descarga audio desde YouTube. Devuelve el archivo de audio.

**Request:** `application/json`
```json
{
  "artist": "The Weeknd",
  "title": "Blinding Lights"
}
```
> Si `artist` está vacío, `title` se usa como query literal en YouTube (mismo comportamiento que `--query` en el CLI).

**Response 200:** archivo de audio (`audio/mp4`, `.m4a`) como `StreamingResponse`.

**Errores:**
- `422` — Falta `title`
- `502` — Error descargando desde YouTube

---

### `POST /api/align`

Calcula el offset exacto en segundos entre el audio del video y una canción.
Usa correlación cruzada con FFT (el mismo algoritmo de `audio_aligner.py`).

**Request:** `multipart/form-data`
| Campo | Tipo | Descripción |
|---|---|---|
| `video_audio` | file | Audio extraído del video original |
| `song_audio` | file | Audio de la canción completa |

**Response 200:**
```json
{
  "offset_seconds": 12.847
}
```

> **Convención de signo:** positivo = la canción empieza antes que el video (hay que recortarla); negativo = la canción empieza después (hay que retrasarla). `POST /compose` espera este valor directamente.

**Nota MVP:** Este endpoint existe para el MVP donde el cálculo corre en el servidor. En v2, el FFT se mueve al dispositivo (C via dart:ffi) y este endpoint se depreca.

---

### `POST /api/compose`

Combina video + audio en un MP4 sincronizado usando ffmpeg con `-c:v copy` (sin recodificar el video).

**Request:** `multipart/form-data`
| Campo | Tipo | Descripción |
|---|---|---|
| `video` | file | Video original (MP4, MOV, etc.) |
| `audio` | file | Canción completa descargada |
| `offset_seconds` | float | Offset calculado por `/align` |

**Response 200:** archivo MP4 (`video/mp4`) como `StreamingResponse`.

**Errores:**
- `422` — Faltan campos requeridos
- `500` — Error en ffmpeg

> **Crítico:** el flag `-c:v copy` debe preservarse. No recodificar el video bajo ninguna circunstancia — destruye calidad y tarda minutos.

---

## Estructura de proyecto sugerida

```
beatmatch-api/
├── app/
│   ├── main.py            # instancia FastAPI, incluye routers
│   ├── routers/
│   │   ├── recognize.py
│   │   ├── download.py
│   │   ├── align.py
│   │   └── compose.py
│   └── core/
│       └── config.py      # carga variables de entorno con pydantic-settings
├── modules/               # copias de los módulos del prototipo
│   ├── audio_extractor.py
│   ├── song_recognizer.py
│   ├── song_downloader.py
│   ├── audio_aligner.py
│   └── video_composer.py
├── .env
└── requirements.txt
```

---

## Cómo correr localmente

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Documentación interactiva disponible en `http://localhost:8000/docs` (Swagger UI generado automáticamente por FastAPI).

---

## Notas de implementación

- Todos los archivos que recibe la API deben guardarse en un `tempfile.TemporaryDirectory()` dentro del handler y limpiarse automáticamente al salir del bloque `with`. Nunca guardar archivos de usuarios en disco de forma permanente.
- Los endpoints que devuelven archivos usan `StreamingResponse` o `FileResponse` — no base64.
- Las excepciones del prototipo mapean directo a HTTP: `LookupError` → `404`, `RuntimeError` → `502` o `500`.
- No hay autenticación en v1. Agregar API key header cuando se exponga a internet.
