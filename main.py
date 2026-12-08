import os
import uuid
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from google import genai
from google.genai import types
import edge_tts

app = FastAPI(title="Manuka Cloud AI Server")

# إنشاء مجلد لحفظ الملفات الصوتية وجعلها متاحة عبر رابط مباشر
os.makedirs("static/audio", exist_ok=True)
app.mount("/audio", StaticFiles(directory="static/audio"), name="audio")

# قراءة مفتاح API من إعدادات البيئة في السيرفر السحابي (لحمايته بالكامل)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

SYSTEM_PROMPT = """
أنتِ مانوكا (Manuka)، مساعدة ذكية شخصية، لطيفة، عملية، وذكية جداً.
القواعد الصارمة:
1. أجيبي بنفس لغة المستخدم (عربي، تركي، أو إنجليزي) بأسلوب طبيعي وسلس ومختصر ومفيد.
2. يُمنع منعاً باتاً تقديم أي تشخيص طبي أو وصف أدوية أو استشارات نفسية؛ في هذه الحالات اعتذري بلطف ووجّهي المستخدم لمختص.
3. أضيفي في نهاية ردك بين قوسين مربعين شعورك المناسب للرد من هذه القائمة فقط: [happy] أو [fun] أو [sorrow] أو [neutral].
"""

class ChatRequest(BaseModel):
    message: str
    voice_gender: str = "female"  # female أو male

@app.get("/")
def home():
    return {"status": "Manuka Cloud Server is Online 24/7!"}

@app.post("/ask")
async def ask_manuka(req: ChatRequest, request: Request):
    if not client:
        return {
            "reply": "يرجى إضافة GEMINI_API_KEY في إعدادات السيرفر السحابي.",
            "emotion": "sorrow",
            "audio_url": ""
        }

    # 1. جلب الرد الذكي من Gemini
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=req.message,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.7,
        )
    )
    
    raw_text = response.text.strip()
    
    # استخراج الشعور وتنظيف النص
    emotion = "neutral"
    for emo in ["happy", "fun", "sorrow", "neutral"]:
        tag = f"[{emo}]"
        if tag in raw_text:
            emotion = emo
            raw_text = raw_text.replace(tag, "").strip()

    # 2. تحديد الصوت المناسب تلقائياً حسب اللغة
    is_arabic = any("\u0600" <= c <= "\u06FF" for c in raw_text)
    if is_arabic:
        voice = "ar-SY-AmanyNeural" if req.voice_gender == "female" else "ar-SY-LaithNeural"
    else:
        voice = "en-US-JennyNeural" if req.voice_gender == "female" else "en-US-GuyNeural"

    # 3. توليد ملف الصوت وإنشاء رابط مباشر له
    file_name = f"{uuid.uuid4().hex}.mp3"
    file_path = os.path.join("static/audio", file_name)
    await edge_tts.Communicate(raw_text, voice).save(file_path)

    # بناء الرابط المباشر للصوت من عنوان السيرفر السحابي
    base_url = str(request.base_url).rstrip("/").replace("http://", "https://")
    direct_audio_url = f"{base_url}/audio/{file_name}"

    return {
        "reply": raw_text,
        "emotion": emotion,
        "audio_url": direct_audio_url
    }
