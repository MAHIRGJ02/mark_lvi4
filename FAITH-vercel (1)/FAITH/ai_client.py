"""
ai_client.py — Existing LLM / API Client Integration for F.A.I.T.H.

Supports:
1. Google Gemini (primary default, using google.genai or google.generativeai)
2. OpenAI (ChatGPT models via openai SDK)
3. Groq (ultra-fast open-weight models via groq SDK)
4. Graceful offline/demo fallback when no API key is supplied
"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file located at repository root
_ENV_PATH = Path(__file__).resolve().parent / ".env"
if _ENV_PATH.exists():
    load_dotenv(dotenv_path=_ENV_PATH)
else:
    load_dotenv()


def get_configured_provider() -> str:
    """Detect which provider API key is configured in the environment."""
    if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
        return "gemini"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("GROQ_API_KEY"):
        return "groq"
    return "none"


def ask_gemini(prompt: str, api_key: str) -> str:
    """Send user prompt to Google Gemini model."""
    # Try the modern google.genai SDK first
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        # Using fast flash model
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        if response and response.text:
            return response.text.strip()
    except Exception as e_new:
        # Fallback to legacy google.generativeai if available
        try:
            import google.generativeai as genai_legacy
            genai_legacy.configure(api_key=api_key)
            model = genai_legacy.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(prompt)
            if response and response.text:
                return response.text.strip()
        except Exception as e_legacy:
            return f"Gemini API Error: {e_new} (Legacy fallback error: {e_legacy})"

    return "No response received from Gemini."


def ask_openai(prompt: str, api_key: str) -> str:
    """Send user prompt to OpenAI API."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are F.A.I.T.H., a helpful and concise desktop AI assistant."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"OpenAI API Error: {e}"


def ask_groq(prompt: str, api_key: str) -> str:
    """Send user prompt to Groq API."""
    try:
        from groq import Groq
        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are F.A.I.T.H., a helpful and concise desktop AI assistant."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Groq API Error: {e}"


def ask_ai(prompt: str) -> str:
    """
    Main entry point for AI conversation.
    Dispatches to configured provider or provides a clear guidance message.
    """
    provider = get_configured_provider()

    if provider == "gemini":
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        return ask_gemini(prompt, key)
    elif provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        return ask_openai(prompt, key)
    elif provider == "groq":
        key = os.getenv("GROQ_API_KEY")
        return ask_groq(prompt, key)
    else:
        # Informative fallback if no key has been placed in .env
        return (
            "Hello! I am F.A.I.T.H., your desktop AI assistant.\n\n"
            "To enable live AI conversation, please add your API key to the '.env' file:\n"
            "  GEMINI_API_KEY=your_key_here\n\n"
            "Note: My desktop actions (Open Chrome, Open VS Code, Google Search) work "
            "immediately without any API key!"
        )
