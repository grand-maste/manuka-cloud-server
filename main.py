import os
import uuid
from fastapi import FastAPI, Request, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google import genai
from google.genai import types

# استيراد محركي اللغتين المنفصلين تماماً
from arabic_engine import generate_arabic_reply, generate_arabic_voice
from turkish_engine import generate_turkish_reply, generate_turkish_voice

app = FastAPI(title="Manuka Bilingual Pro Server (AR / TR)")

os.makedirs("static/audio", exist_ok=True)
app.mount("/audio", StaticFiles(directory="static/audio"), name="audio")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# ذاكرة منفصلة لكل لغة لمنع تلوث السياق بين اللغتين
ar_history = []
tr_history = []

class ChatRequest(BaseModel):
    message: str
    lang: str = "ar"          # "ar" أو "tr"
    voice_gender: str = "female"

@app.get("/")
def home():
    return {"status": "Manuka AR/TR Separate Engines Online!"}

async def finalize_response(raw_text: str, lang: str, voice_gender: str, request: Request):
    emotion = "neutral"
    for emo in ["happy", "fun", "sorrow", "neutral"]:
        tag = f"[{emo}]"
        if tag in raw_text:
            emotion = emo
            raw_text = raw_text.replace(tag, "").strip()

    direct_audio_url = ""
    try:
        file_name = f"{uuid.uuid4().hex}.mp3"
        file_path = os.path.join("static/audio", file_name)

        if lang == "tr":
            await generate_turkish_voice(raw_text, file_path, voice_gender)
        else:
            await generate_arabic_voice(raw_text, file_path, voice_gender)

        base_url = str(request.base_url).rstrip("/").replace("http://", "https://")
        direct_audio_url = f"{base_url}/audio/{file_name}"
    except Exception:
        direct_audio_url = ""

    return {"reply": raw_text, "emotion": emotion, "audio_url": direct_audio_url}

@app.post("/ask")
async def ask_manuka(req: ChatRequest, request: Request):
    try:
        if not client:
            return {"reply": "API Key missing.", "emotion": "sorrow", "audio_url": ""}

        if req.lang == "tr":
            tr_history.append(f"Kullanıcı: {req.message}")
            raw_text = await generate_turkish_reply(client, "\n".join(tr_history[-10:]))
            tr_history.append(f"Manuka: {raw_text}")
        else:
            ar_history.append(f"المستخدم: {req.message}")
            raw_text = await generate_arabic_reply(client, "\n".join(ar_history[-10:]))
            ar_history.append(f"مانوكا: {raw_text}")

        return await finalize_response(raw_text, req.lang, req.voice_gender, request)
    except Exception as e:
        return {"reply": f"Server Note: {str(e)}", "emotion": "sorrow", "audio_url": ""}

@app.post("/ask_voice")
async def ask_manuka_voice(
    request: Request,
    file: UploadFile = File(...),
    lang: str = Form("ar"),
    voice_gender: str = Form("female")
):
    try:
        if not client:
            return {"reply": "API Key missing.", "emotion": "sorrow", "audio_url": ""}

        audio_bytes = await file.read()

        if lang == "tr":
            prompt = [
                types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
                "Kullanıcının Türkçe sesli mesajını dikkatle dinle ve SADECE Türkçe olarak zekice cevap ver."
            ]
            raw_text = await generate_turkish_reply(client, prompt)
        else:
            prompt = [
                types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
                "استمع لرسالة المستخدم الصوتية وأجب باللغة العربية فقط بذكاء ووضوح."
            ]
            raw_text = await generate_arabic_reply(client, prompt)

        return await finalize_response(raw_text, lang, voice_gender, request)
    except Exception as e:
        return {"reply": f"Voice Error: {str(e)}", "emotion": "sorrow", "audio_url": ""}
