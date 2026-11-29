"""
ui.py — Professional White / Glass Desktop UI for F.A.I.T.H.
Built with PyQt6 using a modern glassmorphism aesthetic:
- Subtle mountain landscape background asset (assets/mountains.jpg)
- Translucent white/glass cards with rounded corners and gentle borders
- Central 3D-style assistant avatar orb (assets/assistant.png) with gentle breathing animation
- Real application states: IDLE, LISTENING, THINKING, SPEAKING, ERROR
- Conversation history panel with styled chat bubbles
- Four quick action cards: Ask AI, Open Chrome, Open VS Code, Google Search
- Real-time activity log for actual events and error reports
- Text input, Send button, and Microphone button
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import (
    QObject, QPoint, QRectF, QSize, Qt, QTimer, pyqtSignal,
)
from PyQt6.QtGui import (
    QBrush, QColor, QFont, QIcon, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QPushButton, QScrollArea,
    QSizePolicy, QSplitter, QTextEdit, QVBoxLayout, QWidget,
)

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
BG_IMAGE_PATH = ASSETS_DIR / "mountains.jpg"
AVATAR_IMAGE_PATH = ASSETS_DIR / "assistant.png"


class AvatarWidget(QWidget):
    """
    Central 3D-style avatar display widget.
    Renders the assistant avatar image with a subtle glowing pulse and smooth breathing animation.
    """

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedSize(140, 140)
        self._pixmap = QPixmap(str(AVATAR_IMAGE_PATH))
        self._scale = 1.0
        self._scale_direction = 1
        self._glow_alpha = 90
        self._state = "IDLE"

        # Animation timer (30 FPS)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate_tick)
        self._timer.start(33)

    def set_state(self, state: str):
        self._state = state
        self.update()

    def _animate_tick(self):
        # Subtle breathing scale oscillation between 0.97 and 1.03
        speed = 0.0018 if self._state in ("IDLE", "SPEAKING") else 0.004
        self._scale += speed * self._scale_direction
        if self._scale >= 1.03:
            self._scale = 1.03
            self._scale_direction = -1
        elif self._scale <= 0.97:
            self._scale = 0.97
            self._scale_direction = 1
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        cx, cy = self.width() / 2, self.height() / 2

        # Draw ambient glow behind avatar according to state
        glow_colors = {
            "IDLE": QColor(140, 180, 255, 60),
            "LISTENING": QColor(99, 102, 241, 110),
            "THINKING": QColor(245, 158, 11, 100),
            "SPEAKING": QColor(16, 185, 129, 100),
            "ERROR": QColor(239, 68, 68, 100),
        }
        glow_color = glow_colors.get(self._state, glow_colors["IDLE"])

        grad = QRadialGradient(cx, cy, 65)
        grad.setColorAt(0.0, glow_color)
        grad.setColorAt(0.7, QColor(glow_color.red(), glow_color.green(), glow_color.blue(), 25))
        grad.setColorAt(1.0, QColor(glow_color.red(), glow_color.green(), glow_color.blue(), 0))
        painter.setBrush(QBrush(grad))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(int(cx - 65), int(cy - 65), 130, 130)

        # Draw Avatar image if loaded, else fallback to circle
        if not self._pixmap.isNull():
            target_size = int(108 * self._scale)
            scaled = self._pixmap.scaled(
                target_size, target_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            # Clip into smooth circle
            path = QPainterPath()
            offset_x = (self.width() - target_size) / 2
            offset_y = (self.height() - target_size) / 2
            path.addEllipse(QRectF(offset_x, offset_y, target_size, target_size))
            painter.setClipPath(path)
            painter.drawPixmap(int(offset_x), int(offset_y), scaled)
        else:
            # Fallback circle if image is missing
            painter.setBrush(QBrush(QColor(120, 160, 240, 200)))
            painter.setPen(QPen(QColor(255, 255, 255), 3))
            painter.drawEllipse(int(cx - 45), int(cy - 45), 90, 90)


class MessageBubble(QFrame):
    """Clean, stylish chat bubble for user and assistant messages."""

    def __init__(self, sender: str, text: str, is_user: bool, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        # Sender header
        header = QLabel(sender)
        header.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        header.setStyleSheet("color: #64748b; background: transparent;")
        layout.addWidget(header)

        # Message body
        body = QLabel(text)
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        body.setFont(QFont("Segoe UI", 10))
        layout.addWidget(body)

        if is_user:
            self.setStyleSheet("""
                MessageBubble {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(238, 242, 255, 0.95), stop:1 rgba(224, 231, 255, 0.95));
                    border: 1px solid rgba(199, 210, 254, 0.8);
                    border-radius: 14px;
                }
                QLabel {
                    color: #1e293b;
                    background: transparent;
                }
            """)
        else:
            self.setStyleSheet("""
                MessageBubble {
                    background: rgba(255, 255, 255, 0.94);
                    border: 1px solid rgba(226, 232, 240, 0.9);
                    border-radius: 14px;
                }
                QLabel {
                    color: #0f172a;
                    background: transparent;
                }
            """)


class FaithMainWindow(QMainWindow):
    """
    Main application window implementing the professional white/glass UI.
    """

    # Thread-safe signals for updating UI from background threads
    status_changed = pyqtSignal(str, str)         # (state, message)
    message_received = pyqtSignal(str, str, bool) # (sender, text, is_user)
    activity_logged = pyqtSignal(str)             # (log_line)
    inputs_enabled = pyqtSignal(bool)             # (enabled)

    def __init__(
        self,
        on_send_handler: Optional[Callable[[str], None]] = None,
        on_action_handler: Optional[Callable[[str, str], None]] = None,
        on_mic_handler: Optional[Callable[[], None]] = None,
    ):
        super().__init__()
        self.setWindowTitle("F.A.I.T.H. — Intelligent Desktop Assistant")
        self.resize(1120, 780)
        self.setMinimumSize(900, 640)

        self._on_send = on_send_handler
        self._on_action = on_action_handler
        self._on_mic = on_mic_handler
        self._bg_pixmap = QPixmap(str(BG_IMAGE_PATH))

        self._connect_signals()
        self._build_ui()

    def _connect_signals(self):
        self.status_changed.connect(self._apply_status)
        self.message_received.connect(self._add_message_bubble)
        self.activity_logged.connect(self._append_activity_log)
        self.inputs_enabled.connect(self._set_inputs_enabled)

    def _build_ui(self):
        # Central transparent widget with outer layout
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(28, 20, 28, 20)
        main_layout.setSpacing(14)

        # ── TOP BAR: Title & Real Status Badge ──────────────────────────────
        top_bar = QWidget()
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(0, 0, 0, 0)

        # Assistant Title and Tagline
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_label = QLabel("F.A.I.T.H.")
        title_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #0f172a; letter-spacing: 1px;")

        subtitle_label = QLabel("Intelligent Desktop Assistant • Mark LVI Simplified")
        subtitle_label.setFont(QFont("Segoe UI", 9))
        subtitle_label.setStyleSheet("color: #64748b;")

        title_box.addWidget(title_label)
        title_box.addWidget(subtitle_label)
        top_bar_layout.addLayout(title_box)

        top_bar_layout.addStretch()

        # State Indicator Badge
        self.status_badge = QLabel("● IDLE")
        self.status_badge.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        self.status_badge.setStyleSheet("""
            background: rgba(241, 245, 249, 0.9);
            color: #475569;
            border: 1px solid #cbd5e1;
            border-radius: 12px;
            padding: 5px 14px;
        """)
        top_bar_layout.addWidget(self.status_badge)

        main_layout.addWidget(top_bar)

        # ── HERO SECTION: 3D Avatar & Welcome ───────────────────────────────
        hero_frame = QFrame()
        hero_frame.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.80);
                border: 1px solid rgba(226, 232, 240, 0.85);
                border-radius: 18px;
            }
        """)
        hero_layout = QVBoxLayout(hero_frame)
        hero_layout.setContentsMargins(20, 16, 20, 16)
        hero_layout.setSpacing(8)
        hero_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.avatar_widget = AvatarWidget(hero_frame)
        hero_layout.addWidget(self.avatar_widget, alignment=Qt.AlignmentFlag.AlignCenter)

        greeting_title = QLabel("Good Day, Operator")
        greeting_title.setFont(QFont("Segoe UI", 15, QFont.Weight.DemiBold))
        greeting_title.setStyleSheet("color: #0f172a; background: transparent;")
        hero_layout.addWidget(greeting_title, alignment=Qt.AlignmentFlag.AlignCenter)

        self.greeting_desc = QLabel("Ready to assist you with AI conversation, Chrome, VS Code, and Google Search.")
        self.greeting_desc.setFont(QFont("Segoe UI", 9))
        self.greeting_desc.setStyleSheet("color: #64748b; background: transparent;")
        hero_layout.addWidget(self.greeting_desc, alignment=Qt.AlignmentFlag.AlignCenter)

        # ── FOUR ACTION CARDS ───────────────────────────────────────────────
        action_bar = QHBoxLayout()
        action_bar.setSpacing(12)

        self.btn_action_ai = self._create_action_card("💬 Ask AI", "General conversation", "#6366f1")
        self.btn_action_chrome = self._create_action_card("🌐 Open Chrome", "Launch web browser", "#0ea5e9")
        self.btn_action_vscode = self._create_action_card("💻 Open VS Code", "Launch code editor", "#2563eb")
        self.btn_action_search = self._create_action_card("🔍 Google Search", "Web search query", "#8b5cf6")

        self.btn_action_ai.clicked.connect(lambda: self._on_quick_action("ai"))
        self.btn_action_chrome.clicked.connect(lambda: self._on_quick_action("chrome"))
        self.btn_action_vscode.clicked.connect(lambda: self._on_quick_action("vscode"))
        self.btn_action_search.clicked.connect(lambda: self._on_quick_action("search"))

        action_bar.addWidget(self.btn_action_ai)
        action_bar.addWidget(self.btn_action_chrome)
        action_bar.addWidget(self.btn_action_vscode)
        action_bar.addWidget(self.btn_action_search)

        hero_layout.addLayout(action_bar)
        main_layout.addWidget(hero_frame)

        # ── MAIN SPLIT: Conversation History & Activity Log ─────────────────
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background: transparent;
                width: 8px;
            }
        """)

        # 1. Chat Area Card
        chat_card = QFrame()
        chat_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.82);
                border: 1px solid rgba(226, 232, 240, 0.85);
                border-radius: 18px;
            }
        """)
        chat_card_layout = QVBoxLayout(chat_card)
        chat_card_layout.setContentsMargins(16, 12, 16, 12)
        chat_card_layout.setSpacing(10)

        chat_header = QLabel("Conversation")
        chat_header.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        chat_header.setStyleSheet("color: #334155; background: transparent;")
        chat_card_layout.addWidget(chat_header)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                border: none;
                background: rgba(241, 245, 249, 0.6);
                width: 6px;
                border-radius: 3px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1;
                min-height: 20px;
                border-radius: 3px;
            }
        """)

        self.chat_container = QWidget()
        self.chat_container.setStyleSheet("background: transparent;")
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(0, 0, 0, 0)
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch()

        self.scroll_area.setWidget(self.chat_container)
        chat_card_layout.addWidget(self.scroll_area)

        # 2. Activity Log Card
        activity_card = QFrame()
        activity_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.82);
                border: 1px solid rgba(226, 232, 240, 0.85);
                border-radius: 18px;
            }
        """)
        activity_layout = QVBoxLayout(activity_card)
        activity_layout.setContentsMargins(16, 12, 16, 12)
        activity_layout.setSpacing(8)

        activity_header = QLabel("Recent Activity")
        activity_header.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        activity_header.setStyleSheet("color: #334155; background: transparent;")
        activity_layout.addWidget(activity_header)

        self.activity_log_view = QTextEdit()
        self.activity_log_view.setReadOnly(True)
        self.activity_log_view.setFont(QFont("Consolas", 8))
        self.activity_log_view.setStyleSheet("""
            QTextEdit {
                background: rgba(248, 250, 252, 0.9);
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                padding: 8px;
                color: #334155;
            }
        """)
        activity_layout.addWidget(self.activity_log_view)

        splitter.addWidget(chat_card)
        splitter.addWidget(activity_card)
        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)

        main_layout.addWidget(splitter, stretch=1)

        # ── BOTTOM BAR: Input Box, Mic, Send ────────────────────────────────
        input_container = QFrame()
        input_container.setStyleSheet("""
            QFrame {
                background: rgba(255, 255, 255, 0.95);
                border: 1px solid rgba(203, 213, 225, 0.9);
                border-radius: 24px;
                padding: 4px;
            }
        """)
        input_layout = QHBoxLayout(input_container)
        input_layout.setContentsMargins(10, 6, 10, 6)
        input_layout.setSpacing(10)

        # Microphone Button
        self.btn_mic = QPushButton("🎙️")
        self.btn_mic.setFixedSize(38, 38)
        self.btn_mic.setToolTip("Click to speak")
        self.btn_mic.setStyleSheet("""
            QPushButton {
                background: #f1f5f9;
                color: #334155;
                border: 1px solid #cbd5e1;
                border-radius: 19px;
                font-size: 15px;
            }
            QPushButton:hover {
                background: #e2e8f0;
                border-color: #94a3b8;
            }
        """)
        self.btn_mic.clicked.connect(self._handle_mic_click)
        input_layout.addWidget(self.btn_mic)

        # Text input field
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Ask a question, or type 'open chrome', 'open vscode', 'search python viva'...")
        self.input_field.setFont(QFont("Segoe UI", 10))
        self.input_field.setStyleSheet("""
            QLineEdit {
                background: transparent;
                border: none;
                color: #0f172a;
                padding: 6px;
            }
        """)
        self.input_field.returnPressed.connect(self._handle_send_click)
        input_layout.addWidget(self.input_field)

        # Send Button
        self.btn_send = QPushButton("Send")
        self.btn_send.setFixedSize(76, 36)
        self.btn_send.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.btn_send.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4f46e5, stop:1 #6366f1);
                color: white;
                border: none;
                border-radius: 18px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4338ca, stop:1 #4f46e5);
            }
            QPushButton:disabled {
                background: #cbd5e1;
                color: #94a3b8;
            }
        """)
        self.btn_send.clicked.connect(self._handle_send_click)
        input_layout.addWidget(self.btn_send)

        main_layout.addWidget(input_container)

    def _create_action_card(self, title: str, subtitle: str, color: str) -> QPushButton:
        """Helper to create translucent modern action card button."""
        btn = QPushButton()
        btn.setFixedHeight(54)
        btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        btn.setStyleSheet(f"""
            QPushButton {{
                background: rgba(255, 255, 255, 0.70);
                border: 1px solid rgba(226, 232, 240, 0.9);
                border-radius: 12px;
                text-align: left;
                padding-left: 14px;
            }}
            QPushButton:hover {{
                background: rgba(255, 255, 255, 0.95);
                border: 1px solid {color};
            }}
        """)
        layout = QVBoxLayout(btn)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        t_lbl.setStyleSheet(f"color: {color}; background: transparent;")

        s_lbl = QLabel(subtitle)
        s_lbl.setFont(QFont("Segoe UI", 8))
        s_lbl.setStyleSheet("color: #64748b; background: transparent;")

        layout.addWidget(t_lbl)
        layout.addWidget(s_lbl)
        return btn

    def _on_quick_action(self, action_key: str):
        if action_key == "ai":
            self.input_field.setFocus()
            self.input_field.setText("What are the key concepts of artificial intelligence?")
        elif action_key == "chrome":
            if self._on_action:
                self._on_action("open_browser", "")
        elif action_key == "vscode":
            if self._on_action:
                self._on_action("open_vscode", "")
        elif action_key == "search":
            current_text = self.input_field.text().strip()
            if not current_text:
                self.input_field.setText("Python viva questions for AI practical")
                self.input_field.setFocus()
            else:
                if self._on_action:
                    self._on_action("search_google", current_text)

    def _handle_send_click(self):
        text = self.input_field.text().strip()
        if not text:
            return
        self.input_field.clear()
        if self._on_send:
            self._on_send(text)

    def _handle_mic_click(self):
        if self._on_mic:
            self._on_mic()

    # ── SLOTS / THREAD-SAFE UI UPDATE METHODS ──────────────────────────────
    def _apply_status(self, state: str, message: str):
        """Update the status badge, avatar state, and greeting description."""
        self.avatar_widget.set_state(state)
        state_styles = {
            "IDLE": ("● IDLE", "background: rgba(241, 245, 249, 0.95); color: #475569; border: 1px solid #cbd5e1;"),
            "LISTENING": ("● LISTENING", "background: rgba(224, 231, 255, 0.95); color: #4338ca; border: 1px solid #a5b4fc;"),
            "THINKING": ("● THINKING", "background: rgba(254, 243, 199, 0.95); color: #b45309; border: 1px solid #fde68a;"),
            "SPEAKING": ("● SPEAKING", "background: rgba(209, 250, 229, 0.95); color: #047857; border: 1px solid #a7f3d0;"),
            "ERROR": ("● ERROR", "background: rgba(254, 226, 226, 0.95); color: #b91c1c; border: 1px solid #fecaca;"),
        }
        text, style = state_styles.get(state, state_styles["IDLE"])
        self.status_badge.setText(text)
        self.status_badge.setStyleSheet(f"{style} border-radius: 12px; padding: 5px 14px;")
        if message:
            self.greeting_desc.setText(message)

    def _add_message_bubble(self, sender: str, text: str, is_user: bool):
        """Add a message bubble to the chat container."""
        bubble = MessageBubble(sender, text, is_user, self.chat_container)
        # Insert before bottom stretch
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        # Auto scroll to bottom
        QTimer.singleShot(50, lambda: self.scroll_area.verticalScrollBar().setValue(
            self.scroll_area.verticalScrollBar().maximum()
        ))

    def _append_activity_log(self, log_line: str):
        """Append an entry with timestamp to the recent activity drawer."""
        timestamp = time.strftime("%H:%M:%S")
        self.activity_log_view.append(f"[{timestamp}] {log_line}")

    def _set_inputs_enabled(self, enabled: bool):
        self.btn_send.setEnabled(enabled)
        self.input_field.setEnabled(enabled)

    def paintEvent(self, event):
        """Paint the mountain landscape background with a soft frosted glass layer."""
        painter = QPainter(self)
        if not self._bg_pixmap.isNull():
            scaled = self._bg_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            # Center crop
            x = (self.width() - scaled.width()) // 2
            y = (self.height() - scaled.height()) // 2
            painter.drawPixmap(x, y, scaled)

        # Semi-translucent frosted glass overlay (ivory/white)
        painter.fillRect(self.rect(), QColor(250, 252, 255, 215))