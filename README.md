# EC Study Buddy and Interview Coach

## Run on your computer
1. Install Python 3.10+ and VS Code.
2. Open this folder in a terminal and run:
   python -m venv .venv
   source .venv/bin/activate        (Windows: .venv\Scripts\activate)
   pip install -r requirements.txt
3. Copy `.env.example` to `.env` and paste your Claude API key (from platform.claude.com, Settings, API keys).
4. Start it: uvicorn app:app --reload
5. Open http://127.0.0.1:8000

## Put it online (Render)
1. Upload this folder to a GitHub repository. Do NOT upload `.env`.
2. On render.com: New, Web Service, pick your repository.
3. Build command: pip install -r requirements.txt
4. Start command: uvicorn app:app --host 0.0.0.0 --port $PORT
5. Add environment variable ANTHROPIC_API_KEY with your key.
6. Deploy, then share the link.

## Before sharing with students
- Set a spending limit in the Claude Console.
- DAILY_LIMIT (default 40 messages per visitor per day) can be changed as an environment variable.
- Check your college's rules on student data.
