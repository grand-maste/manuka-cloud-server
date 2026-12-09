from google.genai import types
import edge_tts

ARABIC_SYSTEM_PROMPT = """
أنتِ مانوكا (Manuka)، مساعدة شخصية فائقة الذكاء وعميقة التفكير.
قاعدة اللغة الصارمة:
- يجب أن يكون ردك باللغة العربية حصراً وبشكل كامل مهما ورد في كلام المستخدم من أسماء أو مصطلحات أجنبية.
- أجيبي بذكاء وعمق وبأسلوب بشري طبيعي ومختصر.
- يُمنع تقديم تشخيص طبي أو وصف أدوية أو علاج نفسي؛ اعتذري بلطف ووجّهي لمختص.
- أضيفي في نهاية ردك رمز الشعور المناسب من: [happy] أو [fun] أو [sorrow] أو [neutral].
"""

async def generate_arabic_reply(client, contents):
    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=ARABIC_SYSTEM_PROMPT,
            temperature=0.7,
        )
    )
    return response.text.strip()

async def generate_arabic_voice(text: str, file_path: str, gender: str = "female"):
    voice = "ar-SA-ZariyahNeural" if gender == "female" else "ar-SA-HamedNeural"
    comm = edge_tts.Communicate(text, voice, rate="+5%", pitch="+8Hz")
    await comm.save(file_path)
