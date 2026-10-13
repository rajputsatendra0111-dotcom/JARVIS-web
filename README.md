# JARVIS Web — Simple AI Assistant

Small browser-based learning project: local username/password login, text and microphone input, send/stop controls, browser speech output, FastAPI, Groq-compatible AI API, optional Tavily web search, and SQLite user storage.

## Run on Windows
1. Install Python 3.10 or newer and extract this folder.
2. Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

3. Edit `.env` and add your own `GROQ_API_KEY` and `TAVILY_API_KEY`.
4. Start the app:

```powershell
uvicorn app:app --reload
```

5. Open http://127.0.0.1:8000 in Chrome or Edge. Create an account, then log in.

## APIs and current information
Groq generates answers. If a Tavily key is configured, the backend searches the web for each question and passes result snippets and URLs to the model. Without Tavily, live web search is unavailable and answers rely on model knowledge. Search results can be incomplete, so check the provided links.

## Voice
Microphone input uses the browser SpeechRecognition API (Chrome/Edge support varies). Replies use browser speechSynthesis. Allow microphone permission when prompted.

## Security note
This is a learning/demo app, not production authentication. Sessions are stored in server memory and expire when the server restarts. Use a unique password. Keep `.env` private and never upload it to GitHub.
