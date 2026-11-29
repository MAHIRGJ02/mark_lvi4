"""F.A.I.T.H. web backend for Vercel (stateless FastAPI function).

Env vars: GEMINI_API_KEY | OPENAI_API_KEY | GROQ_API_KEY (first one found is
used), APP_PASSWORD (optional), GEMINI_MODEL (optional).
Desktop-only actions (launching Chrome / VS Code) become links the browser opens.
"""
import hmac
import os
import urllib.parse

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(docs_url=None, redoc_url=None)
SYSTEM = "You are F.A.I.T.H., a helpful and concise AI assistant."


def provider() -> str:
    if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
        return "gemini"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("GROQ_API_KEY"):
        return "groq"
    return "none"


def route_intent(text: str):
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


async def ask_llm(history: list) -> str:
    p = provider()
    async with httpx.AsyncClient(timeout=25) as c:
        if p == "gemini":
            key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
            model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
            r = await c.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key},
                json={"systemInstruction": {"parts": [{"text": SYSTEM}]},
                      "contents": [{"role": m["role"], "parts": [{"text": m["text"]}]} for m in history]})
            d = r.json()
            if r.status_code != 200:
                raise RuntimeError(d.get("error", {}).get("message", "Gemini request failed"))
            return "".join(x.get("text", "") for x in d["candidates"][0]["content"]["parts"]).strip()
        url, key, model = (
            ("https://api.openai.com/v1/chat/completions", os.getenv("OPENAI_API_KEY"), "gpt-4o-mini")
            if p == "openai" else
            ("https://api.groq.com/openai/v1/chat/completions", os.getenv("GROQ_API_KEY"), "llama-3.3-70b-versatile"))
        msgs = [{"role": "system", "content": SYSTEM}] + [
            {"role": "assistant" if m["role"] == "model" else "user", "content": m["text"]} for m in history]
        r = await c.post(url, headers={"Authorization": f"Bearer {key}"},
                         json={"model": model, "messages": msgs, "max_tokens": 700})
        d = r.json()
        if r.status_code != 200:
            raise RuntimeError(d.get("error", {}).get("message", "LLM request failed"))
        return d["choices"][0]["message"]["content"].strip()


@app.get("/api/health")
async def health():
    return {"ok": True, "provider": provider()}


@app.post("/api/chat")
async def chat(req: Request):
    try:
        body = await req.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON."}, 400)
    pw = os.getenv("APP_PASSWORD")
    if pw and not hmac.compare_digest(str(body.get("password", "")), pw):
        return JSONResponse({"error": "Wrong password."}, 401)

    history = []
    for m in (body.get("history") or [])[-30:]:
        txt = str(m.get("text", ""))[:8000]
        if txt and m.get("role") in ("user", "model"):
            history.append({"role": m["role"], "text": txt})
    if not history or history[-1]["role"] != "user":
        return JSONResponse({"error": "Send a user message."}, 400)

    kind, arg = route_intent(history[-1]["text"])
    if kind == "open_browser":
        return {"reply": "Opening Google in a new tab.", "open_url": "https://www.google.com"}
    if kind == "open_vscode":
        return {"reply": "Opening VS Code for the Web in a new tab.", "open_url": "https://vscode.dev"}
    if kind == "search_google":
        return {"reply": f"Searching Google for: '{arg}'",
                "open_url": "https://www.google.com/search?q=" + urllib.parse.quote_plus(arg)}

    if provider() == "none":
        return {"reply": "No API key is configured. Add GEMINI_API_KEY in Vercel -> Settings -> Environment Variables and redeploy."}
    try:
        return {"reply": await ask_llm(history)}
    except Exception as exc:
        return JSONResponse({"error": str(exc)}, 502)
