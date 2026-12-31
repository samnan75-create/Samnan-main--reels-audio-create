import asyncio
import io
import edge_tts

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
        raise HTTPException(
            status_code=400,
            detail="Text खाली है।"
        )

    if len(text) > 3000:
        raise HTTPException(
            status_code=400,
            detail="स्क्रिप्ट 3000 अक्षरों से अधिक है।"
        )

    if data.voice not in VOICES:
        raise HTTPException(
            status_code=400,
            detail="गलत आवाज़ चुनी गई है।"
        )

    if data.pitch not in PITCHES:
        raise HTTPException(
            status_code=400,
            detail="गलत Pitch है।"
        )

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

            return Response(
                content=audio.getvalue(),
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
