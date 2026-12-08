"""
ui/login_window.py
==================
Demo login window with role-aware authentication.
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

from database.db_manager import DatabaseManager
from ui.styles import LOGIN_STYLE


class LoginWindow(QWidget):
    """
    Login screen.
    Emits `login_successful(user_dict)` on valid credentials.
    """

    login_successful = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.db = DatabaseManager()
        self._build_ui()
        self.setStyleSheet(LOGIN_STYLE)

    def _build_ui(self):
        self.setWindowTitle("Ambulance Dispatch System — Login")
        self.setMinimumSize(360, 500)
        self.resize(480, 560)
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setObjectName("login_card")
        card.setMinimumWidth(320)
        card.setMaximumWidth(440)
        card.setMinimumHeight(460)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 20, 32, 28)
        card_layout.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.addStretch()
        close_btn = QPushButton("×")
        close_btn.setObjectName("close_btn")
        close_btn.setFixedSize(32, 32)
        close_btn.setToolTip("Close")
        close_btn.clicked.connect(self.close)
        top_row.addWidget(close_btn)
        card_layout.addLayout(top_row)

        icon_lbl = QLabel("AD")
        icon_lbl.setObjectName("login_mark")
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setFixedSize(64, 64)
        card_layout.addWidget(icon_lbl)

        title = QLabel("Dispatch System")
        title.setObjectName("login_title")
        title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)

        subtitle = QLabel("Portfolio simulation — not for live emergency dispatch")
        subtitle.setObjectName("login_subtitle")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        card_layout.addWidget(subtitle)

        card_layout.addSpacing(12)

        user_label = QLabel("Username")
        user_label.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(user_label)
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Enter username")
        self.username_input.setMinimumHeight(42)
        card_layout.addWidget(self.username_input)

        card_layout.addSpacing(4)
        pass_label = QLabel("Password")
        pass_label.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(pass_label)
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Enter password")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setMinimumHeight(42)
        self.password_input.returnPressed.connect(self._attempt_login)
        card_layout.addWidget(self.password_input)

        self.error_label = QLabel("")
        self.error_label.setObjectName("error_label")
        self.error_label.setAlignment(Qt.AlignCenter)
        self.error_label.setWordWrap(True)
        self.error_label.setMinimumHeight(20)
        card_layout.addWidget(self.error_label)

        card_layout.addSpacing(5)
        self.login_btn = QPushButton("Sign In")
        self.login_btn.setObjectName("login_btn")
        self.login_btn.setMinimumHeight(44)
        self.login_btn.clicked.connect(self._attempt_login)
        card_layout.addWidget(self.login_btn)

        card_layout.addSpacing(5)
        hint = QLabel("Demo: admin / admin123  ·  dispatcher / dispatch123")
        hint.setObjectName("login_subtitle")
        hint.setAlignment(Qt.AlignCenter)
        hint.setWordWrap(True)
        card_layout.addWidget(hint)

        outer.addWidget(card)

    def _attempt_login(self):
        """Validate credentials and emit signal on success."""
        username = self.username_input.text().strip()
        password = self.password_input.text()

        if not username or not password:
            self.error_label.setText("Please enter both username and password.")
            return

        user = self.db.authenticate_user(username, password)
        if user:
            self.error_label.setText("")
            self.login_successful.emit(user)
        else:
            self.error_label.setText("Invalid username or password.")
            self.password_input.clear()
            self.password_input.setFocus()

    # ── Draggable frameless window ────────────────────────────────────────
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and hasattr(self, "_drag_pos"):
            self.move(event.globalPos() - self._drag_pos)
