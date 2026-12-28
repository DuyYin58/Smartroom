"""Chạy: python main.py. Giao diện được nạp trực tiếp từ Qt Designer .ui."""
import argparse
from pathlib import Path
import sys
import time

from PyQt5 import uic
from PyQt5.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPalette
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QVBoxLayout, QBoxLayout

from room import Room
from weather_ai import CITIES, condition, fetch_weather, train_and_predict, vn_now
from widgets import ForecastChart, IconBadge, TemperatureArt, WeatherArt

ROOT = Path(__file__).resolve().parent


class WeatherWorker(QThread):
    completed = pyqtSignal(object)
    failed = pyqtSignal(str)
    progress = pyqtSignal(str)

    def __init__(self, city, parent=None):
        super().__init__(parent)
        self.city = city

    def run(self):
        try:
            self.progress.emit("Đang tải dữ liệu Open-Meteo…")
            weather = fetch_weather(self.city)
            self.progress.emit("Đang huấn luyện AI và kiểm thử theo thời gian…")
            self.completed.emit(train_and_predict(weather))
        except Exception as error:
            self.failed.emit(str(error))


class SmartRoomWindow(QMainWindow):
    def __init__(self, autostart=True):
        super().__init__()
        uic.loadUi(str(ROOT / "ui" / "smart_room.ui"), self)
        style = (ROOT / "style.qss").read_text(encoding="utf-8")
        self.setStyleSheet(style.replace("@ASSETS@", (ROOT / "assets").as_posix()))
        # Đồng bộ màu nền cho hộp thoại và các điều khiển Qt gốc.
        palette = self.palette()
        for role, color in (
            (QPalette.Window, "#111d2d"), (QPalette.WindowText, "#e3ecf5"),
            (QPalette.Base, "#0e1b2b"), (QPalette.AlternateBase, "#19283a"),
            (QPalette.Text, "#e3ecf5"), (QPalette.Button, "#202e3e"),
            (QPalette.ButtonText, "#e3ecf5"), (QPalette.Highlight, "#356554"),
            (QPalette.HighlightedText, "#effff7"),
            (QPalette.ToolTipBase, "#243447"), (QPalette.ToolTipText, "#e8f3fa"),
        ):
            palette.setColor(role, QColor(color))
        self.setPalette(palette)
        self.room = Room()
        self.weather = None
        self.worker = None
        self._closing = False
        self._last_tick = time.monotonic()
        self._last_online = {}
        self._weather_cache = {}
        self._compact = None
        self.activityLog.document().setMaximumBlockCount(80)
        self.cityCombo.addItems(CITIES.keys())
        self.fanSpeedCombo.addItems(["1 · Nhẹ", "2 · Vừa", "3 · Mạnh"])
        for kind in ("light", "ac", "fan"):
            self.mount(getattr(self, kind + "Icon"), IconBadge(kind))
        self.mount(self.brandIcon, IconBadge("brand"))
        self.mount(self.roomIcon, IconBadge("room"))
        self.room_art = TemperatureArt()
        self.mount(self.temperatureArt, self.room_art)
        self.weather_art = WeatherArt()
        self.mount(self.weatherArt, self.weather_art)
        self.chart = ForecastChart()
        self.mount(self.chartHost, self.chart)
        self.lightToggle.clicked.connect(lambda checked: self.toggle_device("light", checked))
        self.acToggle.clicked.connect(lambda checked: self.toggle_device("ac", checked))
        self.fanToggle.clicked.connect(lambda checked: self.toggle_device("fan", checked))
        self.btnAuto.clicked.connect(self.set_auto)
        self.brightnessSlider.valueChanged.connect(self.set_brightness)
        self.setpointSpin.valueChanged.connect(self.set_setpoint)
        self.fanSpeedCombo.currentIndexChanged.connect(self.set_speed)
        self.sensorSlider.valueChanged.connect(self.set_sensor)
        self.pauseSensor.toggled.connect(self.pause_changed)
        self.btnHome.clicked.connect(lambda: self.apply_scene("home"))
        self.btnSleep.clicked.connect(lambda: self.apply_scene("sleep"))
        self.btnAway.clicked.connect(lambda: self.apply_scene("away"))
        self.btnOnline.clicked.connect(self.start_weather)
        self.cityCombo.currentIndexChanged.connect(lambda: self.start_weather())
        self.btnHelp.clicked.connect(self.help_dialog)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(2000)
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.autoCaption.setToolTip("Máy lạnh: ≥29°C bật, ≤27°C tắt. Quạt: ≥27°C bật, ≤26°C tắt.\n"
                                   "Tự động dùng cảm biến phòng, độc lập với dự báo AI ngoài trời.")
        self.update_clock()
        self.render_room()
        self.log("Sẵn sàng. Thiết bị và cảm biến đang được mô phỏng.")
        self.statusLabel.setText("Sẵn sàng · Đang kết nối dữ liệu thời tiết")
        self.statusLabel.setWordWrap(True)
        QTimer.singleShot(0, self.arrange_layout)
        if autostart:
            QTimer.singleShot(120, self.start_weather)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_compact"):
            QTimer.singleShot(0, self.arrange_layout)

    def arrange_layout(self):
        compact = self.width() - 192 - 52 < 1060
        if compact == self._compact:
            return
        self._compact = compact
        for box, weights in ((self.topLayout, (11, 9)), (self.devicesLayout, (1, 1, 1)),
                             (self.bottomLayout, (7, 4))):
            box.setDirection(QBoxLayout.TopToBottom if compact else QBoxLayout.LeftToRight)
            for index, weight in enumerate(weights):
                box.setStretch(index, 0 if compact else weight)

    @staticmethod
    def mount(host, child):
        box = QVBoxLayout(host)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(child)

    def update_clock(self):
        self.clockLabel.setText(vn_now().strftime("%H:%M:%S  ·  %d/%m/%Y"))

    def log(self, text):
        self.activityLog.appendPlainText(vn_now().strftime("%H:%M") + "  " + text)
        bar = self.activityLog.verticalScrollBar()
        bar.setValue(bar.maximum())

    def manual_mode(self):
        if self.room.automatic:
            self.room.automatic = False
            self.log("Chuyển sang điều khiển thủ công.")

    def toggle_device(self, device, checked):
        self.manual_mode()
        setattr(self.room, device, checked)
        if device == "ac" and not checked:
            self.room.cooling = False
        self.room.update_thermostat()
        name = {"light": "Đèn", "ac": "Máy lạnh", "fan": "Quạt"}[device]
        self.log(f"{name}: {'bật' if checked else 'tắt'}.")
        self.render_room()

    def set_auto(self, checked):
        self.room.automatic = checked
        self.room.auto_control()
        self.log("Tự động: " + ("bật; máy lạnh ≥29°C bật, ≤27°C tắt." if checked else "tắt."))
        self.render_room()

    def set_brightness(self, value):
        self.room.brightness = value
        self.render_room()

    def set_setpoint(self, value):
        self.room.setpoint = value
        self.room.update_thermostat()
        self.log(f"Đặt máy lạnh {value}°C.")
        self.render_room()

    def set_speed(self, index):
        self.room.fan_speed = index + 1
        self.log(f"Tốc độ quạt: {index + 1}.")
        self.render_room()

    def set_sensor(self, value):
        before = (self.room.ac, self.room.fan)
        self.room.temperature = value / 10
        self.room.auto_control()
        if before != (self.room.ac, self.room.fan):
            self.log("Tự động cập nhật thiết bị theo nhiệt độ phòng.")
        self.render_room()

    def pause_changed(self, checked):
        self._last_tick = time.monotonic()
        self.log("Đã tạm dừng cảm biến; kéo thanh để thử ngưỡng." if checked else "Tiếp tục cảm biến mô phỏng.")
        self.render_room()

    def apply_scene(self, scene):
        self.room.scene(scene)
        names = {"home": "Về nhà", "sleep": "Đi ngủ", "away": "Ra ngoài"}
        self.sceneHint.setText("Đã áp dụng: " + names[scene])
        self.log("Kịch bản " + names[scene] + " đã áp dụng.")
        self.render_room()

    def tick(self):
        now = time.monotonic()
        seconds = min(10, now - self._last_tick)
        self._last_tick = now
        if not self.pauseSensor.isChecked():
            before = (self.room.ac, self.room.fan)
            self.room.tick(seconds)
            if before != (self.room.ac, self.room.fan):
                self.log("Tự động cập nhật máy lạnh/quạt theo cảm biến.")
        else:
            # Cảm biến dừng nhưng thời gian tiêu thụ điện vẫn trôi.
            self.room.energy_wh += self.room.power_w * seconds / 3600
        self.render_room()

    def sync(self, widget, setter, value):
        previous = widget.blockSignals(True)
        getattr(widget, setter)(value)
        widget.blockSignals(previous)

    def render_room(self):
        r = self.room
        self.temperatureLabel.setText(f"{r.temperature:.1f} °C")
        comfort = "Mát  ·  Có thể giảm làm lạnh" if r.temperature < 24 else (
            "Dễ chịu  ·  Không gian thoải mái" if r.temperature <= 27 else "Hơi ấm  ·  Có thể bật quạt")
        self.comfortLabel.setText(comfort)
        self.humidityLabel.setText(f"Độ ẩm {r.humidity:.0f}%   ·   DHT22 mô phỏng   ·   "
                                   + ("Đang tạm dừng" if self.pauseSensor.isChecked() else "Cập nhật mỗi 2 giây"))
        self.sync(self.sensorSlider, "setValue", max(150, min(400, round(r.temperature * 10))))
        self.sync(self.brightnessSlider, "setValue", r.brightness)
        self.sync(self.setpointSpin, "setValue", r.setpoint)
        self.sync(self.fanSpeedCombo, "setCurrentIndex", r.fan_speed - 1)
        self.brightnessLabel.setText(f"{r.brightness}%")
        self.deviceCountLabel.setText(f"{sum((r.light, r.ac, r.fan)):02d} / 03")
        self.roomModeLabel.setText("Tự động theo cảm biến" if r.automatic else "Điều khiển thủ công")
        self.room_art.set_state(r.light)
        self.brightnessSlider.setEnabled(r.light)
        self.setpointSpin.setEnabled(r.ac)
        self.fanSpeedCombo.setEnabled(r.fan)
        for name in ("light", "ac", "fan"):
            toggle = getattr(self, name + "Toggle")
            state = getattr(r, name)
            self.sync(toggle, "setChecked", state)
            toggle.setText("BẬT" if state else "TẮT")
            toggle.setAccessibleName(f"{getattr(self, name + 'Title').text()}: {'bật' if state else 'tắt'}")
            card = getattr(self, name + "Card")
            if card.property("active") != state:
                card.setProperty("active", state)
                card.style().unpolish(card)
                card.style().polish(card)
                card.update()
        self.sync(self.btnAuto, "setChecked", r.automatic)
        self.btnAuto.setText("BẬT" if r.automatic else "TẮT")
        self.lightStatus.setText(f"Đang bật · Độ sáng {r.brightness}%" if r.light else "Đang tắt · 0 W")
        self.acStatus.setText(("Đang làm lạnh" if r.cooling else "Chờ / duy trì nhiệt độ") + f" · {r.setpoint}°C" if r.ac else "Đang tắt · 0 W")
        self.fanStatus.setText(f"Đang quay · Mức {r.fan_speed}/3" if r.fan else "Đang tắt · 0 W")
        self.powerLabel.setText(f"Công suất ước tính: {r.power_w:.0f} W")
        self.energyLabel.setText(f"Điện năng phiên này: {r.energy_wh:.2f} Wh · Mô phỏng")
        self.update_advice()

    def update_advice(self):
        if not self.weather:
            self.aiAdvice.setText("AI dự báo nhiệt độ ngoài trời; cảm biến trong phòng được mô phỏng độc lập.")
            return
        peak = max(self.weather.ai_forecast)
        advice = ("Dự báo nóng: có thể chuẩn bị làm mát." if peak >= 30
                  else "Ngoài trời có xu hướng dịu: cân nhắc giảm làm lạnh.")
        self.aiAdvice.setText(f"Gợi ý theo ngưỡng: {advice} Đỉnh 6h: {peak:.1f}°C.")

    def start_weather(self):
        if self.worker and self.worker.isRunning():
            return
        city = self.cityCombo.currentText()
        cached = self._weather_cache.get(city)
        if cached and time.monotonic() - self._last_online.get(city, -1000) < 60:
            self.show_weather(cached, remember=False)
            self.statusLabel.setText("Đang dùng bản vừa cập nhật. Có thể tải lại sau 60 giây.")
            return
        for control in (self.cityCombo, self.btnOnline):
            control.setEnabled(False)
        self.btnOnline.setText("Đang xử lý…")
        self.weatherSource.setText("ĐANG KẾT NỐI")
        self.worker = WeatherWorker(city, self)
        self.worker.completed.connect(self.show_weather)
        self.worker.failed.connect(self.weather_failed)
        self.worker.progress.connect(self.statusLabel.setText)
        self.worker.finished.connect(self.weather_finished)
        self.worker.start()

    def show_weather(self, weather, remember=True):
        if self._closing:
            return
        self.weather = weather
        if remember:
            self._weather_cache[weather.city] = weather
            self._last_online[weather.city] = time.monotonic()
        self.room.outdoor = weather.current_temp
        self.weatherTitle.setText("NGOÀI TRỜI · " + weather.city.upper())
        self.weatherSource.setText("DEMO" if weather.demo else "TRỰC TUYẾN")
        self.weatherTemperature.setText(f"{weather.current_temp:.1f} °C")
        self.weatherCondition.setText(condition(weather.code))
        rain = "—" if weather.rain[0] is None else f"{weather.rain[0]:.0f}%"
        self.weatherHumidity.setText(f"{weather.humidity:.0f}%")
        self.weatherWind.setText(f"{weather.wind:.1f} km/h")
        self.weatherRain.setText(rain)
        self.weather_art.set_code(weather.code)
        mode = "Dữ liệu tổng hợp" if weather.demo else "Open-Meteo · Dữ liệu mô hình khí tượng"
        self.weatherUpdated.setText(mode + " · " + weather.observed_at.strftime("%H:%M %d/%m"))
        self.aiSource.setText(f"{'DEMO · ' if weather.demo else ''}Nhiệt độ ngoài trời · {len(weather.temperatures)//24} ngày dữ liệu · Dự báo 6 giờ")
        self.aiMetric.setText(f"MAE kiểm thử 6h: {weather.mae:.2f}°C  ·  Mốc giữ nguyên: {weather.baseline_mae:.2f}°C  ·  {weather.test_samples} mẫu")
        self.aiMetric.setToolTip("Kiểm thử 20% cuối chuỗi, cách tập huấn luyện 5 mẫu.\n"
                                 "MAE trung bình cả 6 chân trời, trên dữ liệu tổng hợp hoặc đầu ra Open-Meteo.\n"
                                 "Các mẫu kiểm thử chồng lấn; không phải kiểm chứng bằng trạm khí tượng độc lập.")
        self.chart.set_weather(weather)
        self.log(f"AI sẵn sàng: {weather.city} · {'demo' if weather.demo else 'Open-Meteo'}.")
        self.statusLabel.setText("AI dùng dữ liệu demo" if weather.demo else "Đã cập nhật Open-Meteo và huấn luyện AI")
        self.render_room()

    def weather_failed(self, message):
        if self._closing:
            return
        self.weatherSource.setText("DỮ LIỆU CŨ" if self.weather else "CHƯA CÓ DỮ LIỆU")
        if self.weather:
            self.statusLabel.setText("Không tải được thời tiết; dữ liệu đang hiển thị được giữ nguyên.")
        else:
            self.weatherCondition.setText("Chưa kết nối được thời tiết")
            self.aiSource.setText("Cần dữ liệu thời tiết trực tuyến để tạo dự báo AI")
            self.statusLabel.setText("Chưa tải được thời tiết. Kiểm tra Internet rồi bấm Cập nhật thời tiết.")
        self.statusLabel.setToolTip(message)
        self.log("Tải thời tiết/AI thất bại. Kiểm tra Internet và thử cập nhật lại.")
        self.log("Chi tiết: " + message[:220])

    def weather_finished(self):
        worker = self.worker
        self.worker = None
        if worker is not None:
            worker.deleteLater()
        for control in (self.cityCombo, self.btnOnline):
            control.setEnabled(True)
        self.btnOnline.setText("Cập nhật thời tiết")
        if self._closing:
            self.close()

    def help_dialog(self):
        QMessageBox.information(self, "Hướng dẫn Luma Room",
            "1. Bấm BẬT/TẮT để điều khiển đèn, máy lạnh và quạt.\n"
            "2. Chỉnh độ sáng, nhiệt độ đặt và tốc độ quạt khi thiết bị bật.\n"
            "3. Bật Tự động: máy lạnh bật từ 29°C, tắt ở 27°C; "
            "quạt bật từ 27°C, tắt ở 26°C. Chỉnh công tắc thủ công sẽ tắt tự động.\n"
            "4. Kéo thanh Thử nhiệt độ; chọn Tạm dừng để giữ giá trị khi mô phỏng.\n"
            "5. Thời tiết tự tải khi mở ứng dụng hoặc đổi thành phố. "
            "Bấm Cập nhật thời tiết để tải lại (cần Internet).\n"
            "6. AI Random Forest học 45 ngày nhiệt độ để dự báo 6 giờ. "
            "MAE được tính trên 20% cuối chuỗi, không xáo trộn thời gian.\n\n"
            "Đây là mô phỏng trên máy tính. Chưa kết nối phần cứng. "
            "Nhiệt độ phòng, điện năng và công suất đều giả lập. "
            "AI chỉ dự báo nhiệt độ ngoài trời; mưa lấy từ API. "
            "Tự động và gợi ý dùng quy tắc ngưỡng riêng.\n"
            "Nguồn: https://open-meteo.com/ · CC BY 4.0. "
            "API miễn phí dùng cho học tập/phi thương mại.")

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self._closing = True
            self.timer.stop()
            self.clock_timer.stop()
            self.hide()
            event.ignore()
        else:
            event.accept()


def main():
    parser = argparse.ArgumentParser(description="Mô phỏng phòng thông minh bằng PyQt5")
    parser.add_argument("--screenshot", type=Path, help="Lưu ảnh cửa sổ sau khi tải thời tiết và AI sẵn sàng rồi thoát")
    args = parser.parse_args()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv[:1])
    app.setFont(QFont("Segoe UI", 10))
    window = SmartRoomWindow()
    if not args.screenshot and app.primaryScreen() is not None:
        available = app.primaryScreen().availableGeometry()
        window.resize(max(window.minimumWidth(), min(1440, available.width() - 40)),
                      max(window.minimumHeight(), min(1000, available.height() - 60)))
    window.show()
    if args.screenshot:
        args.screenshot.parent.mkdir(parents=True, exist_ok=True)
        attempts = {"n": 0}
        def capture():
            attempts["n"] += 1
            if window.weather and not (window.worker and window.worker.isRunning()):
                if not window.grab().save(str(args.screenshot)):
                    print("Không thể lưu ảnh", file=sys.stderr)
                    app.exit(1)
                else:
                    print(args.screenshot)
                    window.close()
            elif attempts["n"] > 160 or (window.worker is None and attempts["n"] > 4):
                print("Không tải được thời tiết/AI", file=sys.stderr)
                window.close()
                app.exit(1)
            else:
                QTimer.singleShot(250, capture)
        QTimer.singleShot(250, capture)
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
