"""Shared logic for the Vercel functions (no third-party packages needed)."""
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
