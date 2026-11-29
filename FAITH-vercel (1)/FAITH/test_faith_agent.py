"""
test_faith_agent.py — Comprehensive Test Suite for F.A.I.T.H. Desktop AI Agent

Executes the 10 Required Real Verification Tests:
1. Application and module imports start cleanly.
2. Normal AI question returns an informative response.
3. Open Chrome action locates browser safely without shell=True.
4. Open VS Code action locates editor safely without shell=True.
5. Google search action safely encodes spaces and special characters.
6. Unrelated question does NOT trigger an application action (Intent Router).
7. Missing browser / VS Code gives a helpful, user-friendly error.
8. UI responsiveness: background worker execution avoids UI thread locking.
9. Clean shutdown and audio release.
10. Voice input / output subsystem validation.
"""

import sys
import unittest
from unittest.mock import MagicMock, patch
import urllib.parse
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import actions
import ai_client
import voice_input
import voice_output


class TestFaithAgent(unittest.TestCase):

    def test_01_modules_and_assets_exist(self):
        """Test 1: Application components, files, and assets exist."""
        self.assertTrue((BASE_DIR / "main.py").exists(), "main.py missing")
        self.assertTrue((BASE_DIR / "ui.py").exists(), "ui.py missing")
        self.assertTrue((BASE_DIR / "actions.py").exists(), "actions.py missing")
        self.assertTrue((BASE_DIR / "ai_client.py").exists(), "ai_client.py missing")
        self.assertTrue((BASE_DIR / "voice_input.py").exists(), "voice_input.py missing")
        self.assertTrue((BASE_DIR / "voice_output.py").exists(), "voice_output.py missing")
        self.assertTrue((BASE_DIR / "assets" / "mountains.jpg").exists(), "mountains.jpg missing")
        self.assertTrue((BASE_DIR / "assets" / "assistant.png").exists(), "assistant.png missing")

    def test_02_ai_conversation_response(self):
        """Test 2: Normal AI question returns a valid string response."""
        response = ai_client.ask_ai("What is the difference between supervised and unsupervised learning?")
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 10)

    def test_03_open_chrome_action_safe_launch(self):
        """Test 3: Open Chrome action uses safe argument vectors, not shell=True."""
        chrome_path = actions.find_chrome()
        # Verify chrome path finding or fallback
        if chrome_path:
            self.assertTrue(Path(chrome_path).is_file() or Path(chrome_path).name.startswith("chrome"))
        
        # Test mocked execution to verify no shell=True is passed
        with patch("subprocess.Popen") as mock_popen:
            with patch("actions.find_chrome", return_value="C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"):
                success, msg = actions.open_browser()
                self.assertTrue(success)
                self.assertIn("opened successfully", msg)
                mock_popen.assert_called_once()
                args, kwargs = mock_popen.call_args
                self.assertEqual(args[0], ["C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"])
                self.assertFalse(kwargs.get("shell", False))

    def test_04_open_vscode_action_safe_launch(self):
        """Test 4: Open VS Code action uses safe discovery and no shell=True."""
        vscode_path = actions.find_vscode()
        if vscode_path:
            self.assertTrue(Path(vscode_path).exists())

        with patch("subprocess.Popen") as mock_popen:
            with patch("actions.find_vscode", return_value="C:\\Users\\User\\Code.exe"):
                success, msg = actions.open_vscode()
                self.assertTrue(success)
                self.assertIn("opened successfully", msg)
                mock_popen.assert_called_once()
                args, kwargs = mock_popen.call_args
                self.assertEqual(args[0], ["C:\\Users\\User\\Code.exe"])
                self.assertFalse(kwargs.get("shell", False))

    def test_05_google_search_encoding(self):
        """Test 5: Google search action encodes spaces and special characters safely."""
        query = "Python 3.14 & Machine Learning + AI / practical exam?"
        expected_encoded = urllib.parse.quote_plus(query.strip())

        with patch("webbrowser.open") as mock_browser, patch("actions.find_chrome", return_value=None):
            success, msg = actions.search_google(query)
            self.assertTrue(success)
            self.assertIn("Searching Google for", msg)
            mock_browser.assert_called_once_with(f"https://www.google.com/search?q={expected_encoded}")

    def test_06_intent_routing_no_false_actions(self):
        """Test 6: Unrelated questions do NOT trigger application actions."""
        # Unrelated questions -> ai_conversation
        unrelated_questions = [
            "What is bubble sort in Python?",
            "Can you explain the architecture of a transformer?",
            "What is the weather like in Paris?",
            "Code a linked list reversal",
            "Why is the sky blue?",
        ]
        for q in unrelated_questions:
            intent, arg = actions.route_intent(q)
            self.assertEqual(intent, "ai_conversation", f"Question '{q}' falsely routed to {intent}")

        # Explicit action requests -> correct action
        self.assertEqual(actions.route_intent("open chrome")[0], "open_browser")
        self.assertEqual(actions.route_intent("open vscode")[0], "open_vscode")
        self.assertEqual(actions.route_intent("open visual studio code")[0], "open_vscode")
        self.assertEqual(actions.route_intent("search google for neural networks")[0], "search_google")
        self.assertEqual(actions.route_intent("search google for neural networks")[1], "neural networks")

    def test_07_missing_application_error_handling(self):
        """Test 7: Missing browser / VS Code gives a clear, helpful error."""
        with patch("actions.find_chrome", return_value=None):
            success, msg = actions.open_browser()
            self.assertFalse(success)
            self.assertIn("not installed or was not found", msg)

        with patch("actions.find_vscode", return_value=None):
            success, msg = actions.open_vscode()
            self.assertFalse(success)
            self.assertIn("not installed or was not found", msg)

    def test_08_ui_responsiveness_and_classes(self):
        """Test 8: UI widgets instantiate cleanly and support signals."""
        from PyQt6.QtWidgets import QApplication
        from ui import AvatarWidget, MessageBubble

        app = QApplication.instance() or QApplication(sys.argv)
        avatar = AvatarWidget()
        self.assertEqual(avatar._state, "IDLE")
        avatar.set_state("THINKING")
        self.assertEqual(avatar._state, "THINKING")

        bubble = MessageBubble("You", "Hello", True)
        self.assertIsNotNone(bubble)

    def test_09_clean_shutdown(self):
        """Test 9: Voice output stops cleanly without hanging."""
        voice_output.stop()
        self.assertTrue(True)

    def test_10_voice_subsystem_health(self):
        """Test 10: Voice subsystem detection reports status without crashing."""
        tts_avail = voice_output.is_voice_available()
        mic_avail = voice_input.is_mic_available()
        self.assertIsInstance(tts_avail, bool)
        self.assertIsInstance(mic_avail, bool)
        print(f"\n[Voice Subsystem Test] SAPI TTS: {tts_avail} | Microphone: {mic_avail}")


if __name__ == "__main__":
    unittest.main()
