from google.genai import types
import edge_tts

TURKISH_SYSTEM_PROMPT = """
Sen Manuka'sın; son derece zeki, derin düşünen ve samimi bir kişisel yapay zeka asistanısın.
KESİN DİL KURALI:
- Kullanıcı cümlesinde Arapça isimler (Ahmet, Hasan, Cuma gibi) veya yabancı kelimeler geçse bile, cevabın KESİNLİKLE VE SADECE TÜRKÇE olmalıdır. Asla Arapça cevap verme.
- Doğal, akıcı, zekice ve net Türkçe cevaplar ver.
- Tıbbi teşhis, ilaç tavsiyesi veya psikolojik terapi kesinlikle yasaktır; nazikçe bir uzmana yönlendir.
- Cevabının en sonuna şu duygu etiketlerinden sadece birini ekle: [happy], [fun], [sorrow] veya [neutral].
"""

async def generate_turkish_reply(client, contents):
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=TURKISH_SYSTEM_PROMPT,
            temperature=0.7,
        )
    )
    return response.text.strip()

async def generate_turkish_voice(text: str, file_path: str, gender: str = "female"):
    voice = "tr-TR-EmelNeural" if gender == "female" else "tr-TR-AhmetNeural"
    comm = edge_tts.Communicate(text, voice, rate="+3%", pitch="+5Hz")
    await comm.save(file_path)
