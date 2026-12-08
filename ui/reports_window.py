"""
ui/reports_window.py
=====================
Reports and Analytics panel.
Embeds Matplotlib charts inside PyQt5 using FigureCanvasQTAgg.
"""

import csv
import sqlite3
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTabWidget, QFrame, QSizePolicy,
    QGridLayout, QFileDialog, QMessageBox
)
from PyQt5.QtGui import QFont

import matplotlib
matplotlib.use("Agg")   # non-interactive backend; Qt canvas does the display
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from services.analytics_service import AnalyticsService
from services.operations_service import OperationsService
from services.permissions import can_manage_fleet
from ui.styles import COLORS, SEVERITY_COLORS


# ── Shared light chart theme ──────────────────────────────────────────────────
CHART_BG   = COLORS["bg_panel"]
CHART_TEXT = COLORS["text_primary"]
CHART_GRID = COLORS["border"]
ACCENT_COLOR = COLORS["accent"]

plt.rcParams.update({
    "figure.facecolor": CHART_BG,
    "axes.facecolor":   CHART_BG,
    "axes.edgecolor":   CHART_GRID,
    "axes.labelcolor":  CHART_TEXT,
    "xtick.color":      CHART_TEXT,
    "ytick.color":      CHART_TEXT,
    "text.color":       CHART_TEXT,
    "grid.color":       CHART_GRID,
    "legend.facecolor": COLORS["bg_panel"],
    "legend.edgecolor": CHART_GRID,
})


class ReportsWindow(QWidget):
    """
    Reports & Analytics panel with four embedded chart tabs:
      1. Emergency Overview      — Severity distribution pie chart
      2. Monthly Trend           — Line chart over time
      3. Ambulance Utilization   — Horizontal bar chart
      4. Response Time Analysis  — Bar chart by severity
    Plus a KPI summary strip at the top.
    """

    def __init__(self, user: dict, parent=None):
        super().__init__(parent)
        self.user      = user
        self.analytics = AnalyticsService()
        self.operations = OperationsService(self.user, self.analytics.db)
        self._build_ui()
        self.refresh_all()

    # ─────────────────────────────────────────────
    # UI BUILD
    # ─────────────────────────────────────────────

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(10)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("Reports & Analytics")
        title.setObjectName("page_title")
        sub   = QLabel("Data-driven insights into emergency response performance")
        sub.setObjectName("page_subtitle")
        v = QVBoxLayout()
        v.addWidget(title); v.addWidget(sub)
        hdr.addLayout(v)
        hdr.addStretch()
        btn_refresh = QPushButton("↻  Refresh Data")
        btn_refresh.setObjectName("btn_secondary")
        btn_refresh.clicked.connect(self.refresh_all)
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(btn_refresh)
        btn_export = QPushButton("Export CSV")
        btn_export.setObjectName("btn_info")
        btn_export.clicked.connect(self._export_csv)
        actions.addWidget(btn_export)
        if can_manage_fleet(self.user):
            btn_backup = QPushButton("Backup / Restore")
            btn_backup.setObjectName("btn_secondary")
            btn_backup.clicked.connect(self._backup_or_restore)
            actions.addWidget(btn_backup)
        layout.addLayout(hdr)
        layout.addLayout(actions)

        # KPI Strip
        self.kpi_strip = self._build_kpi_strip()
        layout.addWidget(self.kpi_strip)

        # Chart tabs
        self.tabs = QTabWidget()
        self.tabs.addTab(self._make_chart_tab("severity"),    "Severity")
        self.tabs.addTab(self._make_chart_tab("trend"),       "Monthly Trend")
        self.tabs.addTab(self._make_chart_tab("utilization"), "Utilization")
        self.tabs.addTab(self._make_chart_tab("response"),    "Response Times")
        layout.addWidget(self.tabs)

    def _build_kpi_strip(self) -> QFrame:
        frame = QFrame()
        frame.setStyleSheet("background: transparent;")
        row = QGridLayout(frame)
        row.setHorizontalSpacing(12)
        row.setVerticalSpacing(12)
        row.setContentsMargins(0, 0, 0, 0)

        self.kpi_labels = {}
        self.kpi_cards = []
        kpis = [
            ("total_emergencies",   "Total Emergencies"),
            ("active_emergencies",  "Active Now"),
            ("avg_response_time",   "Avg Response (min)"),
            ("available_ambulances","Available Units"),
        ]
        for key, label in kpis:
            card = self._kpi_card(label, "—")
            self.kpi_cards.append(card)
            self.kpi_labels[key] = card.findChild(QLabel, "kv")
        self.kpi_grid = row
        self._kpi_columns = None
        self._layout_kpis()
        return frame

    def _layout_kpis(self):
        columns = 4 if self.width() >= 1040 else 2 if self.width() >= 620 else 1
        if columns == self._kpi_columns:
            return
        self._kpi_columns = columns
        while self.kpi_grid.count():
            self.kpi_grid.takeAt(0)
        for index, card in enumerate(self.kpi_cards):
            self.kpi_grid.addWidget(card, index // columns, index % columns)

    def resizeEvent(self, event):
        self._layout_kpis()
        super().resizeEvent(event)

    def _kpi_card(self, title: str, value: str) -> QFrame:
        card = QFrame()
        card.setObjectName("surface_card")
        card.setMinimumHeight(84)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        vb = QVBoxLayout(card)
        vb.setContentsMargins(14, 10, 14, 10)

        title_lbl = QLabel(title)
        title_lbl.setObjectName("card_title")
        title_lbl.setWordWrap(True)

        val_lbl = QLabel(value)
        val_lbl.setObjectName("kv")
        val_lbl.setStyleSheet(f"color: {COLORS['accent']}; font-size: 25px; font-weight: bold;")
        val_lbl.setFont(QFont("Segoe UI", 22, QFont.Bold))

        vb.addWidget(title_lbl)
        vb.addWidget(val_lbl)
        return card

    def _make_chart_tab(self, chart_type: str) -> QWidget:
        """Create a tab widget containing a Matplotlib canvas."""
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setContentsMargins(0, 8, 0, 0)

        fig = Figure(figsize=(10, 5), tight_layout=True)
        canvas = FigureCanvas(fig)
        canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(canvas)

        # Store references for refresh
        setattr(self, f"_fig_{chart_type}", fig)
        setattr(self, f"_canvas_{chart_type}", canvas)
        return w

    # ─────────────────────────────────────────────
    # REFRESH
    # ─────────────────────────────────────────────

    def refresh_all(self):
        self._update_kpis()
        self._draw_severity_chart()
        self._draw_trend_chart()
        self._draw_utilization_chart()
        self._draw_response_chart()

    def _update_kpis(self):
        stats = self.analytics.get_kpi_summary()
        mapping = {
            "total_emergencies":   str(stats.get("total_emergencies", 0)),
            "active_emergencies":  str(stats.get("active_emergencies", 0)),
            "avg_response_time":   f"{stats.get('avg_response_time', 0):.1f}",
            "available_ambulances": str(stats.get("available_ambulances", 0)),
        }
        for key, value in mapping.items():
            lbl = self.kpi_labels.get(key)
            if lbl:
                lbl.setText(value)

    @staticmethod
    def _safe_csv_value(value):
        text = str(value)
        if text.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + text
        return text

    def _aggregate_report_rows(self):
        stats = self.analytics.get_kpi_summary()
        rows = [
            ("Summary", "Total emergencies", stats["total_emergencies"]),
            ("Summary", "Active emergencies", stats["active_emergencies"]),
            ("Summary", "Average response time (minutes)", stats["avg_response_time"]),
            ("Summary", "Available ambulances", stats["available_ambulances"]),
        ]
        rows.extend(
            ("Severity distribution", severity, count)
            for severity, count in self.analytics.db.get_severity_distribution().items()
        )
        vehicles, dispatch_counts = self.analytics.ambulance_utilization_chart_data()
        rows.extend(
            ("Ambulance dispatch count", vehicle, count)
            for vehicle, count in zip(vehicles, dispatch_counts)
        )
        response_labels, response_values = self.analytics.response_time_by_severity_chart_data()
        rows.extend(
            ("Average response time by severity (minutes)", severity, value)
            for severity, value in zip(response_labels, response_values)
        )
        months, counts = self.analytics.monthly_trend_chart_data()
        rows.extend(("Monthly emergency count", month, count) for month, count in zip(months, counts))
        return rows

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export aggregate report", "ambulance_report.csv", "CSV files (*.csv)"
        )
        if not path:
            return

        try:
            rows = self._aggregate_report_rows()
            with open(path, "w", newline="", encoding="utf-8-sig") as output:
                writer = csv.writer(output)
                writer.writerow(["Report", "Metric", "Value"])
                writer.writerows(
                    [self._safe_csv_value(value) for value in row] for row in rows
                )
        except (OSError, sqlite3.Error) as exc:
            QMessageBox.critical(self, "Export failed", f"Could not create the CSV report:\n{exc}")
            return
        QMessageBox.information(
            self, "Export complete", "Aggregate report exported. Patient names and phone numbers are excluded."
        )

    def _backup_or_restore(self):
        if not can_manage_fleet(self.user):
            QMessageBox.warning(self, "Permission denied", "Only an administrator can manage database backups.")
            return
        choice = QMessageBox.question(
            self, "Database backup or restore",
            "Choose Yes to create a backup, or No to restore a backup.\n"
            "Before restoring, the current database will be copied beside it.",
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if choice == QMessageBox.Cancel:
            return
        if choice == QMessageBox.Yes:
            path, _ = QFileDialog.getSaveFileName(
                self, "Save database backup", "dispatch-backup.db", "SQLite database (*.db)"
            )
            operation = self.operations.backup_database
            success_message = "Database backup created."
        else:
            path, _ = QFileDialog.getOpenFileName(
                self, "Select database backup", "", "SQLite database (*.db)"
            )
            operation = self.operations.restore_database
            success_message = "Database restored. Refresh the application panels to reload data."
        if not path:
            return
        try:
            if choice == QMessageBox.No:
                current = self.analytics.db.db_path
                rollback_path = current + ".before-restore-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".db"
                self.operations.backup_database(rollback_path)
            operation(path)
        except (OSError, ValueError, sqlite3.Error) as exc:
            QMessageBox.critical(self, "Database operation failed", str(exc))
            return
        QMessageBox.information(self, "Database operation complete", success_message)

    # ─────────────────────────────────────────────
    # CHART RENDERERS
    # ─────────────────────────────────────────────

    def _draw_severity_chart(self):
        fig: Figure = self._fig_severity
        fig.clear()

        labels, counts, _ = self.analytics.severity_distribution_chart_data()
        if not counts or sum(counts) == 0:
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, "No data available", ha="center", va="center",
                    fontsize=14, color=CHART_TEXT)
            self._canvas_severity.draw()
            return
        colors = [
            SEVERITY_COLORS.get(label, COLORS["text_secondary"])
            for label in labels
        ]

        ax1 = fig.add_subplot(121)   # Pie chart
        ax2 = fig.add_subplot(122)   # Bar chart

        # Pie
        wedges, texts, auto_texts = ax1.pie(
            counts, labels=labels, colors=colors,
            autopct="%1.1f%%", startangle=90,
            wedgeprops={"edgecolor": CHART_BG, "linewidth": 2},
            textprops={"color": CHART_TEXT},
        )
        for at in auto_texts:
            at.set_fontsize(9)
        ax1.set_title("Severity Distribution", color=CHART_TEXT, fontsize=13, pad=15)

        # Bar
        bars = ax2.bar(labels, counts, color=colors, edgecolor=CHART_BG, linewidth=1.5)
        ax2.set_title("Emergency Count by Severity", color=CHART_TEXT, fontsize=13)
        ax2.set_ylabel("Count", color=CHART_TEXT)
        ax2.grid(axis="y", alpha=0.3)
        for bar, count in zip(bars, counts):
            ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
                     str(count), ha="center", va="bottom", color=CHART_TEXT, fontsize=11)

        self._canvas_severity.draw()

    def _draw_trend_chart(self):
        fig: Figure = self._fig_trend
        fig.clear()
        ax = fig.add_subplot(111)

        months, counts = self.analytics.monthly_trend_chart_data()
        if not months:
            ax.text(0.5, 0.5, "No trend data available", ha="center", va="center",
                    fontsize=14, color=CHART_TEXT)
            self._canvas_trend.draw()
            return

        ax.plot(months, counts, color=ACCENT_COLOR, linewidth=2.5, marker="o",
                markersize=7, markerfacecolor=CHART_TEXT)
        ax.fill_between(months, counts, alpha=0.15, color=ACCENT_COLOR)
        ax.set_title("Monthly Emergency Trend", color=CHART_TEXT, fontsize=14)
        ax.set_xlabel("Month", color=CHART_TEXT)
        ax.set_ylabel("Emergencies", color=CHART_TEXT)
        ax.grid(True, alpha=0.3)
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha="right")

        for x, y in zip(months, counts):
            ax.annotate(str(y), (x, y), textcoords="offset points",
                        xytext=(0, 8), ha="center", color=CHART_TEXT, fontsize=9)

        self._canvas_trend.draw()

    def _draw_utilization_chart(self):
        fig: Figure = self._fig_utilization
        fig.clear()
        ax = fig.add_subplot(111)

        vehicles, counts = self.analytics.ambulance_utilization_chart_data()
        if not vehicles:
            ax.text(0.5, 0.5, "No utilization data", ha="center", va="center",
                    fontsize=14, color=CHART_TEXT)
            self._canvas_utilization.draw()
            return

        bars = ax.barh(vehicles, counts, color=COLORS["accent"], edgecolor=CHART_BG, height=0.6)
        ax.set_title("Ambulance Utilization (Dispatch Count)", color=CHART_TEXT, fontsize=14)
        ax.set_xlabel("Total Dispatches", color=CHART_TEXT)
        ax.grid(axis="x", alpha=0.3)
        for bar, count in zip(bars, counts):
            ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height() / 2,
                    str(count), va="center", color=CHART_TEXT, fontsize=10)

        self._canvas_utilization.draw()

    def _draw_response_chart(self):
        fig: Figure = self._fig_response
        fig.clear()
        ax = fig.add_subplot(111)

        labels, values = self.analytics.response_time_by_severity_chart_data()
        if not labels:
            ax.text(0.5, 0.5, "No response time data", ha="center", va="center",
                    fontsize=14, color=CHART_TEXT)
            self._canvas_response.draw()
            return

        colors = [
            SEVERITY_COLORS.get(label, COLORS["text_secondary"])
            for label in labels
        ]
        bars = ax.bar(labels, values, color=colors, edgecolor=CHART_BG, linewidth=1.5, width=0.5)
        ax.set_title("Average Response Time by Severity (minutes)", color=CHART_TEXT, fontsize=14)
        ax.set_ylabel("Avg Response Time (min)", color=CHART_TEXT)
        ax.grid(axis="y", alpha=0.3)

        # Threshold line at 10 min
        ax.axhline(10, color=COLORS["warning"], linestyle="--", linewidth=1.2, alpha=0.7)
        ax.text(len(labels) - 0.5, 10.3, "10 min target", color=COLORS["warning"], fontsize=9)

        for bar, val in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                    f"{val:.1f}", ha="center", va="bottom", color=CHART_TEXT, fontsize=11)

        self._canvas_response.draw()
