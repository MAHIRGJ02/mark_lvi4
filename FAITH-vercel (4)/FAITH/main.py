"""F.A.I.T.H. web app for Vercel: one FastAPI app (top-level `app`).

Serves the chat page at "/" and the API at /api/chat and /api/health.
Env vars: GEMINI_API_KEY | OPENAI_API_KEY | GROQ_API_KEY, APP_PASSWORD (optional).
The desktop (PyQt6) app lives in the desktop/ folder and is NOT used here.
"""
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

# ---------------------------------------------------------------- logic

import hmac
import json
import os
import urllib.error
import urllib.parse
import urllib.request

SYSTEM = "You are F.A.I.T.H., a helpful and concise AI assistant."


def provider() -> str:
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("GROQ_API_KEY"):
        return "groq"
    return "none"


def route_intent(text):
    t, low = text.strip(), text.strip().lower()
    if low in ("open chrome", "launch chrome", "start chrome", "open browser",
               "launch browser", "start browser", "open google chrome"):
        return "open_browser", ""
    if low in ("open vscode", "open vs code", "launch vscode", "launch vs code",
               "start vscode", "start vs code", "open visual studio code",
               "launch visual studio code"):
        return "open_vscode", ""
    for p in ("search google for ", "search google ", "google search for ",
              "google search ", "google ", "search for ", "search "):
        if low.startswith(p) and t[len(p):].strip():
            return "search_google", t[len(p):].strip()
    return "ai", t


def _post(url, headers, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error", {}).get("message")
        except Exception:
            msg = None
        raise RuntimeError(msg or f"LLM request failed (HTTP {e.code})")
    except Exception as e:
        raise RuntimeError(f"Could not reach the LLM: {e}")


def ask_llm(history):
    p = provider()
    if p == "gemini":
        key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
        d = _post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            {"x-goog-api-key": key},
            {"systemInstruction": {"parts": [{"text": SYSTEM}]},
             "contents": [{"role": m["role"], "parts": [{"text": m["text"]}]} for m in history]})
        try:
            return "".join(x.get("text", "") for x in d["candidates"][0]["content"]["parts"]).strip() \
                or "(Empty response.)"
        except (KeyError, IndexError):
            return "(No response - the request may have been blocked.)"
    if p == "openai":
        url, key, model = "https://api.openai.com/v1/chat/completions", os.environ["OPENAI_API_KEY"], "gpt-4o-mini"
    else:
        url, key, model = ("https://api.groq.com/openai/v1/chat/completions",
                           os.environ["GROQ_API_KEY"], "llama-3.3-70b-versatile")
    msgs = [{"role": "system", "content": SYSTEM}] + [
        {"role": "assistant" if m["role"] == "model" else "user", "content": m["text"]} for m in history]
    d = _post(url, {"Authorization": f"Bearer {key}"}, {"model": model, "messages": msgs, "max_tokens": 700})
    return d["choices"][0]["message"]["content"].strip()


def handle_chat(body):
    """-> (status_code, dict)"""
    pw = os.environ.get("APP_PASSWORD")
    if pw and not hmac.compare_digest(str(body.get("password", "")), pw):
        return 401, {"error": "Wrong password."}
    history = []
    for m in (body.get("history") or [])[-30:]:
        txt = str(m.get("text", ""))[:8000]
        if txt and m.get("role") in ("user", "model"):
            history.append({"role": m["role"], "text": txt})
    if not history or history[-1]["role"] != "user":
        return 400, {"error": "Send a user message."}

    kind, arg = route_intent(history[-1]["text"])
    if kind == "open_browser":
        return 200, {"reply": "Opening Google in a new tab.", "open_url": "https://www.google.com"}
    if kind == "open_vscode":
        return 200, {"reply": "Opening VS Code for the Web in a new tab.", "open_url": "https://vscode.dev"}
    if kind == "search_google":
        return 200, {"reply": f"Searching Google for: '{arg}'",
                     "open_url": "https://www.google.com/search?q=" + urllib.parse.quote_plus(arg)}
    if provider() == "none":
        return 200, {"reply": "No API key is configured. Add GEMINI_API_KEY in Vercel -> "
                              "Settings -> Environment Variables, then redeploy."}
    try:
        return 200, {"reply": ask_llm(history)}
    except Exception as exc:
        return 502, {"error": str(exc)}


# ---------------------------------------------------------------- web
app = FastAPI(docs_url=None, redoc_url=None)

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>F.A.I.T.H.</title>
<style>
:root{--fg:#1f2937;--acc:#0ea5e9;--card:#ffffffcc;--bd:#e5e7eb}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(160deg,#f7f5ef,#dbeafe);color:var(--fg);font-family:system-ui,sans-serif;height:100dvh;display:flex;flex-direction:column}
header{padding:14px 18px;font-weight:700;letter-spacing:.12em;color:#0369a1}
.chips{display:flex;gap:8px;padding:0 16px 8px;flex-wrap:wrap}
.chips button{background:#fff;color:var(--fg);border:1px solid var(--bd);font-weight:500;padding:8px 12px;border-radius:999px;cursor:pointer}
#log{flex:1;overflow:auto;padding:16px;display:flex;flex-direction:column;gap:10px}
.m{max-width:80%;padding:10px 14px;border-radius:14px;white-space:pre-wrap;line-height:1.45;border:1px solid var(--bd)}
.user{align-self:flex-end;background:#bae6fd}.model{align-self:flex-start;background:var(--card)}.err{color:#b91c1c}
form{display:flex;gap:8px;padding:12px;border-top:1px solid var(--bd);background:#ffffff99}
input{flex:1;padding:12px;border-radius:10px;border:1px solid var(--bd);font-size:16px}
form button{padding:0 18px;border:0;border-radius:10px;background:var(--acc);color:#fff;font-weight:600;cursor:pointer}
</style></head><body>
<header>F.A.I.T.H.</header>
<div class="chips">
  <button data-q="open chrome">🌐 Open Chrome</button>
  <button data-q="open vscode">💻 Open VS Code</button>
  <button data-q="search google for Python AI">🔎 Google Search</button>
</div>
<div id="log"></div>
<form id="f"><input id="t" placeholder="Ask anything, or try “search google for …”" autocomplete="off" required><button>Send</button></form>
<script>
const log=document.getElementById('log'),hist=[];let pw=sessionStorage.getItem('pw')||'';
function add(c,t){const d=document.createElement('div');d.className='m '+c;d.textContent=t;log.appendChild(d);log.scrollTop=log.scrollHeight;return d}
add('model','Hello! I am F.A.I.T.H. I can chat, open Google / VS Code for the Web, or search Google.');
async function send(text){
  add('user',text);hist.push({role:'user',text});const w=add('model','…');
  try{
    const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({history:hist,password:pw})});
    const raw=await r.text();let d=null;try{d=JSON.parse(raw)}catch(e){}
    if(r.status===401){hist.pop();pw=prompt('Password:')||'';sessionStorage.setItem('pw',pw);w.textContent='Password required — please send again.';w.classList.add('err');return}
    if(!d)throw new Error('Server returned HTTP '+r.status+' (not JSON). The /api/chat function is not deployed or crashed — check Vercel → Logs.');
    if(!r.ok||!d.reply)throw new Error(d.error||('HTTP '+r.status));
    w.textContent=d.reply;hist.push({role:'model',text:d.reply});
    if(d.open_url)window.open(d.open_url,'_blank','noopener');
  }catch(x){hist.pop();w.textContent=x.message;w.classList.add('err')}
}
document.getElementById('f').onsubmit=e=>{e.preventDefault();const i=document.getElementById('t'),v=i.value.trim();i.value='';if(v)send(v)};
document.querySelectorAll('.chips button').forEach(b=>b.onclick=()=>send(b.dataset.q));
</script></body></html>
"""


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(PAGE)


@app.get("/api/health")
def health():
    return {"ok": True, "provider": provider()}


@app.post("/api/chat")
async def chat(req: Request):
    try:
        body = await req.json()
        if not isinstance(body, dict):
            raise ValueError
    except Exception:
        return JSONResponse({"error": "Invalid JSON."}, status_code=400)
    try:
        code, obj = await run_in_threadpool(handle_chat, body)
    except Exception as exc:
        code, obj = 500, {"error": f"Server error: {exc}"}
    return JSONResponse(obj, status_code=code, headers={"Cache-Control": "no-store"})
