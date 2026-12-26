# EC Study Buddy and Interview Coach

An AI chatbot for ECE students, built with FastAPI and Google Gemini.

## Run on your computer (Windows)
1. Install Python 3.10+.
2. Open this folder in a terminal and run:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Create a file named `.env` with:
   ```
   GEMINI_API_KEY=your_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
4. Start: `uvicorn app:app --reload`
5. Open http://127.0.0.1:8000

## Deploy on Render (optional)
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Add `GEMINI_API_KEY` and `GEMINI_MODEL` as environment variables.

Never upload `.env`.