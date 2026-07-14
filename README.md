# 역사의 대화 — 역사 인물 챗봇 웹 실습

`HistoricalChatbot.ipynb`와 같은 인물·시스템 프롬프트로, 브라우저에서 다중 턴 대화를 실습하는 웹앱입니다.

- **백엔드**: FastAPI + OpenAI Chat Completions (`gpt-4o`)
- **프론트**: HTML / CSS / JS (API 키는 서버만 사용)
- **인물**: 아인슈타인, 파인만, 클레오파트라, 세종대왕, 다 빈치
- **배포**: Vercel Python (ASGI). 대화 히스토리는 클라이언트가 매 요청에 전달합니다.

## 사전 준비

로컬에서는 상위 폴더의 `.env`에 `OPENAI_API_KEY`가 있어야 합니다.  
Vercel에서는 프로젝트 환경 변수로 `OPENAI_API_KEY`를 설정합니다.

(키는 절대 `static/` 등 프론트 코드에 넣지 마세요.)

## 로컬 실행

```bash
cd "historical-chatbot-web"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

브라우저에서 http://127.0.0.1:8000 을 엽니다.

## 사용 흐름

1. 인물을 고릅니다.
2. 채팅창에 메시지를 보내며 대화를 이어갑니다.
3. 「인물 다시 고르기」로 대화를 리셋합니다.
