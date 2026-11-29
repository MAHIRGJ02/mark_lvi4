"""
actions.py — Safe, explicit action implementations for F.A.I.T.H.

Four Allowed Core Functions:
1. AI conversation: Handled via ai_client integration.
2. Open Browser: Safely launches Google Chrome (or system browser fallback) without shell execution.
3. Open Visual Studio Code: Safely launches VS Code from known paths without arbitrary shell execution.
4. Google Search: Safely URL-encodes user queries and opens them in the browser.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import urllib.parse
import webbrowser
from typing import Tuple


def find_chrome() -> str | None:
    """Safely locate the Google Chrome executable without running shell commands."""
    # 1. Check if chrome is directly on system PATH
    for name in ("chrome", "chrome.exe", "google-chrome", "google-chrome-stable"):
        found = shutil.which(name)
        if found:
            return found

    # 2. Check standard Windows installation directories
    if platform.system() == "Windows":
        candidates = [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        ]
        for path in candidates:
            if os.path.isfile(path):
                return path

    # 3. macOS standard paths
    elif platform.system() == "Darwin":
        mac_path = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        if os.path.isfile(mac_path):
            return mac_path

    # 4. Linux standard paths
    elif platform.system() == "Linux":
        for path in ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium-browser"):
            if os.path.isfile(path):
                return path

    return None


def find_vscode() -> str | None:
    """Safely locate Visual Studio Code executable without arbitrary execution."""
    # 1. Check PATH
    for name in ("code", "code.cmd", "code.exe"):
        found = shutil.which(name)
        if found:
            # If code.cmd or code on Windows, verify target or use directly
            return found

    # 2. Windows known locations
    if platform.system() == "Windows":
        candidates = [
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe"),
            os.path.expandvars(r"%ProgramFiles%\Microsoft VS Code\Code.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft VS Code\Code.exe"),
        ]
        for path in candidates:
            if os.path.isfile(path):
                return path

    # 3. macOS known location
    elif platform.system() == "Darwin":
        mac_path = "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code"
        if os.path.isfile(mac_path):
            return mac_path

    # 4. Linux known location
    elif platform.system() == "Linux":
        for path in ("/usr/bin/code", "/snap/bin/code"):
            if os.path.isfile(path):
                return path

    return None


def open_browser() -> Tuple[bool, str]:
    """
    Function 2: Open Google Chrome safely.
    Returns (success: bool, message: str).
    """
    chrome_path = find_chrome()
    if chrome_path:
        try:
            # Safe process launch: argument list without shell=True prevents injection
            subprocess.Popen([chrome_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, "Google Chrome opened successfully."
        except Exception as e:
            return False, f"Failed to start Google Chrome: {e}"

    # If Chrome is not found, report clearly rather than silently failing
    return False, "Google Chrome is not installed or was not found in standard paths."


def open_vscode() -> Tuple[bool, str]:
    """
    Function 3: Open Visual Studio Code safely.
    Returns (success: bool, message: str).
    """
    vscode_path = find_vscode()
    if vscode_path:
        try:
            # Safe process launch without shell=True
            subprocess.Popen([vscode_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, "Visual Studio Code opened successfully."
        except Exception as e:
            return False, f"Failed to start Visual Studio Code: {e}"

    return False, "Visual Studio Code is not installed or was not found in standard paths."


def search_google(query: str) -> Tuple[bool, str]:
    """
    Function 4: Safely perform a Google search in the browser.
    Encodes query with urllib.parse.quote_plus to prevent command injection.
    """
    clean_query = query.strip()
    if not clean_query:
        return False, "Please provide a query to search on Google."

    # Standard URL encoding for spaces and special characters
    encoded_query = urllib.parse.quote_plus(clean_query)
    url = f"https://www.google.com/search?q={encoded_query}"

    try:
        # Check if Chrome is available to open URL directly, else use default browser
        chrome_path = find_chrome()
        if chrome_path:
            subprocess.Popen([chrome_path, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            webbrowser.open(url)
        return True, f"Searching Google for: '{clean_query}'"
    except Exception as e:
        return False, f"Could not launch browser for search: {e}"


def route_intent(user_input: str) -> Tuple[str, str]:
    """
    Deterministic action router:
    Checks if user_input matches one of the three command actions:
    - 'open_browser'
    - 'open_vscode'
    - 'search_google'
    Otherwise returns 'ai_conversation'.

    Returns (action_type: str, action_arg: str).
    """
    text = user_input.strip()
    lower = text.lower()

    # 1. Check for open browser / Chrome intent
    browser_phrases = (
        "open chrome", "launch chrome", "start chrome",
        "open browser", "launch browser", "start browser",
        "open google chrome"
    )
    if lower in browser_phrases:
        return "open_browser", ""

    # 2. Check for open VS Code intent
    vscode_phrases = (
        "open vscode", "open vs code", "launch vscode", "launch vs code",
        "start vscode", "start vs code", "open visual studio code",
        "launch visual studio code"
    )
    if lower in vscode_phrases:
        return "open_vscode", ""

    # 3. Check for Google search intent
    search_prefixes = (
        "search google for ", "search google ", "google search for ",
        "google search ", "google ", "search for ", "search "
    )
    for prefix in search_prefixes:
        if lower.startswith(prefix):
            query = text[len(prefix):].strip()
            if query:
                return "search_google", query

    # Default fallback: Send to LLM
    return "ai_conversation", text
