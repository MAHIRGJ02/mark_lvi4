# 🎓 F.A.I.T.H. Practical & Viva Examination Study Guide

This document is designed for the college practical exam and viva voce. It explains the design, architecture, internal mechanisms, and Python concepts behind **F.A.I.T.H.** (*Feedback-Driven Automated Intelligent Telemetric Hub*).

---

## 🏛️ 1. High-Level Architecture Diagram

```mermaid
graph TD
    User([User: Keyboard or Microphone]) -->|Text or Audio| UI[PyQt6 UI Layer: ui.py]
    UI -->|Worker Thread Dispatch| Main[Event Controller: main.py]

    subgraph Action Routing
        Main -->|Route Text| Router{actions.route_intent}
        Router -->|"open chrome"| ChromeAction[actions.open_browser]
        Router -->|"open vscode"| VSCodeAction[actions.open_vscode]
        Router -->|"search google ..."| SearchAction[actions.search_google]
        Router -->|General Questions| AIAction[ai_client.ask_ai]
    end

    subgraph OS & External Execution
        ChromeAction -->|subprocess.Popen no shell| ChromeApp[(Google Chrome)]
        VSCodeAction -->|subprocess.Popen no shell| VSCodeApp[(Visual Studio Code)]
        SearchAction -->|urllib.parse + browser| GoogleWeb[(Web Browser)]
        AIAction -->|google.genai SDK| GeminiAPI[(Google Gemini Cloud API)]
    end

    subgraph Feedback & Voice
        Main -->|Status & Log Signals| UI
        Main -->|Speak Response| TTS[voice_output.py: Windows SAPI]
        Mic[Microphone Hardware] -->|sounddevice + SpeechRec| STT[voice_input.py]
        STT -->|Transcribed Text| Main
    end
```

---

## 📂 2. Explanation of Retained & Refactored Files

| File | Origin & Role | Key Responsibilities |
| :--- | :--- | :--- |
| `main.py` | Refactored | Entry point of the program. Initializes Qt application, binds UI handlers, coordinates background threads, and enforces thread safety. |
| `ui.py` | Refactored | Implements the white/glassmorphism desktop window in PyQt6. Features the subtle mountain background, 3D iridescent avatar with breathing animation, chat bubbles, and activity monitor. |
| `actions.py` | Reused / Refactored | Encapsulates the 4 safe functions: `open_browser()`, `open_vscode()`, `search_google()`, and deterministic intent matching in `route_intent()`. |
| `ai_client.py` | Reused / Refactored | Handles LLM communication via Google Gemini (`google.genai`), OpenAI, or Groq using keys stored in `.env`. |
| `voice_input.py` | Reused / Adapted | Records audio via `sounddevice` and transcribes using `speech_recognition` in a daemon worker thread. |
| `voice_output.py` | Reused / Adapted | Speaks assistant responses using Windows SAPI (`win32com.client.Dispatch("SAPI.SpVoice")`) asynchronously without GUI freezing. |
| `assets/mountains.jpg`| New Asset | High-key pastel mountain landscape backdrop for glassmorphism aesthetics. |
| `assets/assistant.png`| New Asset | 3D iridescent assistant sphere orb for the visual avatar. |
| `test_faith_agent.py`| New Verification | Automated 10-point test suite for real execution verification. |

### Distinction Between Existing Code and New Refactoring
- **Existing Code Reused**: Process discovery techniques from `core/appidentity.py`, safe subprocess patterns from `actions/open_app.py`, URL formulation from `actions/web_search.py`, Google GenAI / LLM API integration from `core/gemini.py` & `core/llm_client.py`, and system voice synthesis concepts from `providers/tts_system.py`.
- **Refactoring & Simplification**: Consolidated the sprawling 7,000+ line UI and 45 background tools into a clean, modular, 4-function architecture with pure thread-safe PyQt6 signals and zero game-engine overhead.

---

## ⚙️ 3. Core Operational Mechanisms

### A. How the AI API is Called
1. `ai_client.py` reads `GEMINI_API_KEY` from the local `.env` file via `dotenv.load_dotenv()`.
2. Initializes the modern `google.genai.Client(api_key=...)`.
3. Issues `client.models.generate_content(model="gemini-2.5-flash", contents=prompt)`.
4. If no API key is configured, it catches the condition gracefully and returns a descriptive instruction message instead of crashing with an exception.

### B. How the Action Router Chooses an Action
The router uses **deterministic keyword and prefix matching**:
- Exact or normalized phrase match against predefined tuples:
  - `"open chrome"`, `"launch browser"` $\to$ `open_browser`
  - `"open vscode"`, `"launch visual studio code"` $\to$ `open_vscode`
- Prefix extraction:
  - `"search google for <query>"`, `"search for <query>"` $\to$ `search_google`, with `<query>` extracted and stripped.
- Fallback: Any other sentence is categorized as `ai_conversation` and forwarded to the LLM.

### C. Safe Application Launching (Chrome & VS Code)
- **Why `shell=True` was avoided**: Passing user input or unverified strings to `subprocess.Popen(..., shell=True)` exposes the system to command chaining (e.g. `chrome.exe & calc.exe`).
- **Safe Launch**:
  1. Searches known canonical install paths (e.g., `Program Files\Google\Chrome\Application\chrome.exe` and `AppData\Local\Programs\Microsoft VS Code\Code.exe`) and `shutil.which()`.
  2. Launches directly as an argument vector: `subprocess.Popen([executable_path], stdout=..., stderr=...)`.

### D. Safe Google Search URL Formulation
- User search queries may contain spaces, ampersands (`&`), slashes, or quotes.
- `urllib.parse.quote_plus(query)` replaces spaces with `+` and escapes unsafe characters (e.g. `&` becomes `%26`).
- Constructs `https://www.google.com/search?q={encoded}` and opens via `subprocess.Popen([chrome_path, url])` or `webbrowser.open(url)`.

---

## 🐍 4. Python Concepts Demonstrated in the Project

1. **Functions & Type Hinting**: Functions use clear annotations (`str`, `Tuple[bool, str]`, `Optional[Callable]`) for clarity and explainability.
2. **Modules & Imports**: Separation of concerns across `main.py`, `ui.py`, `actions.py`, and `ai_client.py`.
3. **Exception Handling (`try-except-finally`)**: Network timeouts, missing executables, and audio recording errors are caught and surfaced via friendly UI messages.
4. **Environment Variables**: Sensitive API keys are isolated in `.env` and loaded at runtime via `python-dotenv`.
5. **Subprocesses (`subprocess.Popen`)**: Non-blocking operating system process execution with controlled argument lists.
6. **URL Encoding (`urllib.parse`)**: Web security standard for sanitizing query strings.
7. **Multi-Threading (`threading.Thread`)**: Heavy I/O (network requests, audio recording, speech synthesis) runs in background worker threads.
8. **Qt Event Loop & Signals (`pyqtSignal`)**: Thread-safe communication ensuring that background threads never touch GUI elements directly, preventing crashes.

---

## 💡 5. Top 15 Viva Voce Questions & Answers

#### Q1: What is the main objective of this project?
**Answer**: To design a modular, safe, and explainable desktop AI agent capable of natural language conversation and controlled desktop automation (opening Chrome, launching VS Code, and performing web searches).

#### Q2: Why did you refactor the original Mark LVI codebase?
**Answer**: The original Mark LVI project had over 40,000 lines, 21 action modules, aircraft tracking, and complex 3D meshes that were difficult to explain in a college practical. We refactored it into a clean, 4-function modular system while preserving the core logic.

#### Q3: How do you avoid the GUI freezing during slow AI or voice requests?
**Answer**: We offload slow I/O operations (API calls, microphone listening, TTS) to background worker threads using Python's `threading.Thread`. When results are ready, thread-safe PyQt signals (`pyqtSignal`) update the UI on the main thread.

#### Q4: Why is using `subprocess.Popen([path], shell=False)` safer than `shell=True`?
**Answer**: With `shell=True`, the command string is evaluated by the operating system command interpreter, leaving it vulnerable to command injection. With argument vectors and `shell=False`, the executable and arguments are passed directly to the operating system kernel.

#### Q5: How does the application find Google Chrome and VS Code on Windows?
**Answer**: It checks two reliable mechanisms: standard Windows system locations (`Program Files`, `Program Files (x86)`, and `%LOCALAPPDATA%`), and the system `PATH` using `shutil.which()`.

#### Q6: What happens if Chrome or VS Code is not installed on the system?
**Answer**: The application detects that the executable path does not exist and returns `(False, "Google Chrome is not installed or was not found in standard paths.")`. The UI displays an error badge and logs the event without crashing.

#### Q7: How are special characters handled in Google searches?
**Answer**: We use Python's `urllib.parse.quote_plus()`, which encodes spaces into `+` and converts characters like `?`, `&`, and `#` into their standard percent-encoded hexadecimal representations (e.g., `%26`).

#### Q8: What design pattern is used to route user commands?
**Answer**: A **Deterministic Intent Router**. It evaluates incoming text against known command patterns and prefixes. If a pattern matches, it dispatches to the corresponding system action; otherwise, it defaults to the conversational AI client.

#### Q9: How are API keys secured in this project?
**Answer**: API keys are stored in an external `.env` file that is loaded at runtime via `python-dotenv`. The `.env` file is excluded from version control via `.gitignore`, and a `.env.example` template is provided for configuration.

#### Q10: How does the application function if no API key is provided?
**Answer**: It falls back to an offline guidance mode. The application starts normally, all 3 desktop actions continue to work, and conversational queries receive a polite message explaining how to add an API key.

#### Q11: How is the text-to-speech (TTS) output implemented?
**Answer**: On Windows, it uses the native Speech API (`SAPI.SpVoice`) via `win32com.client`. It requires zero external cloud subscriptions and runs asynchronously inside a worker thread.

#### Q12: How is voice input captured and transcribed?
**Answer**: Microphone audio is captured as 16-bit PCM samples using `sounddevice`, wrapped in `speech_recognition.AudioData`, and transcribed using Google's free speech recognition endpoint.

#### Q13: What is the purpose of PyQt6 signals in this architecture?
**Answer**: In GUI frameworks, modifying visual widgets from a secondary thread causes race conditions and memory faults. `pyqtSignal` safely queues messages from background worker threads into the main Qt event loop.

#### Q14: How is the visual glassmorphism effect achieved in PyQt6?
**Answer**: In `ui.py`, `paintEvent()` renders the local mountain backdrop and coats it with a semi-transparent RGBA ivory overlay (`rgba(250, 252, 255, 215)`), while individual cards use translucent stylesheets (`rgba(255, 255, 255, 0.85)`).

#### Q15: How did you verify the stability of the application?
**Answer**: We built an automated test suite (`test_faith_agent.py`) covering 10 validation points: module integrity, AI responses, safe Chrome launching, safe VS Code launching, URL sanitization, intent classification, missing app handling, UI responsiveness, clean shutdown, and voice device detection.
