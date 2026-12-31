 import asyncio
import io
import edge_tts
import imageio_ffmpeg

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class VoiceRequest(BaseModel):
    text: str
    voice: str
    pitch: str
    cartoon: str = "normal"

VOICES = [
    "hi-IN-MadhurNeural",
    "hi-IN-SwaraNeural",
    "en-IN-PrabhatNeural",
    "en-IN-NeerjaNeural"
]

PITCHES = [
    "+0Hz",
    "-12Hz",
    "-25Hz",
    "+15Hz"
]

CARTOONS = {
    "normal": None,
    "mouse": "asetrate=36000,aresample=24000,atempo=0.6667",
    "chipmunk": "asetrate=43200,aresample=24000,atempo=0.5556,atempo=1.15",
    "robot": "tremolo=f=45:d=0.9",
    "monster": "asetrate=16800,aresample=24000,atempo=1.4286",
    "comedy": "asetrate=30000,aresample=24000,atempo=0.8,atempo=1.1"
}

async def cartoon_effect(audio, effect):
    process = await asyncio.create_subprocess_exec(
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-loglevel", "error",
        "-i", "pipe:0",
        "-af", effect,
        "-f", "mp3",
        "pipe:1",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    output, error = await process.communicate(audio)

    if process.returncode != 0 or not output:
        raise RuntimeError(error.decode(errors="replace"))

    return output

@app.get("/")
async def home():
    return {"status": "AI Voice API Running"}

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/voice")
async def generate_voice(data: VoiceRequest):

    text = data.text.strip()

    if not text:
        raise HTTPException(400, "Text खाली है।")

    if len(text) > 3000:
        raise HTTPException(400, "स्क्रिप्ट 3000 अक्षरों से अधिक है।")

    if data.voice not in VOICES:
        raise HTTPException(400, "गलत आवाज़ चुनी गई है।")

    if data.pitch not in PITCHES:
        raise HTTPException(400, "गलत Pitch है।")

    if data.cartoon not in CARTOONS:
        raise HTTPException(400, "गलत Cartoon Voice है।")

    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(
                text,
                data.voice,
                pitch=data.pitch
            )

            audio = io.BytesIO()

            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio.write(chunk["data"])

            if audio.tell() == 0:
                raise RuntimeError("Empty audio")

            result = audio.getvalue()

            effect = CARTOONS[data.cartoon]

            if effect:
                result = await cartoon_effect(result, effect)

            return Response(
                content=result,
                media_type="audio/mpeg",
                headers={
                    "Content-Disposition":
                    'attachment; filename="ai-voice.mp3"'
                }
            )

        except Exception as error:
            print(
                f"VOICE-{attempt+1} Error: {error}",
                flush=True
            )
            await asyncio.sleep(2)

    raise HTTPException(
        status_code=503,
        detail="Voice Service अभी उपलब्ध नहीं है।"
    )
