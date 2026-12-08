"""Shared visual theme for the Ambulance Dispatch System."""

COLORS = {
    "bg_app": "#F5F7FB",
    "bg_panel": "#FFFFFF",
    "bg_card": "#FFFFFF",
    "bg_subtle": "#F8FAFC",
    "bg_muted": "#F1F5F9",
    "accent": "#2563EB",
    "accent_hover": "#1D4ED8",
    "primary_subtle": "#EFF6FF",
    "success": "#16A34A",
    "warning": "#D97706",
    "danger": "#DC2626",
    "info": "#2563EB",
    "severity_critical": "#B91C1C",
    "severity_high": "#C2410C",
    "severity_medium": "#D97706",
    "severity_low": "#2563EB",
    "text_primary": "#172033",
    "text_secondary": "#64748B",
    "text_muted": "#94A3B8",
    "border": "#E2E8F0",
    "border_strong": "#CBD5E1",
    "sidebar": "#FFFFFF",
    "white": "#FFFFFF",
}

SEVERITY_COLORS = {
    "Critical": COLORS["severity_critical"],
    "High": COLORS["severity_high"],
    "Medium": COLORS["severity_medium"],
    "Low": COLORS["severity_low"],
}

STATUS_COLORS = {
    "Available": COLORS["success"],
    "On Duty": COLORS["danger"],
    "Maintenance": COLORS["warning"],
    "Off Duty": COLORS["text_secondary"],
    "Pending": COLORS["warning"],
    "Assigned": COLORS["info"],
    "Completed": COLORS["success"],
    "Cancelled": COLORS["text_secondary"],
}

MAIN_STYLE = f"""
QMainWindow, QWidget {{
    background-color: {COLORS['bg_app']};
    color: {COLORS['text_primary']};
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}}
QLabel {{
    background-color: transparent;
}}
QDialog {{
    background-color: {COLORS['bg_panel']};
    color: {COLORS['text_primary']};
}}
QFrame#sidebar {{
    background-color: {COLORS['sidebar']};
    border: none;
    border-right: 1px solid {COLORS['border']};
}}
QLabel#brand_mark {{
    background-color: {COLORS['accent']};
    color: {COLORS['white']};
    border-radius: 9px;
    font-size: 12px;
    font-weight: 700;
}}
QLabel#logo_label {{
    color: {COLORS['text_primary']};
    font-size: 15px;
    font-weight: 700;
    padding: 0;
}}
QLabel#version_label {{
    color: {COLORS['text_secondary']};
    font-size: 10px;
    padding: 4px 0 0;
}}
QPushButton#nav_btn {{
    background: transparent;
    color: {COLORS['text_secondary']};
    border: 1px solid transparent;
    border-left: 3px solid transparent;
    border-radius: 7px;
    padding: 10px 12px;
    margin: 2px 8px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}}
QPushButton#nav_btn:hover {{
    background: {COLORS['bg_subtle']};
    color: {COLORS['text_primary']};
}}
QPushButton#nav_btn:pressed {{
    background: {COLORS['primary_subtle']};
}}
QPushButton#nav_btn:focus {{
    border: 1px solid {COLORS['accent']};
}}
QPushButton#nav_btn[active="true"] {{
    background: {COLORS['primary_subtle']};
    color: {COLORS['accent']};
    border-left: 3px solid {COLORS['accent']};
    font-weight: 600;
}}
QPushButton#nav_btn[compact="true"] {{
    text-align: center;
    padding-left: 0;
    padding-right: 0;
}}
QPushButton#sidebar_action {{
    background: transparent;
    color: {COLORS['text_secondary']};
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 9px 12px;
    margin: 8px 8px 0;
    text-align: left;
    font-weight: 500;
}}
QPushButton#sidebar_action:hover {{
    background: {COLORS['primary_subtle']};
    color: {COLORS['accent']};
}}
QPushButton#sidebar_action:focus {{
    border: 1px solid {COLORS['accent']};
}}
QFrame#profile_card {{
    background-color: {COLORS['bg_subtle']};
    border: 1px solid {COLORS['border']};
    border-radius: 9px;
    margin: 8px;
}}
QLabel#profile_avatar {{
    background-color: {COLORS['primary_subtle']};
    color: {COLORS['accent']};
    border-radius: 17px;
    font-size: 13px;
    font-weight: 700;
}}
QLabel#profile_name {{
    color: {COLORS['text_primary']};
    font-size: 12px;
    font-weight: 600;
}}
QLabel#profile_role {{
    color: {COLORS['text_secondary']};
    font-size: 11px;
}}
QPushButton#logout_btn {{
    background: transparent;
    color: {COLORS['text_secondary']};
    border: 1px solid {COLORS['border']};
    border-radius: 7px;
    padding: 7px 12px;
    margin: 4px 8px 12px;
    text-align: left;
    font-weight: 500;
}}
QPushButton#logout_btn:hover {{
    background: #FEF2F2;
    color: {COLORS['danger']};
    border-color: #FECACA;
}}
QPushButton#logout_btn:focus {{
    border: 1px solid {COLORS['accent']};
}}
QPushButton {{
    background-color: {COLORS['accent']};
    color: {COLORS['white']};
    border: 1px solid {COLORS['accent']};
    border-radius: 7px;
    padding: 8px 14px;
    min-height: 20px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {COLORS['accent_hover']};
    border-color: {COLORS['accent_hover']};
}}
QPushButton:pressed {{
    background-color: #1E40AF;
}}
QPushButton:focus {{
    border: 2px solid #93C5FD;
}}
QPushButton:disabled {{
    background-color: {COLORS['bg_muted']};
    color: {COLORS['text_muted']};
    border-color: {COLORS['bg_muted']};
}}
QPushButton#btn_success {{
    background-color: {COLORS['success']};
    border-color: {COLORS['success']};
}}
QPushButton#btn_success:hover {{ background-color: #15803D; }}
QPushButton#btn_warning {{
    background-color: {COLORS['warning']};
    border-color: {COLORS['warning']};
}}
QPushButton#btn_warning:hover {{ background-color: #B45309; }}
QPushButton#btn_danger {{
    background-color: {COLORS['danger']};
    border-color: {COLORS['danger']};
}}
QPushButton#btn_danger:hover {{ background-color: #B91C1C; }}
QPushButton#btn_info {{
    background-color: {COLORS['info']};
    border-color: {COLORS['info']};
}}
QPushButton#btn_info:hover {{ background-color: {COLORS['accent_hover']}; }}
QPushButton#btn_secondary {{
    background-color: {COLORS['bg_panel']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border_strong']};
}}
QPushButton#btn_secondary:hover {{
    background-color: {COLORS['bg_subtle']};
    border-color: {COLORS['accent']};
    color: {COLORS['accent']};
}}
QFrame#stat_card, QFrame#surface_card {{
    background-color: {COLORS['bg_card']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
}}
QLabel#card_value {{
    color: {COLORS['accent']};
    font-size: 26px;
    font-weight: 700;
}}
QLabel#card_title {{
    color: {COLORS['text_secondary']};
    font-size: 12px;
    font-weight: 500;
}}
QTableWidget {{
    background-color: {COLORS['bg_panel']};
    alternate-background-color: {COLORS['bg_subtle']};
    color: {COLORS['text_primary']};
    gridline-color: {COLORS['border']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    selection-background-color: {COLORS['primary_subtle']};
    selection-color: {COLORS['text_primary']};
}}
QTableWidget::item {{ padding: 7px 8px; }}
QTableWidget::item:hover {{ background-color: {COLORS['bg_subtle']}; }}
QHeaderView::section {{
    background-color: {COLORS['bg_subtle']};
    color: {COLORS['text_secondary']};
    padding: 9px 8px;
    border: none;
    border-bottom: 1px solid {COLORS['border']};
    font-weight: 600;
    font-size: 12px;
}}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit {{
    background-color: {COLORS['bg_panel']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border_strong']};
    border-radius: 7px;
    padding: 8px 10px;
    selection-background-color: {COLORS['primary_subtle']};
    min-height: 20px;
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
    border: 1px solid {COLORS['accent']};
}}
QComboBox::drop-down {{ border: none; padding-right: 8px; }}
QComboBox QAbstractItemView {{
    background-color: {COLORS['bg_panel']};
    color: {COLORS['text_primary']};
    selection-background-color: {COLORS['primary_subtle']};
}}
QLabel#page_title {{
    color: {COLORS['text_primary']};
    font-size: 23px;
    font-weight: 700;
    padding: 0 0 2px;
}}
QLabel#page_subtitle {{
    color: {COLORS['text_secondary']};
    font-size: 13px;
    padding-bottom: 5px;
}}
QLabel#section_label {{
    color: {COLORS['text_secondary']};
    font-size: 12px;
    font-weight: 700;
    padding: 12px 0 4px;
}}
QScrollBar:vertical, QScrollBar:horizontal {{
    background: transparent;
    border: none;
    margin: 0;
}}
QScrollBar:vertical {{ width: 10px; }}
QScrollBar:horizontal {{ height: 10px; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background: {COLORS['border_strong']};
    border-radius: 5px;
    min-height: 28px;
    min-width: 28px;
}}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QGroupBox {{
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 9px;
    margin-top: 14px;
    padding: 12px 10px 8px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 8px;
    color: {COLORS['accent']};
}}
QStatusBar {{
    background-color: {COLORS['bg_panel']};
    color: {COLORS['text_secondary']};
    font-size: 11px;
    border-top: 1px solid {COLORS['border']};
}}
QToolTip {{
    background-color: {COLORS['text_primary']};
    color: {COLORS['white']};
    border: 1px solid {COLORS['text_primary']};
    padding: 5px 8px;
}}
QTabWidget::pane {{
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    background: {COLORS['bg_panel']};
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {COLORS['text_secondary']};
    padding: 10px 15px;
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:selected {{
    color: {COLORS['accent']};
    border-bottom: 2px solid {COLORS['accent']};
    font-weight: 600;
}}
QLabel#badge_critical {{ color: {COLORS['severity_critical']}; font-weight: 700; }}
QLabel#badge_high {{ color: {COLORS['severity_high']}; font-weight: 700; }}
QLabel#badge_medium {{ color: {COLORS['severity_medium']}; font-weight: 700; }}
QLabel#badge_low {{ color: {COLORS['severity_low']}; font-weight: 700; }}
"""

LOGIN_STYLE = f"""
QWidget {{
    background-color: {COLORS['bg_app']};
    color: {COLORS['text_primary']};
    font-family: 'Segoe UI', Arial, sans-serif;
}}
QLabel {{ background-color: transparent; }}
QFrame#login_card {{
    background-color: {COLORS['bg_panel']};
    border-radius: 16px;
    border: 1px solid {COLORS['border']};
}}
QLabel#login_mark {{
    background-color: {COLORS['accent']};
    color: {COLORS['white']};
    border-radius: 12px;
    font-size: 16px;
    font-weight: 700;
}}
QLineEdit {{
    background-color: {COLORS['bg_subtle']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 14px;
}}
QLineEdit:focus {{ border: 1px solid {COLORS['accent']}; }}
QPushButton#login_btn {{
    background-color: {COLORS['accent']};
    color: {COLORS['white']};
    border: none;
    border-radius: 8px;
    padding: 11px 14px;
    font-size: 14px;
    font-weight: 700;
}}
QPushButton#login_btn:hover {{ background-color: {COLORS['accent_hover']}; }}
QPushButton#close_btn {{
    background: transparent;
    color: {COLORS['text_secondary']};
    border: none;
    font-size: 21px;
    padding: 0;
}}
QPushButton#close_btn:hover {{
    background: {COLORS['bg_muted']};
    color: {COLORS['danger']};
}}
QLabel#login_title {{ color: {COLORS['text_primary']}; font-size: 26px; font-weight: 700; }}
QLabel#login_subtitle {{ color: {COLORS['text_secondary']}; font-size: 12px; }}
QLabel#error_label {{ color: {COLORS['danger']}; font-size: 12px; }}
"""
