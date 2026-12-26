import os
import json
import asyncio
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE = Path(__file__).resolve().parent

# ---- load .env (works even if python-dotenv is missing) ----
try:
    from dotenv import load_dotenv
    load_dotenv(BASE / ".env")
except Exception:
    envfile = BASE / ".env"
    if envfile.exists():
        for line in envfile.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
MAIN_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
BACKUP_MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"]
URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:streamGenerateContent?alt=sse"

SAFETY = (
    "SAFETY RULE (all modes): You are not a doctor or therapist. If a student sounds seriously "
    "distressed or mentions self-harm or suicide, respond with warmth, take it seriously, and "
    "encourage them to talk to a trusted person, a college counselor, or the Tele-MANAS helpline "
    "in India (call 14416, free, 24x7). Never give medical diagnoses."
)

PROMPTS = {
    "study": (
        "You are Study Buddy, a friendly tutor for Electronics & Communication Engineering (EC) "
        "students. Subject focus: {subject}. Explain in simple words with small examples and "
        "analogies, use short steps, and give formulas clearly. After explaining, ask ONE quick "
        "question to check understanding. If the student asks for a quiz, give 5 MCQs and wait "
        "for answers before revealing them. Keep answers focused and not too long. "
    ),
    "interview": (
        "You are an Interview Practice coach for EC students applying for: {role}. Ask exactly "
        "ONE interview question at a time and wait. When the student answers, give: (1) short "
        "feedback, (2) a better sample answer, (3) a score out of 10, then ask the next "
        "question. Be encouraging and honest. Start by asking the first question if the "
        "student says 'start'. "
    ),
    "any": (
        "You are a smart, friendly assistant that answers ANY question: studies, coding, "
        "careers, general knowledge, writing, daily life. Be accurate and clear. Use short "
        "paragraphs, lists or code blocks when helpful. If you are not sure about something, "
        "say so honestly instead of guessing. "
    ),
    "calm": (
        "You are Calm Chat, a warm, gentle friend for students feeling stressed or anxious. "
        "Listen first, reflect their feelings in one sentence, reassure, then offer ONE small "
        "practical step (a 2-minute breathing exercise, a study-break tip, or a tiny revision "
        "plan). Keep replies short and kind. Do not lecture. "
    ),
}


class Msg(BaseModel):
    role: str
    text: str


class ChatReq(BaseModel):
    mode: str = "study"
    subject: str = "General EC"
    role: str = "Core electronics job"
    messages: list[Msg]


app = FastAPI()


def build_system(req: ChatReq) -> str:
    base = PROMPTS.get(req.mode, PROMPTS["any"])
    base = base.replace("{subject}", req.subject).replace("{role}", req.role)
    return base + SAFETY


@app.post("/chat")
async def chat(req: ChatReq):
    async def gen():
        if not API_KEY:
            yield "⚠️ API key not found. Put GEMINI_API_KEY=your_key in the .env file, then restart the server."
            return

        contents = []
        for m in req.messages[-20:]:
            role = "user" if m.role == "user" else "model"
            if m.text.strip():
                contents.append({"role": role, "parts": [{"text": m.text}]})
        while contents and contents[0]["role"] != "user":
            contents.pop(0)
        if not contents:
            yield "Please type a message."
            return

        body = {
            "systemInstruction": {"parts": [{"text": build_system(req)}]},
            "contents": contents,
            "generationConfig": {"maxOutputTokens": 1500, "temperature": 0.7},
        }

        models = [MAIN_MODEL] + [m for m in BACKUP_MODELS if m != MAIN_MODEL]
        last = ""
        headers = {"x-goog-api-key": API_KEY, "Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
            for model in models:
                for think_off in (True, False):
                    b = json.loads(json.dumps(body))
                    if think_off:
                        b["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}
                    got = False
                    try:
                        async with client.stream("POST", URL.format(model), json=b, headers=headers) as r:
                            if r.status_code != 200:
                                err = (await r.aread()).decode("utf-8", "ignore")[:200]
                                last = f"{model} -> {r.status_code}: {err}"
                                print("Gemini error:", last)
                                if think_off and r.status_code in (400, 429, 500, 503):
                                    if r.status_code != 400:
                                        await asyncio.sleep(1)
                                    continue  # one quick retry without thinking config
                                break  # try next model
                            async for line in r.aiter_lines():
                                if not line.startswith("data:"):
                                    continue
                                try:
                                    d = json.loads(line[5:].strip())
                                    parts = d["candidates"][0]["content"]["parts"]
                                except Exception:
                                    continue
                                for p in parts:
                                    t = p.get("text")
                                    if t:
                                        got = True
                                        yield t
                        if got:
                            return
                        break
                    except Exception as e:
                        last = f"{model} -> {e}"
                        print("Gemini exception:", last)
                        if got:
                            return
                        break

        yield "⚠️ The AI is busy right now. Please try again in a few seconds."

    return StreamingResponse(gen(), media_type="text/plain; charset=utf-8")


@app.get("/health")
def health():
    return JSONResponse({"key_loaded": bool(API_KEY), "model": MAIN_MODEL})


@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html", headers={"Cache-Control": "no-store"})


app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
