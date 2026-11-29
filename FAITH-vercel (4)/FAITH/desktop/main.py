"""
main.py — Application Entry Point and Main Flow for F.A.I.T.H.
(Feedback-Driven Automated Intelligent Telemetric Hub / Intelligent Desktop Assistant)

Supports the Four Core Functions:
1. AI conversation — Answer normal questions using existing LLM / API integration.
2. Open Chrome / browser — Launch installed browser safely without arbitrary shell.
3. Open Visual Studio Code — Launch VS Code from known executable paths safely.
4. Google search — Safely URL-encode queries and open in browser.

Preserves text input and speech output/input gracefully.
"""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

from PyQt6.QtWidgets import QApplication

# Ensure current directory is in sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import actions
import ai_client
import voice_input
import voice_output
from ui import FaithMainWindow


class FaithAgentApp:
    """Coordinates UI events, background task dispatching, and action execution."""

    def __init__(self, window: FaithMainWindow):
        self.window = window
        self._is_busy = False

        # Initial greeting and activity log
        self.window.activity_logged.emit("System initialized. Ready.")
        provider = ai_client.get_configured_provider()
        if provider != "none":
            self.window.activity_logged.emit(f"AI Provider active: {provider.upper()}")
        else:
            self.window.activity_logged.emit("AI Provider: Offline demo mode (No API key found in .env)")

        mic_status = "Available" if voice_input.is_mic_available() else "Not detected"
        tts_status = "Available (SAPI)" if voice_output.is_voice_available() else "Unavailable"
        self.window.activity_logged.emit(f"Microphone: {mic_status} | Voice Output: {tts_status}")

        # Post initial welcoming assistant bubble
        welcome_text = (
            "Hello! I am F.A.I.T.H., your desktop AI assistant.\n"
            "I can converse with you, launch Google Chrome, launch Visual Studio Code, "
            "or search Google. How may I help you today?"
        )
        self.window.message_received.emit("F.A.I.T.H.", welcome_text, False)

    def handle_user_input(self, text: str):
        """Dispatches user text input to the action router or AI conversation."""
        if not text.strip() or self._is_busy:
            return

        self._is_busy = True
        self.window.inputs_enabled.emit(False)
        self.window.message_received.emit("You", text, True)
        self.window.activity_logged.emit(f"User input: '{text}'")

        def _worker():
            try:
                # 1. Intent routing
                action_type, action_arg = actions.route_intent(text)
                self.window.activity_logged.emit(f"Action router matched intent: {action_type}")

                if action_type == "open_browser":
                    self.window.status_changed.emit("THINKING", "Opening Google Chrome...")
                    success, msg = actions.open_browser()
                    state = "IDLE" if success else "ERROR"
                    self.window.activity_logged.emit(f"Chrome launch result: {msg}")
                    self.window.message_received.emit("F.A.I.T.H.", msg, False)
                    self.window.status_changed.emit("SPEAKING", msg)
                    voice_output.speak(msg)
                    self.window.status_changed.emit(state, "Ready.")

                elif action_type == "open_vscode":
                    self.window.status_changed.emit("THINKING", "Opening Visual Studio Code...")
                    success, msg = actions.open_vscode()
                    state = "IDLE" if success else "ERROR"
                    self.window.activity_logged.emit(f"VS Code launch result: {msg}")
                    self.window.message_received.emit("F.A.I.T.H.", msg, False)
                    self.window.status_changed.emit("SPEAKING", msg)
                    voice_output.speak(msg)
                    self.window.status_changed.emit(state, "Ready.")

                elif action_type == "search_google":
                    self.window.status_changed.emit("THINKING", f"Searching Google for '{action_arg}'...")
                    success, msg = actions.search_google(action_arg)
                    state = "IDLE" if success else "ERROR"
                    self.window.activity_logged.emit(f"Google search result: {msg}")
                    self.window.message_received.emit("F.A.I.T.H.", msg, False)
                    self.window.status_changed.emit("SPEAKING", msg)
                    voice_output.speak(f"Searching Google for {action_arg}")
                    self.window.status_changed.emit(state, "Ready.")

                else:
                    # Normal AI conversation
                    self.window.status_changed.emit("THINKING", "Thinking...")
                    response = ai_client.ask_ai(text)
                    self.window.activity_logged.emit("AI response generated.")
                    self.window.message_received.emit("F.A.I.T.H.", response, False)
                    self.window.status_changed.emit("SPEAKING", "Speaking response...")

                    # Speak the first sentence or concise reply
                    first_sentence = response.split("\n")[0]
                    if len(first_sentence) > 140:
                        first_sentence = first_sentence[:140] + "..."
                    voice_output.speak(first_sentence)
                    self.window.status_changed.emit("IDLE", "Ready.")

            except Exception as e:
                err_msg = f"An error occurred: {e}"
                self.window.activity_logged.emit(f"Error: {e}")
                self.window.message_received.emit("F.A.I.T.H.", err_msg, False)
                self.window.status_changed.emit("ERROR", "Error encountered.")
            finally:
                self._is_busy = False
                self.window.inputs_enabled.emit(True)

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()

    def handle_direct_action(self, action_name: str, arg: str = ""):
        """Triggered directly by Quick Action buttons."""
        if action_name == "open_browser":
            self.handle_user_input("open chrome")
        elif action_name == "open_vscode":
            self.handle_user_input("open vscode")
        elif action_name == "search_google":
            if arg:
                self.handle_user_input(f"search google for {arg}")
            else:
                self.handle_user_input("search google for Python AI")

    def handle_mic_press(self):
        """Starts voice recognition recording in the background."""
        if self._is_busy:
            return

        if not voice_input.is_mic_available():
            self.window.activity_logged.emit("Microphone error: No microphone detected on this system.")
            self.window.message_received.emit(
                "F.A.I.T.H.",
                "Microphone input is not available on this machine. Please use the text input below.",
                False,
            )
            return

        self._is_busy = True
        self.window.inputs_enabled.emit(False)
        self.window.status_changed.emit("LISTENING", "Listening to microphone... Speak now.")
        self.window.activity_logged.emit("Voice input triggered: Recording audio...")

        def _on_status(status_msg: str):
            self.window.status_changed.emit("LISTENING", status_msg)
            self.window.activity_logged.emit(status_msg)

        def _on_result(transcribed_text: str):
            self._is_busy = False
            self.window.activity_logged.emit(f"Speech recognized: '{transcribed_text}'")
            self.handle_user_input(transcribed_text)

        def _on_error(err_msg: str):
            self._is_busy = False
            self.window.inputs_enabled.emit(True)
            self.window.activity_logged.emit(f"Voice input error: {err_msg}")
            self.window.status_changed.emit("ERROR", err_msg)
            # Revert to idle after 2.5 seconds
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(2500, lambda: self.window.status_changed.emit("IDLE", "Ready."))

        voice_input.listen_once(
            duration=4.0,
            on_result=_on_result,
            on_error=_on_error,
            on_status=_on_status,
        )


def main():
    """Main application startup."""
    # Ensure Windows high DPI scaling looks crisp
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
    app = QApplication(sys.argv)
    app.setApplicationName("F.A.I.T.H. Assistant")

    agent_app = None

    def on_send(text: str):
        if agent_app:
            agent_app.handle_user_input(text)

    def on_action(action: str, arg: str):
        if agent_app:
            agent_app.handle_direct_action(action, arg)

    def on_mic():
        if agent_app:
            agent_app.handle_mic_press()

    window = FaithMainWindow(
        on_send_handler=on_send,
        on_action_handler=on_action,
        on_mic_handler=on_mic,
    )
    agent_app = FaithAgentApp(window)

    # Ensure speech is stopped and resources released when exiting
    app.aboutToQuit.connect(voice_output.stop)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()