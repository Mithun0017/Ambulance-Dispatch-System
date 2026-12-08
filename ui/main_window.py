"""
ui/main_window.py
==================
Main application shell.
Houses the sidebar navigation and a QStackedWidget for all panels.
Receives the authenticated user dict from LoginWindow.
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QStackedWidget, QFrame,
    QMessageBox, QScrollArea, QSizePolicy, QStyle
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal

from ui.dashboard           import DashboardPanel
from ui.ambulance_management import AmbulanceManagementPanel
from ui.emergency_panel      import EmergencyPanel
from ui.reports_window       import ReportsWindow
from ui.map_panel            import MapPanel
from ui.styles               import MAIN_STYLE, COLORS


class MainWindow(QMainWindow):
    """
    Main application window.
    Sidebar on the left, content panels on the right.
    Nav buttons switch between panels via QStackedWidget.
    """

    logout_requested = pyqtSignal()

    def __init__(self, user: dict):
        super().__init__()
        self.user = user
        self._notification_count = 0
        self._build_ui()
        self.setStyleSheet(MAIN_STYLE)
        self._navigate(0)   # Start on dashboard

    # ─────────────────────────────────────────────
    # UI BUILD
    # ─────────────────────────────────────────────

    def _build_ui(self):
        self.setWindowTitle("Ambulance Dispatch System")
        self.setMinimumSize(640, 480)
        self.resize(1340, 850)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Sidebar ───────────────────────────────────────────────────────
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        self.sidebar = sidebar
        sidebar.setFixedWidth(248)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Branding
        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(16, 18, 12, 0)
        brand_row.setSpacing(10)
        brand_mark = QLabel("AD")
        brand_mark.setObjectName("brand_mark")
        brand_mark.setAlignment(Qt.AlignCenter)
        brand_mark.setFixedSize(36, 36)
        brand_row.addWidget(brand_mark)
        logo = QLabel("Ambulance Dispatch")
        logo.setObjectName("logo_label")
        self.logo_label = logo
        brand_row.addWidget(logo)
        brand_row.addStretch()
        sidebar_layout.addLayout(brand_row)

        version = QLabel("CONTROL ROOM  ·  v1.0")
        version.setObjectName("version_label")
        self.version_label = version
        sidebar_layout.addWidget(version)

        # Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet(
            f"background: {COLORS['border']}; max-height: 1px; margin: 12px 12px 0;"
        )
        sidebar_layout.addWidget(divider)
        sidebar_layout.addSpacing(10)

        # Nav items: (label, standard Qt icon)
        nav_items = [
            ("Dashboard", QStyle.SP_ComputerIcon),
            ("Ambulances & Drivers", QStyle.SP_DriveHDIcon),
            ("Emergency Panel", QStyle.SP_MessageBoxCritical),
            ("Reports & Analytics", QStyle.SP_FileDialogDetailedView),
            ("Fleet Map", QStyle.SP_DirIcon),
        ]
        self._nav_items = nav_items

        self.nav_buttons = []
        for label, icon in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("nav_btn")
            btn.setIcon(self.style().standardIcon(icon))
            btn.setIconSize(QSize(18, 18))
            btn.setCheckable(False)
            btn.setToolTip(label)
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        # Connect buttons with index
        for i, btn in enumerate(self.nav_buttons):
            btn.clicked.connect(lambda _checked, idx=i: self._navigate(idx))

        self.alerts_btn = QPushButton("Demo Alerts (0)")
        self.alerts_btn.setObjectName("sidebar_action")
        self.alerts_btn.setIcon(self.style().standardIcon(QStyle.SP_MessageBoxInformation))
        self.alerts_btn.setIconSize(QSize(18, 18))
        self.alerts_btn.setToolTip("Demo alerts and recent activity")
        self.alerts_btn.clicked.connect(self._show_notifications)
        sidebar_layout.addWidget(self.alerts_btn)

        sidebar_layout.addStretch()

        # User info at bottom
        sidebar_layout.addSpacing(8)
        user_frame = QFrame()
        user_frame.setObjectName("profile_card")
        self.user_frame = user_frame
        uf_layout = QHBoxLayout(user_frame)
        uf_layout.setContentsMargins(12, 10, 12, 10)
        uf_layout.setSpacing(10)
        username = self.user["username"].title()
        avatar = QLabel(username[:1].upper() or "U")
        avatar.setObjectName("profile_avatar")
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setFixedSize(34, 34)
        uf_layout.addWidget(avatar)
        profile_text = QVBoxLayout()
        profile_text.setSpacing(2)
        uname = QLabel(username)
        uname.setObjectName("profile_name")
        urole = QLabel(self.user.get("role", "").title())
        urole.setObjectName("profile_role")
        profile_text.addWidget(uname)
        profile_text.addWidget(urole)
        uf_layout.addLayout(profile_text, 1)
        sidebar_layout.addWidget(user_frame)

        # Logout button
        logout_btn = QPushButton("Log out")
        self.logout_btn = logout_btn
        logout_btn.setToolTip("Log out")
        logout_btn.setObjectName("logout_btn")
        logout_btn.setIcon(self.style().standardIcon(QStyle.SP_ArrowBack))
        logout_btn.setIconSize(QSize(18, 18))
        logout_btn.setFixedHeight(40)
        logout_btn.clicked.connect(self._confirm_logout)
        sidebar_layout.addWidget(logout_btn)

        root.addWidget(sidebar)

        # ── Content Area ──────────────────────────────────────────────────
        self.stack = QStackedWidget()
        self.stack.setContentsMargins(0, 0, 0, 0)

        # Create all panels
        self.dashboard_panel   = DashboardPanel(self.user)
        self.fleet_panel       = AmbulanceManagementPanel(self.user)
        self.emergency_panel   = EmergencyPanel(self.user)
        self.reports_panel     = ReportsWindow(self.user)
        self.map_panel         = MapPanel()

        self.panels = [
            self.dashboard_panel,
            self.fleet_panel,
            self.emergency_panel,
            self.reports_panel,
            self.map_panel,
        ]
        for panel in self.panels:
            page = QScrollArea()
            page.setWidgetResizable(True)
            page.setFrameShape(QFrame.NoFrame)
            page.setMinimumSize(0, 0)
            page.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            panel.setMinimumWidth(0)
            panel.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            page.setWidget(panel)
            self.stack.addWidget(page)

        root.addWidget(self.stack, 1)

        # ── Status Bar ────────────────────────────────────────────────────
        self.status_bar = self.statusBar()
        self.status_bar.showMessage(
            f"  DEMO ONLY — simulated data and estimates  ·  User: {self.user['username']}  ·  Role: {self.user['role']}"
        )

        # Cross-panel refresh connections
        self.fleet_panel.data_changed.connect(self.dashboard_panel.refresh)
        self.fleet_panel.data_changed.connect(self.map_panel.refresh)
        self.emergency_panel.data_changed.connect(self.dashboard_panel.refresh)
        self.emergency_panel.data_changed.connect(self.reports_panel.refresh_all)
        self.emergency_panel.data_changed.connect(self.map_panel.refresh)
        self.emergency_panel.data_changed.connect(self._refresh_notification_badge)
        self._refresh_notification_badge()

    def resizeEvent(self, event):
        if not hasattr(self, "sidebar"):
            super().resizeEvent(event)
            return
        compact = event.size().width() < 1020
        if compact != getattr(self, "_compact_navigation", None):
            self._compact_navigation = compact
            self.sidebar.setFixedWidth(72 if compact else 248)
            self.logo_label.setVisible(not compact)
            self.version_label.setVisible(not compact)
            self.user_frame.setVisible(not compact)
            self.alerts_btn.setText(
                "" if compact else f"Demo Alerts ({self._notification_count})"
            )
            self.logout_btn.setText("" if compact else "Log out")
            for button, (label, _icon) in zip(self.nav_buttons, self._nav_items):
                button.setText("" if compact else label)
                button.setToolTip(label)
                button.setProperty("compact", "true" if compact else "false")
                button.style().unpolish(button)
                button.style().polish(button)
        super().resizeEvent(event)

    # ─────────────────────────────────────────────
    # NAVIGATION
    # ─────────────────────────────────────────────

    def _navigate(self, index: int):
        self.stack.setCurrentIndex(index)

        # Update active styling on nav buttons
        for i, btn in enumerate(self.nav_buttons):
            btn.setProperty("active", str(i == index).lower())
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        # Refresh panel on navigate
        panel = self.panels[index]
        if hasattr(panel, "refresh"):
            panel.refresh()
        elif hasattr(panel, "refresh_all"):
            panel.refresh_all()

        panel_names = ["Dashboard", "Fleet Management", "Emergency Panel", "Reports", "Fleet Map"]
        self.status_bar.showMessage(
            f"  DEMO ONLY — {panel_names[index]}  ·  User: {self.user['username']}  ·  Role: {self.user['role']}"
        )

    def _refresh_notification_badge(self):
        notifications = self.dashboard_panel.db.get_unread_notifications(self.user.get("id"))
        count = len(notifications)
        self._notification_count = count
        compact = getattr(self, "_compact_navigation", False)
        self.alerts_btn.setText("" if compact else f"Demo Alerts ({count})")
        self.alerts_btn.setToolTip(f"Demo alerts and recent activity ({count} unread)")

    def _show_notifications(self):
        notifications = self.dashboard_panel.db.get_unread_notifications(self.user.get("id"))
        activity = self.dashboard_panel.db.get_recent_activity(10)
        alert_text = "\n\n".join(
            f"{item['title']}\n{item['message']}" for item in notifications
        ) or "No unread in-app alerts."
        activity_text = "\n".join(
            f"{item['timestamp']} · {item['username'] or 'System'} · "
            f"{item['action']}: {item['details'] or ''}"
            for item in activity
        ) or "No recorded activity yet."
        QMessageBox.information(
            self, "Demo Alerts & Recent Activity — no external messages sent",
            f"Alerts:\n{alert_text}\n\nRecent activity:\n{activity_text}",
        )
        for item in notifications:
            self.dashboard_panel.db.mark_notification_read(item["id"], self.user.get("id"))
        self._refresh_notification_badge()

    # ─────────────────────────────────────────────
    # LOGOUT
    # ─────────────────────────────────────────────

    def _confirm_logout(self):
        reply = QMessageBox.question(
            self, "Confirm Logout",
            "Are you sure you want to log out?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            # Stop all timers before closing
            if hasattr(self.dashboard_panel, "refresh_timer"):
                self.dashboard_panel.refresh_timer.stop()
            if hasattr(self.dashboard_panel, "clock_timer"):
                self.dashboard_panel.clock_timer.stop()
            self.map_panel.timer.stop()
            self.logout_requested.emit()
