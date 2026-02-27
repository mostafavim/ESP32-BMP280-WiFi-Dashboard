"""
ایستگاه آب‌وهوای هوشمند - PyQt6
دریافت داده از ESP32 + BMP280 از طریق WiFi

نصب:
    pip install PyQt6 pyqtgraph

اجرا:
    python weather_station.py
"""

import sys
import json
import socket
import csv
import os
from datetime import datetime
from collections import deque
from threading import Thread

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QSpinBox, QGroupBox, QGridLayout,
    QStatusBar, QFrame, QFileDialog, QSplitter, QMessageBox, QCheckBox
)
from PyQt6.QtCore import (
    Qt, QTimer, pyqtSignal, QObject, QThread
)
from PyQt6.QtGui import (
    QFont, QColor, QPalette, QIcon, QPainter, QPen, QBrush, QLinearGradient
)

try:
    import pyqtgraph as pg
    HAS_PYQTGRAPH = True
except ImportError:
    HAS_PYQTGRAPH = False
    print("⚠️  pyqtgraph نصب نیست. نمودار غیرفعال است.")
    print("   pip install pyqtgraph")


# ─────────────────────────────────────────
#  ثابت‌ها
# ─────────────────────────────────────────
MAX_POINTS   = 300   # حداکثر نقاط نمودار
UPDATE_MS    = 1000  # بازه رفرش UI (میلی‌ثانیه)

COLORS = {
    "bg":        "#0d1117",
    "card":      "#161b22",
    "border":    "#30363d",
    "accent":    "#58a6ff",
    "green":     "#3fb950",
    "orange":    "#d29922",
    "red":       "#f85149",
    "purple":    "#bc8cff",
    "teal":      "#39d353",
    "text":      "#e6edf3",
    "muted":     "#8b949e",
    "temp":      "#ff7b72",
    "pressure":  "#79c0ff",
    "altitude":  "#56d364",
    "heat":      "#ffa657",
}

# ─────────────────────────────────────────
#  Worker: دریافت داده از ESP32
# ─────────────────────────────────────────
class DataWorker(QObject):
    data_received = pyqtSignal(dict)
    connection_status = pyqtSignal(bool, str)

    def __init__(self):
        super().__init__()
        self._running = False
        self._socket  = None
        self.host     = "192.168.1.100"
        self.port     = 8888

    def connect(self, host: str, port: int):
        self.host = host
        self.port = port
        self._running = True
        Thread(target=self._run, daemon=True).start()

    def disconnect(self):
        self._running = False
        if self._socket:
            try:
                self._socket.close()
            except:
                pass

    def _run(self):
        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._socket.settimeout(5)
            self._socket.connect((self.host, self.port))
            self.connection_status.emit(True, f"متصل به {self.host}:{self.port}")

            buffer = ""
            while self._running:
                try:
                    chunk = self._socket.recv(1024).decode("utf-8")
                    if not chunk:
                        break
                    buffer += chunk
                    while "\n" in buffer:
                        line, buffer = buffer.split("\n", 1)
                        line = line.strip()
                        if line:
                            try:
                                data = json.loads(line)
                                data["received_at"] = datetime.now().strftime("%H:%M:%S")
                                data["date"] = datetime.now().strftime("%Y-%m-%d")
                                self.data_received.emit(data)
                            except json.JSONDecodeError:
                                pass
                except socket.timeout:
                    continue
                except Exception as e:
                    break

        except Exception as e:
            self.connection_status.emit(False, f"خطا: {str(e)}")
        finally:
            self.connection_status.emit(False, "قطع اتصال")


# ─────────────────────────────────────────
#  کارت نمایش مقدار
# ─────────────────────────────────────────
class MetricCard(QFrame):
    def __init__(self, title: str, unit: str, icon: str, color: str):
        super().__init__()
        self.color = color
        self.setFixedHeight(140)
        self.setStyleSheet(f"""
            MetricCard {{
                background: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 12px;
                border-left: 3px solid {color};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        # عنوان
        header = QHBoxLayout()
        icon_lbl = QLabel(icon)
        icon_lbl.setFont(QFont("Segoe UI Emoji", 18))
        title_lbl = QLabel(title)
        title_lbl.setFont(QFont("Segoe UI", 10))
        title_lbl.setStyleSheet(f"color: {COLORS['muted']}; border: none;")
        header.addWidget(icon_lbl)
        header.addWidget(title_lbl)
        header.addStretch()
        layout.addLayout(header)

        # مقدار اصلی
        self.value_lbl = QLabel("--")
        self.value_lbl.setFont(QFont("Consolas", 28, QFont.Weight.Bold))
        self.value_lbl.setStyleSheet(f"color: {color}; border: none;")
        layout.addWidget(self.value_lbl)

        # آمار (min/max/avg)
        stats = QHBoxLayout()
        self.min_lbl = QLabel(f"کمینه: --{unit}")
        self.max_lbl = QLabel(f"بیشینه: --{unit}")
        self.avg_lbl = QLabel(f"میانگین: --{unit}")
        for lbl in [self.min_lbl, self.max_lbl, self.avg_lbl]:
            lbl.setFont(QFont("Segoe UI", 8))
            lbl.setStyleSheet(f"color: {COLORS['muted']}; border: none;")
            stats.addWidget(lbl)
        stats.addStretch()
        layout.addLayout(stats)

        self.unit = unit
        self._data = []

    def update_value(self, value: float):
        self._data.append(value)
        if len(self._data) > MAX_POINTS:
            self._data.pop(0)

        self.value_lbl.setText(f"{value:.1f}{self.unit}")
        if self._data:
            mn = min(self._data)
            mx = max(self._data)
            av = sum(self._data) / len(self._data)
            self.min_lbl.setText(f"کمینه: {mn:.1f}{self.unit}")
            self.max_lbl.setText(f"بیشینه: {mx:.1f}{self.unit}")
            self.avg_lbl.setText(f"میانگین: {av:.1f}{self.unit}")

    def reset(self):
        self._data.clear()
        self.value_lbl.setText("--")
        self.min_lbl.setText(f"کمینه: --{self.unit}")
        self.max_lbl.setText(f"بیشینه: --{self.unit}")
        self.avg_lbl.setText(f"میانگین: --{self.unit}")


# ─────────────────────────────────────────
#  پنجره اصلی
# ─────────────────────────────────────────
class WeatherStation(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🌤️ ایستگاه آب‌وهوای هوشمند  |  ESP32 + BMP280")
        self.setMinimumSize(1200, 750)

        # داده
        self._worker    = DataWorker()
        self._connected = False
        self._log       = []
        self._t_data    = deque(maxlen=MAX_POINTS)
        self._p_data    = deque(maxlen=MAX_POINTS)
        self._a_data    = deque(maxlen=MAX_POINTS)
        self._h_data    = deque(maxlen=MAX_POINTS)
        self._x_data    = deque(maxlen=MAX_POINTS)  # زمان (ثانیه)
        self._counter   = 0

        # آستانه هشدار
        self._alert_temp_max  = 40.0
        self._alert_temp_min  = 0.0
        self._alert_press_max = 1040.0
        self._alert_press_min = 980.0
        self._alerts_enabled  = True

        self._apply_theme()
        self._build_ui()
        self._connect_signals()

        # تایمر UI
        self._ui_timer = QTimer()
        self._ui_timer.timeout.connect(self._refresh_plots)
        self._ui_timer.start(UPDATE_MS)

    # ──────────────────────── تم ────────────────────────
    def _apply_theme(self):
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: {COLORS['bg']};
                color: {COLORS['text']};
                font-family: 'Segoe UI', Tahoma, sans-serif;
            }}
            QGroupBox {{
                border: 1px solid {COLORS['border']};
                border-radius: 8px;
                margin-top: 8px;
                font-size: 11px;
                color: {COLORS['muted']};
                padding: 8px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                padding: 0 6px;
            }}
            QPushButton {{
                background: {COLORS['accent']};
                color: #000;
                border: none;
                border-radius: 6px;
                padding: 7px 16px;
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background: #79c0ff;
            }}
            QPushButton:disabled {{
                background: {COLORS['border']};
                color: {COLORS['muted']};
            }}
            QPushButton#danger {{
                background: {COLORS['red']};
                color: white;
            }}
            QPushButton#danger:hover {{
                background: #ff6b6b;
            }}
            QPushButton#success {{
                background: {COLORS['green']};
                color: #000;
            }}
            QLineEdit, QSpinBox {{
                background: {COLORS['card']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 5px 10px;
                color: {COLORS['text']};
                font-size: 12px;
            }}
            QLineEdit:focus, QSpinBox:focus {{
                border-color: {COLORS['accent']};
            }}
            QCheckBox {{
                color: {COLORS['muted']};
                font-size: 11px;
            }}
            QCheckBox::indicator:checked {{
                background: {COLORS['accent']};
                border-radius: 3px;
            }}
            QStatusBar {{
                background: {COLORS['card']};
                color: {COLORS['muted']};
                border-top: 1px solid {COLORS['border']};
                font-size: 11px;
            }}
            QLabel#heading {{
                font-size: 20px;
                font-weight: bold;
                color: {COLORS['text']};
            }}
            QLabel#subtitle {{
                font-size: 11px;
                color: {COLORS['muted']};
            }}
        """)

    # ──────────────────────── UI ────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 8)
        root.setSpacing(12)

        # هدر
        root.addLayout(self._build_header())

        # محتوا
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ستون چپ: اتصال + کارت‌ها + هشدارها
        left = QWidget()
        left.setFixedWidth(320)
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 8, 0)
        left_lay.setSpacing(10)
        left_lay.addWidget(self._build_connection_panel())
        left_lay.addLayout(self._build_cards())
        left_lay.addWidget(self._build_alert_panel())
        left_lay.addStretch()

        # ستون راست: نمودارها
        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(8, 0, 0, 0)
        right_lay.addWidget(self._build_charts())

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter)

        # نوار پایین
        self._build_statusbar()

    def _build_header(self):
        h = QHBoxLayout()

        title = QLabel("🌤️ ایستگاه آب‌وهوای هوشمند")
        title.setObjectName("heading")
        subtitle = QLabel("ESP32 + BMP280  •  WiFi TCP")
        subtitle.setObjectName("subtitle")

        title_col = QVBoxLayout()
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        h.addLayout(title_col)
        h.addStretch()

        # دکمه ذخیره CSV
        self.btn_save = QPushButton("💾 ذخیره CSV")
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._save_csv)
        h.addWidget(self.btn_save)

        # دکمه ریست
        btn_reset = QPushButton("🔄 ریست داده")
        btn_reset.setObjectName("danger")
        btn_reset.clicked.connect(self._reset_data)
        h.addWidget(btn_reset)

        return h

    def _build_connection_panel(self):
        box = QGroupBox("⚙️  اتصال به ESP32")
        lay = QVBoxLayout(box)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("IP:"))
        self.inp_host = QLineEdit("192.168.1.100")
        self.inp_host.setPlaceholderText("آدرس IP از Serial Monitor")
        row1.addWidget(self.inp_host)
        lay.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Port:"))
        self.inp_port = QLineEdit("8888")
        self.inp_port.setFixedWidth(70)
        row2.addWidget(self.inp_port)
        row2.addStretch()
        lay.addLayout(row2)

        self.btn_connect = QPushButton("🔌 اتصال")
        self.btn_connect.setObjectName("success")
        self.btn_connect.clicked.connect(self._toggle_connection)
        lay.addWidget(self.btn_connect)

        # وضعیت
        self.lbl_status = QLabel("⚪ قطع")
        self.lbl_status.setStyleSheet(f"color: {COLORS['muted']}; font-size: 11px;")
        lay.addWidget(self.lbl_status)

        self.lbl_last_update = QLabel("آخرین بروزرسانی: --")
        self.lbl_last_update.setStyleSheet(f"color: {COLORS['muted']}; font-size: 10px;")
        lay.addWidget(self.lbl_last_update)

        # سیگنال قدرت
        self.lbl_rssi = QLabel("📶 RSSI: --")
        self.lbl_rssi.setStyleSheet(f"color: {COLORS['muted']}; font-size: 10px;")
        lay.addWidget(self.lbl_rssi)

        return box

    def _build_cards(self):
        lay = QVBoxLayout()
        lay.setSpacing(8)

        self.card_temp  = MetricCard("دما", "°C", "🌡️", COLORS["temp"])
        self.card_press = MetricCard("فشار هوا", " hPa", "🌀", COLORS["pressure"])
        self.card_alt   = MetricCard("ارتفاع", " m", "🏔️", COLORS["altitude"])
        self.card_heat  = MetricCard("شاخص گرمایی", "°C", "🔥", COLORS["heat"])

        for c in [self.card_temp, self.card_press, self.card_alt, self.card_heat]:
            lay.addWidget(c)

        return lay

    def _build_alert_panel(self):
        box = QGroupBox("🔔  هشدارها")
        lay = QGridLayout(box)

        self.chk_alerts = QCheckBox("فعال")
        self.chk_alerts.setChecked(True)
        self.chk_alerts.stateChanged.connect(
            lambda s: setattr(self, "_alerts_enabled", bool(s))
        )
        lay.addWidget(self.chk_alerts, 0, 0, 1, 2)

        lay.addWidget(QLabel("دمای بیشینه (°C):"), 1, 0)
        self.sp_tmax = QSpinBox()
        self.sp_tmax.setRange(-50, 100)
        self.sp_tmax.setValue(40)
        self.sp_tmax.valueChanged.connect(lambda v: setattr(self, "_alert_temp_max", float(v)))
        lay.addWidget(self.sp_tmax, 1, 1)

        lay.addWidget(QLabel("دمای کمینه (°C):"), 2, 0)
        self.sp_tmin = QSpinBox()
        self.sp_tmin.setRange(-50, 100)
        self.sp_tmin.setValue(0)
        self.sp_tmin.valueChanged.connect(lambda v: setattr(self, "_alert_temp_min", float(v)))
        lay.addWidget(self.sp_tmin, 2, 1)

        lay.addWidget(QLabel("فشار بیشینه (hPa):"), 3, 0)
        self.sp_pmax = QSpinBox()
        self.sp_pmax.setRange(800, 1200)
        self.sp_pmax.setValue(1040)
        self.sp_pmax.valueChanged.connect(lambda v: setattr(self, "_alert_press_max", float(v)))
        lay.addWidget(self.sp_pmax, 3, 1)

        lay.addWidget(QLabel("فشار کمینه (hPa):"), 4, 0)
        self.sp_pmin = QSpinBox()
        self.sp_pmin.setRange(800, 1200)
        self.sp_pmin.setValue(980)
        self.sp_pmin.valueChanged.connect(lambda v: setattr(self, "_alert_press_min", float(v)))
        lay.addWidget(self.sp_pmin, 4, 1)

        return box

    def _build_charts(self):
        if not HAS_PYQTGRAPH:
            lbl = QLabel("⚠️ نمودار نیاز به نصب pyqtgraph دارد:\n\npip install pyqtgraph")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(f"color: {COLORS['orange']}; font-size: 14px;")
            return lbl

        pg.setConfigOption("background", COLORS["bg"])
        pg.setConfigOption("foreground", COLORS["text"])

        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setSpacing(6)

        def make_plot(title, ylabel, color, unit):
            plot = pg.PlotWidget()
            plot.setTitle(f"  {title}", color=COLORS["muted"], size="11pt")
            plot.setLabel("left", ylabel, color=COLORS["muted"])
            plot.setLabel("bottom", "زمان (ثانیه)", color=COLORS["muted"])
            plot.showGrid(x=True, y=True, alpha=0.15)
            plot.getPlotItem().getAxis("left").setStyle(tickFont=QFont("Consolas", 8))
            plot.getPlotItem().getAxis("bottom").setStyle(tickFont=QFont("Consolas", 8))
            plot.setMinimumHeight(150)

            # خط اصلی
            pen = pg.mkPen(color=color, width=2)
            curve = plot.plot(pen=pen, name=title)

            # منطقه زیر نمودار
            fill_color = QColor(color)
            fill_color.setAlpha(25)
            fill = pg.FillBetweenItem(
                curve,
                plot.plot([0], [0], pen=pg.mkPen(None)),
                brush=pg.mkBrush(fill_color)
            )
            plot.addItem(fill)

            return plot, curve

        self.plt_temp,  self.curve_temp  = make_plot("دما", "°C",    COLORS["temp"],     "°C")
        self.plt_press, self.curve_press = make_plot("فشار", "hPa",  COLORS["pressure"], "hPa")
        self.plt_alt,   self.curve_alt   = make_plot("ارتفاع", "m",  COLORS["altitude"], "m")
        self.plt_heat,  self.curve_heat  = make_plot("شاخص گرمایی", "°C", COLORS["heat"], "°C")

        for p in [self.plt_temp, self.plt_press, self.plt_alt, self.plt_heat]:
            lay.addWidget(p)

        return container

    def _build_statusbar(self):
        sb = self.statusBar()
        self.lbl_count = QLabel("تعداد نمونه‌ها: 0")
        self.lbl_alert_status = QLabel("")
        sb.addWidget(self.lbl_count)
        sb.addPermanentWidget(self.lbl_alert_status)

    # ──────────────────────── سیگنال‌ها ────────────────────────
    def _connect_signals(self):
        self._worker.data_received.connect(self._on_data)
        self._worker.connection_status.connect(self._on_status)

    # ──────────────────────── اتصال ────────────────────────
    def _toggle_connection(self):
        if self._connected:
            self._worker.disconnect()
            self.btn_connect.setText("🔌 اتصال")
            self.btn_connect.setObjectName("success")
            self._apply_theme()
        else:
            host = self.inp_host.text().strip()
            port = int(self.inp_port.text().strip() or "8888")
            self._worker.connect(host, port)
            self.btn_connect.setText("⏳ در حال اتصال...")
            self.btn_connect.setEnabled(False)

    @staticmethod
    def _status_color(connected: bool) -> str:
        return COLORS["green"] if connected else COLORS["red"]

    def _on_status(self, ok: bool, msg: str):
        self._connected = ok
        icon = "🟢" if ok else "🔴"
        self.lbl_status.setText(f"{icon} {msg}")
        self.lbl_status.setStyleSheet(
            f"color: {self._status_color(ok)}; font-size: 11px;"
        )
        self.btn_connect.setEnabled(True)
        if ok:
            self.btn_connect.setText("🔌 قطع اتصال")
            self.btn_connect.setObjectName("danger")
        else:
            self.btn_connect.setText("🔌 اتصال")
            self.btn_connect.setObjectName("success")
        self._apply_theme()

    # ──────────────────────── دریافت داده ────────────────────────
    def _on_data(self, data: dict):
        t   = data.get("temperature", 0)
        p   = data.get("pressure",    0)
        a   = data.get("altitude",    0)
        h   = data.get("heat_index",  0)
        rssi = data.get("rssi",       0)

        # ذخیره سری زمانی
        self._t_data.append(t)
        self._p_data.append(p)
        self._a_data.append(a)
        self._h_data.append(h)
        self._x_data.append(self._counter)
        self._counter += 1

        # بروزرسانی کارت‌ها
        self.card_temp.update_value(t)
        self.card_press.update_value(p)
        self.card_alt.update_value(a)
        self.card_heat.update_value(h)

        # بروزرسانی برچسب‌ها
        self.lbl_last_update.setText(f"آخرین بروزرسانی: {data.get('received_at','')}")
        self.lbl_rssi.setText(f"📶 RSSI: {rssi} dBm")
        self.lbl_count.setText(f"تعداد نمونه‌ها: {self._counter}")

        # لاگ
        row = {
            "date": data.get("date", ""),
            "time": data.get("received_at", ""),
            "temperature": t,
            "pressure": p,
            "altitude": a,
            "heat_index": h,
            "rssi": rssi,
        }
        self._log.append(row)
        self.btn_save.setEnabled(True)

        # هشدارها
        self._check_alerts(t, p)

    # ──────────────────────── رفرش نمودار ────────────────────────
    def _refresh_plots(self):
        if not HAS_PYQTGRAPH or not self._x_data:
            return
        x = list(self._x_data)
        self.curve_temp.setData(x, list(self._t_data))
        self.curve_press.setData(x, list(self._p_data))
        self.curve_alt.setData(x, list(self._a_data))
        self.curve_heat.setData(x, list(self._h_data))

    # ──────────────────────── هشدار ────────────────────────
    def _check_alerts(self, temp: float, pressure: float):
        if not self._alerts_enabled:
            self.lbl_alert_status.setText("")
            return

        alerts = []
        if temp > self._alert_temp_max:
            alerts.append(f"🔴 دما بالاست: {temp:.1f}°C")
        if temp < self._alert_temp_min:
            alerts.append(f"🔵 دما پایین‌تر از حد مجاز: {temp:.1f}°C")
        if pressure > self._alert_press_max:
            alerts.append(f"🔴 فشار بالاست: {pressure:.1f}hPa")
        if pressure < self._alert_press_min:
            alerts.append(f"🔵 فشار پایین‌تر از حد مجاز: {pressure:.1f}hPa")

        if alerts:
            msg = "  |  ".join(alerts)
            self.lbl_alert_status.setText(msg)
            self.lbl_alert_status.setStyleSheet(f"color: {COLORS['red']}; font-weight: bold;")
        else:
            self.lbl_alert_status.setText("✅ همه مقادیر نرمال")
            self.lbl_alert_status.setStyleSheet(f"color: {COLORS['green']};")

    # ──────────────────────── ذخیره CSV ────────────────────────
    def _save_csv(self):
        if not self._log:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره داده‌ها", 
            f"weather_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV Files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=self._log[0].keys())
                writer.writeheader()
                writer.writerows(self._log)
            QMessageBox.information(self, "✅ موفق",
                f"فایل با موفقیت ذخیره شد:\n{path}\n\n{len(self._log)} ردیف داده")
        except Exception as e:
            QMessageBox.critical(self, "❌ خطا", f"خطا در ذخیره: {str(e)}")

    # ──────────────────────── ریست ────────────────────────
    def _reset_data(self):
        reply = QMessageBox.question(
            self, "تأیید", "همه داده‌ها پاک شوند؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._t_data.clear()
            self._p_data.clear()
            self._a_data.clear()
            self._h_data.clear()
            self._x_data.clear()
            self._log.clear()
            self._counter = 0
            for c in [self.card_temp, self.card_press, self.card_alt, self.card_heat]:
                c.reset()
            self.lbl_count.setText("تعداد نمونه‌ها: 0")
            self.btn_save.setEnabled(False)
            if HAS_PYQTGRAPH:
                for curve in [self.curve_temp, self.curve_press, self.curve_alt, self.curve_heat]:
                    curve.setData([], [])

    def closeEvent(self, event):
        self._worker.disconnect()
        event.accept()


# ─────────────────────────────────────────
#  اجرا
# ─────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("ایستگاه آب‌وهوای هوشمند")
    win = WeatherStation()
    win.show()
    sys.exit(app.exec())
