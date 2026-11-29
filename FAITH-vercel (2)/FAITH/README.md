# 🏔️ F.A.I.T.H. — Intelligent Desktop Assistant
### Refactored & Simplified from Mark LVI for Academic / Practical College Demonstration

**F.A.I.T.H.** (*Feedback-Driven Automated Intelligent Telemetric Hub*) is a lightweight, beginner-readable desktop AI agent built in Python and PyQt6. It provides a modern, high-key glassmorphism desktop interface with a serene mountain landscape backdrop, an animated 3D iridescent assistant orb, real-time activity tracking, and clean chat interaction.

---

## 🎯 Supported Core Functions

The agent intentionally focuses on four explainable, reliable, and secure functions:

1. **AI Conversation (`ai_client.py`)**:
   - Answers everyday student and technical questions via Google Gemini (or OpenAI / Groq).
   - If no API key is set, provides an informative offline guidance message without crashing.
2. **Open Google Chrome (`actions.open_browser`)**:
   - Safely locates the installed Google Chrome binary (Windows Registry/Program Files/PATH).
   - Launches via an argument vector without `shell=True` to prevent command injection.
   - Reports a clear error if Chrome is not installed rather than falsely claiming success.
3. **Open Visual Studio Code (`actions.open_vscode`)**:
   - Discovers installed VS Code through standard local user and program paths.
   - Launches safely without executing arbitrary shell strings.
4. **Google Web Search (`actions.search_google`)**:
   - Takes a search query from the user and safely encodes spaces and symbols using `urllib.parse.quote_plus`.
   - Opens the search results directly in the browser.

---

## 📁 Project Structure

```text
Mark-LVI-main/
├── main.py                 # Application entry point, event loop & thread dispatch
├── ui.py                   # PyQt6 desktop window, glassmorphism cards & avatar
├── ai_client.py            # Gemini / OpenAI / Groq LLM integration with fallback
├── actions.py              # Four safe, explicit functions & deterministic router
├── voice_input.py          # Speech recognition audio capture via sounddevice
├── voice_output.py         # Text-to-speech audio via Windows SAPI (SpVoice)
├── test_faith_agent.py     # Automated 10-point test verification suite
├── assets/
│   ├── mountains.jpg       # Local mountain background asset (high-key aesthetic)
│   └── assistant.png       # 3D iridescent assistant avatar orb asset
├── .env.example            # Environment variable template
├── .gitignore              # Ignores secrets (.env) and temporary files
├── requirements.txt        # Python dependency manifest
├── README.md               # User & project documentation
└── PRACTICAL_VIVA.md       # Architecture diagrams, concept breakdown & viva Q&A
```

---

## ⚡ Setup & Launch Instructions

### 1. Requirements
- Python 3.10+ (tested on Python 3.14)
- Windows, macOS, or Linux (Windows recommended for native SAPI voice)

### 2. Install Dependencies
```bash
pip install -r desktop/requirements.txt
```
*(Key libraries: `PyQt6`, `google-genai`, `python-dotenv`, `sounddevice`, `SpeechRecognition`, `pillow`)*

### 3. Configure API Key (Optional)
Copy `.env.example` to `.env` and insert your Gemini API key:
```bash
cp .env.example .env
```
In `.env`:
```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```
> **Note:** Desktop actions (Open Chrome, Open VS Code, Google Search) work immediately without an API key!

### 4. Run the Application
```bash
python main.py
```

### 5. Run the Automated Test Suite
```bash
python test_faith_agent.py
```

---

## 🔄 How a Request Flows Through F.A.I.T.H.

```text
[User Input: Text or Voice]
             │
             ▼
      [UI Thread (ui.py)]
             │ Emits message & logs activity
             ▼
   [Worker Thread in main.py]
             │
             ├──► [actions.route_intent()]
             │           │
             │           ├── "open chrome"  ──► actions.open_browser()  ──► subprocess.Popen
             │           ├── "open vscode"  ──► actions.open_vscode()   ──► subprocess.Popen
             │           ├── "search ..."   ──► actions.search_google() ──► webbrowser / Chrome
             │           │
             │           └── Default        ──► ai_client.ask_ai()      ──► Google Gemini API
             │
             ▼
     [Result Generated]
             │
             ├──► UI Signal: Updates Chat Bubble & Activity Log
             ├──► UI Signal: Updates Status Badge (IDLE, THINKING, SPEAKING)
             └──► voice_output.speak(): Asynchronously reads response
```

---

## 🧪 Manual Test Steps

1. **Start the App**: Run `python main.py`. Verify that the ivory/white glass window appears with the mountain background and animated 3D orb.
2. **AI Question**: Type `"Explain recursion with an example"` and press Send. Confirm the response appears in the conversation panel.
3. **Open Chrome**: Click the **🌐 Open Chrome** quick action card or type `"open chrome"`. Confirm Google Chrome launches.
4. **Open VS Code**: Click the **💻 Open VS Code** quick action card or type `"open vscode"`. Confirm VS Code launches.
5. **Google Search**: Type `"search google for quantum computing algorithms"`. Confirm the default browser opens with the properly encoded search URL.
6. **Voice Input**: Click the microphone icon (🎙️), speak `"Open Chrome"`, and verify that the audio is captured and routed.
7. **Clean Exit**: Close the application window. Verify that the process terminates cleanly without hanging threads.

---

## ⚠️ Known Limitations
- Voice synthesis uses native Windows SAPI; on macOS/Linux it falls back to system speech or text display.
- Speech recognition requires a working internet connection to query Google's STT endpoint.
- If Google Chrome or VS Code is installed in a non-standard custom folder not on PATH, manual path specification or adding to PATH is required.

---

## 🌐 Deploying the web version on Vercel

The desktop app now lives in `desktop/` (run it with `cd desktop && python main.py`).
The folders Vercel uses are `public/` (chat page) and `api/` (serverless functions, no extra packages).

1. Push this folder to GitHub and import it in Vercel (Framework Preset: **Other**, no build command).
2. Settings → Environment Variables: add `GEMINI_API_KEY` (and optionally `APP_PASSWORD`). Redeploy.
3. Check `https://<your-site>/api/health` → should show `"provider": "gemini"`.
