"""Interactive OpenStreetMap view for the simulated fleet and active incidents."""

import asyncio
import math

from PyQt5.QtCore import QEvent, QRect, Qt, QThread, QTimer, QUrl, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QMouseEvent, QPainter, QPen, QPixmap
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt5.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from database.db_manager import DatabaseManager
from models.ambulance import Ambulance
from models.emergency import Emergency
from ui.styles import COLORS

TILE_SIZE = 256
MIN_ZOOM = 3
MAX_ZOOM = 19
MAX_LATITUDE = 85.05112878
DEFAULT_CENTER = (31.5204, 74.3587)


class _LocationModuleLoader(QThread):
    modules_ready = pyqtSignal(object, object)
    load_error = pyqtSignal(str)

    def run(self):
        try:
            from winsdk.windows.devices.geolocation import (
                GeolocationAccessStatus,
                Geolocator,
            )
        except ImportError:
            self.load_error.emit(
                "Device location support is unavailable. Install the Windows location dependency."
            )
            return

        self.modules_ready.emit(Geolocator, GeolocationAccessStatus)


class MapCanvas(QWidget):
    """Tile-backed map canvas with draggable panning and fleet markers."""

    tile_status_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 240)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        self.ambulances = []
        self.emergencies = []
        self.center = DEFAULT_CENTER
        self.zoom = 14
        self.device_location = None
        self.device_accuracy = 0.0
        self._tiles = {}
        self._pending_tiles = set()
        self._queued_tiles = []
        self._failed_tiles = set()
        self._network = QNetworkAccessManager(self)
        self._drag_position = None

    @staticmethod
    def project(latitude, longitude, zoom):
        latitude = max(-MAX_LATITUDE, min(MAX_LATITUDE, latitude))
        world_size = TILE_SIZE * (2 ** zoom)
        x = (longitude + 180.0) / 360.0 * world_size
        sin_latitude = math.sin(math.radians(latitude))
        y = (
            0.5
            - math.log((1 + sin_latitude) / (1 - sin_latitude)) / (4 * math.pi)
        ) * world_size
        return x, y

    @staticmethod
    def unproject(x, y, zoom):
        world_size = TILE_SIZE * (2 ** zoom)
        longitude = x / world_size * 360.0 - 180.0
        latitude = math.degrees(
            math.atan(math.sinh(math.pi * (1 - 2 * y / world_size)))
        )
        return max(-MAX_LATITUDE, min(MAX_LATITUDE, latitude)), longitude

    def set_map_data(self, ambulances, emergencies):
        self.ambulances = ambulances
        self.emergencies = emergencies
        self.update()

    def fit_fleet(self):
        coordinates = [
            (float(row["latitude"]), float(row["longitude"]))
            for row in self.ambulances + self.emergencies
        ]
        if not coordinates:
            self.center = DEFAULT_CENTER
            self.zoom = 12
            self.update()
            return

        latitude = sum(point[0] for point in coordinates) / len(coordinates)
        longitude = sum(point[1] for point in coordinates) / len(coordinates)
        self.center = (latitude, longitude)
        available_width = max(self.width() - 96, TILE_SIZE)
        available_height = max(self.height() - 96, TILE_SIZE)

        for zoom in range(MAX_ZOOM, MIN_ZOOM - 1, -1):
            projected = [self.project(lat, lon, zoom) for lat, lon in coordinates]
            width = max(point[0] for point in projected) - min(point[0] for point in projected)
            height = max(point[1] for point in projected) - min(point[1] for point in projected)
            if width <= available_width and height <= available_height:
                self.zoom = zoom
                break
        else:
            self.zoom = MIN_ZOOM
        self.update()

    def center_on(self, latitude, longitude):
        self.center = (latitude, longitude)
        self.update()

    def set_device_location(self, latitude, longitude, accuracy):
        self.device_location = (latitude, longitude)
        self.device_accuracy = accuracy
        self.center_on(latitude, longitude)

    def retry_tiles(self):
        self._failed_tiles.clear()
        self.update()

    def zoom_by(self, amount):
        self.zoom = max(MIN_ZOOM, min(MAX_ZOOM, self.zoom + amount))
        self.update()

    def _tile_url(self, zoom, x, y):
        tile_count = 2 ** zoom
        return QUrl(f"https://tile.openstreetmap.org/{zoom}/{x % tile_count}/{y}.png")

    def _request_tile(self, zoom, x, y):
        tile_count = 2 ** zoom
        if y < 0 or y >= tile_count:
            return
        key = (zoom, x % tile_count, y)
        if (
            key in self._tiles
            or key in self._pending_tiles
            or key in self._queued_tiles
            or key in self._failed_tiles
        ):
            return
        self._queued_tiles.append(key)
        self._start_queued_tiles()

    def _start_queued_tiles(self):
        while self._queued_tiles and len(self._pending_tiles) < 2:
            key = self._queued_tiles.pop(0)
            if key in self._tiles or key in self._failed_tiles:
                continue
            self._pending_tiles.add(key)
            self._download_tile(key)

    def _download_tile(self, key):
        request = QNetworkRequest(self._tile_url(*key))
        request.setRawHeader(
            b"User-Agent",
            b"AmbulanceDispatchDemo/1.0 (desktop application; OpenStreetMap)",
        )
        request.setAttribute(QNetworkRequest.FollowRedirectsAttribute, True)
        request.setTransferTimeout(15_000)
        reply = self._network.get(request)
        reply.finished.connect(lambda tile_key=key, tile_reply=reply: self._finish_tile(tile_key, tile_reply))

    def _finish_tile(self, key, reply):
        self._pending_tiles.discard(key)
        image = QPixmap()
        if reply.error() == reply.NoError and image.loadFromData(reply.readAll()):
            self._tiles[key] = image
            if len(self._tiles) > 160:
                self._tiles.pop(next(iter(self._tiles)))
        else:
            self._failed_tiles.add(key)
        reply.deleteLater()
        self._start_queued_tiles()
        self.tile_status_changed.emit(self._tile_status())
        self.update()

    def _tile_status(self):
        if self._pending_tiles or self._queued_tiles:
            return "Loading map tiles…"
        if self._failed_tiles and not self._tiles:
            return "Map tiles unavailable — check your connection and retry."
        if self._failed_tiles:
            return "Some map tiles could not be loaded."
        return "OpenStreetMap"

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#e8eef2"))

        center_x, center_y = self.project(*self.center, self.zoom)
        left = center_x - self.width() / 2
        top = center_y - self.height() / 2
        first_x = math.floor(left / TILE_SIZE)
        last_x = math.floor((left + self.width()) / TILE_SIZE)
        first_y = math.floor(top / TILE_SIZE)
        last_y = math.floor((top + self.height()) / TILE_SIZE)

        for tile_y in range(first_y, last_y + 1):
            for tile_x in range(first_x, last_x + 1):
                key = (self.zoom, tile_x % (2 ** self.zoom), tile_y)
                target = (
                    int(tile_x * TILE_SIZE - left),
                    int(tile_y * TILE_SIZE - top),
                    TILE_SIZE,
                    TILE_SIZE,
                )
                tile = self._tiles.get(key)
                if tile:
                    painter.drawPixmap(*target, tile)
                else:
                    painter.fillRect(*target, QColor("#eef2f5"))
                    painter.setPen(QPen(QColor("#e1e7ec"), 1))
                    painter.drawRect(*target)
                    self._request_tile(*key)

        self._draw_markers(painter, left, top)
        self._draw_tile_status(painter)

    def _draw_markers(self, painter, left, top):
        label_rects = []
        marker_coordinates = [
            (row["latitude"], row["longitude"])
            for row in self.ambulances + self.emergencies
        ]
        marker_positions = [
            self._screen_position(latitude, longitude, left, top)
            for latitude, longitude in marker_coordinates
        ]
        for ambulance in self.ambulances:
            color = Ambulance.STATUS_COLORS.get(ambulance["status"], "#64748b")
            self._draw_marker(
                painter, ambulance["latitude"], ambulance["longitude"],
                left, top, color, ambulance["vehicle_number"], "A",
                label_rects, marker_positions,
            )

        for row in self.emergencies:
            emergency = Emergency.from_dict(row)
            self._draw_marker(
                painter, emergency.latitude, emergency.longitude,
                left, top, emergency.severity_color, f"#{emergency.id}", "!",
                label_rects, marker_positions,
            )

        if self.device_location:
            latitude, longitude = self.device_location
            x, y = self._screen_position(latitude, longitude, left, top)
            meters_per_pixel = (
                156543.03392
                * math.cos(math.radians(latitude))
                / (2 ** self.zoom)
            )
            accuracy_radius = max(10, min(80, int(self.device_accuracy / meters_per_pixel)))
            painter.setPen(QPen(QColor("#ffffff"), 3))
            painter.setBrush(QColor(53, 104, 168, 60))
            painter.drawEllipse(
                x - accuracy_radius, y - accuracy_radius,
                accuracy_radius * 2, accuracy_radius * 2,
            )
            painter.setBrush(QColor("#3568a8"))
            painter.drawEllipse(x - 7, y - 7, 14, 14)

    def _draw_marker(
        self, painter, latitude, longitude, left, top, color, label, glyph,
        label_rects, marker_positions,
    ):
        x, y = self._screen_position(latitude, longitude, left, top)
        if x < -100 or y < -100 or x > self.width() + 100 or y > self.height() + 100:
            return
        painter.setPen(QPen(QColor("#ffffff"), 2))
        painter.setBrush(QColor(color))
        painter.drawEllipse(x - 10, y - 10, 20, 20)
        painter.setPen(QColor("#ffffff"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.drawText(QRect(x - 7, y - 8, 14, 16), Qt.AlignCenter, glyph)

        metrics = painter.fontMetrics()
        label_width = metrics.horizontalAdvance(label) + 14
        label_height = 23
        candidates = [
            QRect(x + 13, y - 12, label_width, label_height),
            QRect(x - label_width - 13, y - 12, label_width, label_height),
            QRect(x - label_width // 2, y - label_height - 13, label_width, label_height),
            QRect(x - label_width // 2, y + 13, label_width, label_height),
        ]
        label_rect = next(
            (
                rect for rect in candidates
                if self.rect().contains(rect)
                and all(not rect.intersects(placed) for placed in label_rects)
                and all(
                    not rect.intersects(QRect(marker_x - 11, marker_y - 11, 22, 22))
                    for marker_x, marker_y in marker_positions
                )
            ),
            None,
        )
        if label_rect is None:
            return
        label_rects.append(label_rect)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#ffffff"))
        painter.drawRoundedRect(label_rect, 6, 6)
        painter.setPen(QColor(COLORS["text_primary"]))
        painter.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        painter.drawText(
            label_rect.adjusted(7, 1, -7, -1),
            Qt.AlignLeft | Qt.AlignVCenter,
            label,
        )

    def _screen_position(self, latitude, longitude, left, top):
        x, y = self.project(float(latitude), float(longitude), self.zoom)
        return int(x - left), int(y - top)

    def _draw_tile_status(self, painter):
        status = self._tile_status()
        if status != "OpenStreetMap":
            painter.setFont(QFont("Segoe UI", 9))
            painter.setPen(QColor("#17263c"))
            if self._failed_tiles and not self._tiles:
                message_rect = self.rect().adjusted(24, self.height() // 2 - 36, -24, -(self.height() // 2 - 36))
                painter.setBrush(QColor(255, 255, 255, 235))
                painter.setPen(QPen(QColor("#dce4ed"), 1))
                painter.drawRoundedRect(message_rect, 10, 10)
                painter.setPen(QColor("#17263c"))
                painter.drawText(
                    message_rect.adjusted(14, 8, -14, -8),
                    Qt.AlignCenter | Qt.TextWordWrap,
                    status,
                )
                return
            painter.drawText(
                self.rect().adjusted(12, 12, -12, -12),
                Qt.AlignTop | Qt.AlignLeft,
                status,
            )

    def wheelEvent(self, event):
        if event.angleDelta().y():
            self.zoom_by(1 if event.angleDelta().y() > 0 else -1)
            event.accept()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_position = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_position is not None and event.buttons() & Qt.LeftButton:
            delta = event.pos() - self._drag_position
            center_x, center_y = self.project(*self.center, self.zoom)
            self.center = self.unproject(
                center_x - delta.x(), center_y - delta.y(), self.zoom
            )
            self._drag_position = event.pos()
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_position = None
        self.setCursor(Qt.ArrowCursor)
        super().mouseReleaseEvent(event)


class MapPanel(QWidget):
    """Interactive street map with simulated fleet and permission-gated device GPS."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.ambulances = []
        self.emergencies = []
        self._location_loader = None
        self._location_loop = None
        self._location_task = None
        self._location_timeout = QTimer(self)
        self._location_timeout.setSingleShot(True)
        self._location_timeout.timeout.connect(self._on_location_timeout)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(12)

        header = QHBoxLayout()
        heading = QVBoxLayout()
        title = QLabel("Fleet Map")
        title.setObjectName("page_title")
        subtitle = QLabel("Live street tiles with fleet and active incident positions")
        subtitle.setObjectName("page_subtitle")
        heading.addWidget(title)
        heading.addWidget(subtitle)
        header.addLayout(heading)
        header.addStretch()

        self.location_button = QPushButton("◎  My location")
        self.location_button.setObjectName("btn_secondary")
        self.location_button.clicked.connect(self._request_device_location)
        header.addWidget(self.location_button)
        layout.addLayout(header)

        controls = QHBoxLayout()
        self.location_status = QLabel(
            "Fleet coordinates are demo data. Device location is only shown after Windows permission."
        )
        self.location_status.setWordWrap(True)
        self.location_status.setStyleSheet(f"color: {COLORS['text_secondary']};")
        controls.addWidget(self.location_status, 1)

        fit_button = QPushButton("Fit fleet")
        fit_button.setObjectName("btn_secondary")
        fit_button.clicked.connect(self.map_canvas_fit)
        controls.addWidget(fit_button)

        zoom_out = QPushButton("−")
        zoom_out.setObjectName("btn_secondary")
        zoom_out.setFixedWidth(42)
        zoom_out.setToolTip("Zoom out")
        zoom_out.clicked.connect(lambda: self.map_canvas.zoom_by(-1))
        controls.addWidget(zoom_out)

        zoom_in = QPushButton("+")
        zoom_in.setObjectName("btn_secondary")
        zoom_in.setFixedWidth(42)
        zoom_in.setToolTip("Zoom in")
        zoom_in.clicked.connect(lambda: self.map_canvas.zoom_by(1))
        controls.addWidget(zoom_in)
        layout.addLayout(controls)

        self.map_canvas = MapCanvas()
        self.map_canvas.tile_status_changed.connect(self._set_map_status)
        self.map_canvas.setObjectName("map_canvas")
        layout.addWidget(self.map_canvas, 1)

        footer = QHBoxLayout()
        self.map_status = QLabel("Loading map tiles…")
        self.map_status.setStyleSheet(f"color: {COLORS['text_secondary']};")
        footer.addWidget(self.map_status)
        self.retry_button = QPushButton("Retry tiles")
        self.retry_button.setObjectName("btn_secondary")
        self.retry_button.clicked.connect(self.map_canvas.retry_tiles)
        self.retry_button.hide()
        footer.addWidget(self.retry_button)
        footer.addStretch()
        attribution = QLabel("Map data © OpenStreetMap contributors")
        attribution.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 11px;")
        footer.addWidget(attribution)
        layout.addLayout(footer)

        self.map_canvas.installEventFilter(self)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(10_000)
        self.refresh()

    def eventFilter(self, watched, event):
        if watched is self.map_canvas and event.type() == QEvent.Resize:
            if not self.ambulances and not self.emergencies:
                self.map_canvas.fit_fleet()
        return super().eventFilter(watched, event)

    def refresh(self):
        self.ambulances = self.db.get_all_ambulances()
        self.emergencies = self.db.get_active_emergencies()
        self.map_canvas.set_map_data(self.ambulances, self.emergencies)
        self._set_map_status(self.map_canvas._tile_status())
        if not getattr(self, "_has_initial_fit", False):
            self.map_canvas.fit_fleet()
            self._has_initial_fit = True

    def _set_map_status(self, message):
        self.map_status.setText(message)
        self.retry_button.setVisible(
            "unavailable" in message.lower() or "could not be loaded" in message.lower()
        )

    def map_canvas_fit(self):
        self.map_canvas.fit_fleet()
        self.location_status.setText("Map fitted to the current fleet and active incidents.")

    def _request_device_location(self):
        if self._location_task is not None:
            return
        if self._location_loader is not None and self._location_loader.isRunning():
            return
        self.location_button.setEnabled(False)
        self.location_status.setText("Loading Windows location services…")
        loader = _LocationModuleLoader(self)
        self._location_loader = loader
        loader.modules_ready.connect(self._on_location_modules_loaded)
        loader.load_error.connect(self._on_location_error)
        loader.finished.connect(self._on_location_loader_finished)
        loader.finished.connect(loader.deleteLater)
        loader.start()

    def _on_location_modules_loaded(self, geolocator, access_status):
        self.location_button.setEnabled(False)
        self.location_status.setText("Requesting Windows location permission…")
        self._geolocator = geolocator
        self._access_status = access_status
        self._location_loop = asyncio.new_event_loop()
        self._location_task = self._location_loop.create_task(
            self._read_device_location()
        )
        self._location_timeout.start(30_000)
        self._pump_location_loop()

    async def _read_device_location(self):
        access = await self._geolocator.request_access_async()
        if access != self._access_status.ALLOWED:
            raise PermissionError(
                "Location access was denied. Allow location access for desktop apps in Windows Settings."
            )
        position = await self._geolocator().get_geoposition_async()
        coordinates = position.coordinate.point.position
        return (
            coordinates.latitude,
            coordinates.longitude,
            position.coordinate.accuracy,
        )

    def _pump_location_loop(self):
        loop = self._location_loop
        task = self._location_task
        if loop is None or task is None:
            return
        loop.call_soon(loop.stop)
        loop.run_forever()
        if not task.done():
            QTimer.singleShot(10, self._pump_location_loop)
            return

        try:
            latitude, longitude, accuracy = task.result()
        except asyncio.CancelledError:
            self._on_location_error(
                "The location request timed out. Check Windows Location services and try again."
            )
        except PermissionError as exc:
            self._on_location_error(str(exc))
        except (OSError, RuntimeError, asyncio.TimeoutError) as exc:
            self._on_location_error(f"Could not read the device location: {exc}")
        else:
            self._on_location_ready(latitude, longitude, accuracy)
        finally:
            self._location_timeout.stop()
            loop.close()
            self._location_loop = None
            self._location_task = None
            self.location_button.setEnabled(True)

    def _on_location_timeout(self):
        if self._location_task is not None:
            self._location_task.cancel()
            self._pump_location_loop()

    def _on_location_loader_finished(self):
        self._location_loader = None
        if self._location_task is None:
            self.location_button.setEnabled(True)

    def _on_location_ready(self, latitude, longitude, accuracy):
        self.map_canvas.set_device_location(latitude, longitude, accuracy)
        self.location_status.setText(
            f"Device location: {latitude:.5f}, {longitude:.5f} "
            f"· ±{accuracy:.0f} m · Windows location services."
        )

    def _on_location_error(self, message):
        self.location_status.setText(message)

