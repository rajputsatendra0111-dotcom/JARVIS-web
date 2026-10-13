import os, sqlite3, hashlib, secrets
from pathlib import Path
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import requests
from openai import OpenAI

load_dotenv()
BASE = Path(__file__).parent
DB = BASE / 'users.db'
app = FastAPI(title='JARVIS Web')
app.mount('/static', StaticFiles(directory=BASE / 'static'), name='static')
sessions = {}

def connect():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 180000).hex()

with connect() as c:
    c.execute('CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, salt TEXT NOT NULL, password_hash TEXT NOT NULL)')

def user_from_header(authorization):
    token = (authorization or '').removeprefix('Bearer ').strip()
    if token not in sessions: raise HTTPException(401, 'Please log in again.')
    return sessions[token]

class AuthData(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=128)
class ChatData(BaseModel):
    message: str = Field(min_length=1, max_length=6000)

@app.get('/')
def home(): return FileResponse(BASE / 'static' / 'index.html')

@app.post('/api/register')
def register(data: AuthData):
    name, salt = data.username.strip().lower(), secrets.token_hex(16)
    try:
        with connect() as c: c.execute('INSERT INTO users VALUES(?,?,?)', (name, salt, hash_password(data.password, salt)))
    except sqlite3.IntegrityError: raise HTTPException(409, 'Username already exists.')
    return {'ok': True}

@app.post('/api/login')
def login(data: AuthData):
    name = data.username.strip().lower()
    with connect() as c: row = c.execute('SELECT * FROM users WHERE username=?', (name,)).fetchone()
    if not row or hash_password(data.password, row['salt']) != row['password_hash']:
        raise HTTPException(401, 'Username or password is incorrect.')
    token = secrets.token_urlsafe(32); sessions[token] = name
    return {'token': token, 'username': name}

@app.post('/api/logout')
def logout(authorization: str | None = Header(default=None)):
    sessions.pop((authorization or '').removeprefix('Bearer ').strip(), None)
    return {'ok': True}

def search_web(query):
    key = os.getenv('TAVILY_API_KEY')
    if not key: return 'Web search is not configured. Add TAVILY_API_KEY to .env for current web results.'
    try:
        r = requests.post('https://api.tavily.com/search', json={'api_key':key,'query':query,'search_depth':'basic','max_results':5,'include_answer':True}, timeout=15)
        r.raise_for_status(); data = r.json(); parts = []
        if data.get('answer'): parts.append('Search summary: ' + data['answer'])
        for x in data.get('results', [])[:5]: parts.append(f"- {x.get('title','Source')}: {x.get('content','')}\n  URL: {x.get('url','')}")
        return '\n'.join(parts) or 'No useful web results found.'
    except Exception as e: return f'Web search temporarily failed: {e}'

@app.post('/api/chat')
def chat(data: ChatData, authorization: str | None = Header(default=None)):
    username = user_from_header(authorization)
    key = os.getenv('GROQ_API_KEY')
    if not key: raise HTTPException(503, 'Add GROQ_API_KEY to your .env file.')
    context = search_web(data.message)
    try:
        client = OpenAI(api_key=key, base_url='https://api.groq.com/openai/v1')
        result = client.chat.completions.create(model=os.getenv('GROQ_MODEL','openai/gpt-oss-20b'), messages=[
            {'role':'system','content':f'You are JARVIS, a helpful assistant. Answer clearly and simply. Use web notes when relevant, distinguish current from historical facts, cite provided source URLs, and never pretend a search succeeded when it did not. Local username: {username}. Web notes:\n{context}'},
            {'role':'user','content':data.message}], temperature=0.5)
        return {'answer': result.choices[0].message.content or 'I could not create a response.'}
    except Exception as e: raise HTTPException(502, f'AI request failed: {e}')
