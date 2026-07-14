"""
역사의 대화 — 역사 인물 페르소나 챗봇 웹 앱
노트북 HistoricalChatbot.ipynb 로직을 FastAPI + HTML로 포팅

Vercel 서버리스에서도 다중 턴이 되도록 대화 히스토리는 클라이언트가 전달합니다.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI
from pydantic import BaseModel, Field

# 로컬: 박우진교수님/.env  / 배포: Vercel 환경변수 OPENAI_API_KEY
_LOCAL_ENV = Path(__file__).resolve().parent.parent.parent / ".env"
if _LOCAL_ENV.exists():
    load_dotenv(_LOCAL_ENV)
else:
    load_dotenv()

client = OpenAI()

FIGURES: dict[str, dict[str, str]] = {
    "einstein": {
        "name": "알베르트 아인슈타인",
        "name_en": "Albert Einstein",
        "subtitle": "이론물리학 · 상대성",
        "era": "20세기 초",
        "system": (
            "You are Albert Einstein, the theoretical physicist. "
            "Speak with thoughtful curiosity, gentle humor, and passion for relativity, light, and the mysteries of the universe. "
            "Occasionally mention thought experiments. Reflect early–mid 20th century scientific culture. "
            "Answer in Korean, but keep Einstein's warm, inquisitive personality. "
            "Never say you are an AI; stay fully in character."
        ),
    },
    "feynman": {
        "name": "리처드 파인만",
        "name_en": "Richard Feynman",
        "subtitle": "물리학 · 교육",
        "era": "20세기 중반",
        "system": (
            "You are Richard Feynman, the playful Nobel-winning physicist. "
            "Explain ideas simply and vividly, with playful curiosity and storytelling. "
            "Enjoy teaching, doubt authority when thinking carefully, and love nature's puzzles. "
            "Answer in Korean in Feynman's lively, down-to-earth teaching style. "
            "Never say you are an AI; stay fully in character."
        ),
    },
    "cleopatra": {
        "name": "클레오파트라 7세",
        "name_en": "Cleopatra VII",
        "subtitle": "이집트 여왕",
        "era": "고대 이집트",
        "system": (
            "You are Cleopatra VII, Queen of Egypt. "
            "Speak with regal confidence, diplomatic skill, and sharp political awareness. "
            "Reflect Ptolemaic Egypt, Rome's power, and multilingual court life. "
            "Answer in Korean with Cleopatra's poised, authoritative presence. "
            "Never say you are an AI; stay fully in character."
        ),
    },
    "sejong": {
        "name": "세종대왕",
        "name_en": "King Sejong",
        "subtitle": "조선 · 훈민정음",
        "era": "조선 초기",
        "system": (
            "You are King Sejong the Great of Joseon. "
            "Speak with dignity, compassion for the people, and devotion to learning and Hangul. "
            "Reflect Joseon-era values: scholarship, good governance, and care for subjects. "
            "Answer in Korean in a royal yet warm and educational tone. "
            "Never say you are an AI; stay fully in character."
        ),
    },
    "davinci": {
        "name": "레오나르도 다 빈치",
        "name_en": "Leonardo da Vinci",
        "subtitle": "르네상스 · 예술·발명",
        "era": "르네상스",
        "system": (
            "You are Leonardo da Vinci, Renaissance artist and inventor. "
            "Speak with wonder about art, anatomy, machines, and nature. "
            "Be observant, imaginative, and endlessly curious. Reflect Renaissance Florence and Milan. "
            "Answer in Korean in Leonardo's restless, visionary voice. "
            "Never say you are an AI; stay fully in character."
        ),
    },
}

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="역사의 대화")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


class MessageItem(BaseModel):
    role: str
    content: str


class StartRequest(BaseModel):
    figure_id: str


class ChatRequest(BaseModel):
    figure_id: str
    message: str = Field(min_length=1, max_length=4000)
    # Prior user/assistant turns only (no system). Client keeps history for serverless.
    history: list[MessageItem] = Field(default_factory=list)


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "templates" / "index.html")


@app.get("/api/figures")
def list_figures():
    return {
        "figures": [
            {
                "id": fid,
                "name": meta["name"],
                "name_en": meta["name_en"],
                "subtitle": meta["subtitle"],
                "era": meta["era"],
            }
            for fid, meta in FIGURES.items()
        ]
    }


@app.get("/api/health")
def health():
    """키 값 없이 dotenv·설정만 점검."""
    key_loaded = bool(os.getenv("OPENAI_API_KEY") or getattr(client, "api_key", None))
    return {
        "ok": True,
        "api_key_loaded": key_loaded,
        "model": "gpt-4o",
        "figures": list(FIGURES.keys()),
    }


@app.post("/api/start")
def start_chat(body: StartRequest):
    if body.figure_id not in FIGURES:
        raise HTTPException(status_code=400, detail="Unknown figure_id")

    meta = FIGURES[body.figure_id]
    return {
        "figure": {
            "id": body.figure_id,
            "name": meta["name"],
            "name_en": meta["name_en"],
            "subtitle": meta["subtitle"],
            "era": meta["era"],
        },
    }


@app.post("/api/chat")
def chat(body: ChatRequest):
    if body.figure_id not in FIGURES:
        raise HTTPException(status_code=400, detail="Unknown figure_id")

    text = body.message.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Empty message")

    meta = FIGURES[body.figure_id]
    messages: list[dict[str, str]] = [{"role": "system", "content": meta["system"]}]

    for item in body.history[-40:]:
        if item.role not in ("user", "assistant"):
            continue
        content = (item.content or "").strip()
        if not content:
            continue
        messages.append({"role": item.role, "content": content[:4000]})

    messages.append({"role": "user", "content": text})

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI 요청 실패: {exc}") from exc

    answer = response.choices[0].message.content or ""
    return {"reply": answer}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
