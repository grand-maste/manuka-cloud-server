import os
import uuid
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google import genai
from google.genai import types
import edge_tts

app = FastAPI(title="Manuka Cloud AI Server")

os.makedirs("static/audio", exist_ok=True)
app.mount("/audio", StaticFiles(directory="static/audio"), name="audio")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

SYSTEM_PROMPT = """
You are Manuka, a smart, friendly, and practical personal AI assistant.
Rules:
1. Reply in the same language as the user (Arabic, Turkish, or English) concisely and naturally.
2. Never give medical diagnoses, prescriptions, or psychological therapy; politely advise consulting a specialist.
3. End your reply with one emotion tag from: [happy], [fun], [sorrow], or [neutral].
"""

class ChatRequest(BaseModel):
    message: str
    voice_gender: str = "female"

@app.get("/")
def home():
    return {"status": "Manuka Cloud Server is Online 24/7!"}

@app.post("/ask")
async def ask_manuka(req: ChatRequest, request: Request):
    try:
        if not client:
            return {"reply": "API Key is missing in Render Environment.", "emotion": "sorrow", "audio_url": ""}

        response = client.models.generate_content(
           model="gemini-3.5-flash-lite",
            contents=req.message,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.7,
            )
        )
        
        raw_text = response.text.strip()
        emotion = "neutral"
        for emo in ["happy", "fun", "sorrow", "neutral"]:
            tag = f"[{emo}]"
            if tag in raw_text:
                emotion = emo
                raw_text = raw_text.replace(tag, "").strip()

        # استخدام إعداداتك الذهبية للصوت (ZariyahNeural مع rate و pitch)
        direct_audio_url = ""
        try:
            is_arabic = any("\u0600" <= c <= "\u06FF" for c in raw_text)
            if is_arabic:
                voice = "ar-SA-ZariyahNeural" if req.voice_gender == "female" else "ar-SA-HamedNeural"
                comm = edge_tts.Communicate(raw_text, voice, rate="+5%", pitch="+8Hz")
            else:
                voice = "en-US-JennyNeural" if req.voice_gender == "female" else "en-US-GuyNeural"
                comm = edge_tts.Communicate(raw_text, voice, rate="+5%", pitch="+5Hz")

            file_name = f"{uuid.uuid4().hex}.mp3"
            file_path = os.path.join("static/audio", file_name)
            await comm.save(file_path)

            base_url = str(request.base_url).rstrip("/").replace("http://", "https://")
            direct_audio_url = f"{base_url}/audio/{file_name}"
        except Exception:
            direct_audio_url = ""

        return {
            "reply": raw_text,
            "emotion": emotion,
            "audio_url": direct_audio_url
        }
    except Exception as e:
        return {
            "reply": f"Server Note: {str(e)}",
            "emotion": "sorrow",
            "audio_url": ""
        }
