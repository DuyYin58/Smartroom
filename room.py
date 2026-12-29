"""Mô phỏng phòng; tách khỏi giao diện để sau này thay bằng ESP32/MQTT."""
from dataclasses import dataclass
import random


@dataclass
class Room:
    temperature: float = 28.6
    humidity: float = 62.0
    outdoor: float = 31.2
    light: bool = True
    brightness: int = 80
    ac: bool = False
    setpoint: int = 26
    fan: bool = True
    fan_speed: int = 1
    automatic: bool = False
    cooling: bool = False
    energy_wh: float = 0.0

    def auto_control(self):
        """Hai ngưỡng khác nhau tránh bật/tắt liên tục gần ngưỡng."""
        before = (self.ac, self.fan)
        if self.automatic:
            if self.temperature >= 29:
                self.ac = True
            elif self.temperature <= 27:
                self.ac = False
            if self.temperature >= 27:
                self.fan = True
            elif self.temperature <= 26:
                self.fan = False
        self.update_thermostat()
        return before != (self.ac, self.fan)

    def update_thermostat(self):
        if not self.ac:
            self.cooling = False
        elif self.temperature >= self.setpoint + 0.4:
            self.cooling = True
        elif self.temperature <= self.setpoint - 0.3:
            self.cooling = False

    @property
    def power_w(self):
        # Công suất định mức giả định, không phải số đo từ công tơ.
        return ((12 * self.brightness / 100 if self.light else 0)
                + (850 if self.ac and self.cooling else 20 if self.ac else 0)
                + (15 + 10 * self.fan_speed if self.fan else 0))

    def tick(self, seconds=2.0, noise=True):
        self.auto_control()
        # Quạt chỉ tăng trao đổi khí; không tự làm lạnh xuống dưới môi trường.
        exchange = (self.outdoor - self.temperature) * (0.0008 + 0.0002 * self.fan_speed * self.fan)
        cooling = 0.035 if self.cooling else 0.0
        jitter = random.uniform(-0.015, 0.015) if noise else 0.0
        self.temperature = max(10, min(45, self.temperature + seconds * (exchange - cooling) + jitter))
        self.humidity = max(25, min(85, self.humidity + (-0.02 if self.cooling else 0.005) * seconds))
        self.energy_wh += self.power_w * seconds / 3600
        self.auto_control()

    def scene(self, name):
        self.automatic = False
        if name == "home":
            self.light, self.ac, self.fan = True, True, True
            self.brightness, self.setpoint, self.fan_speed = 80, 26, 1
        elif name == "sleep":
            self.light, self.ac, self.fan = False, True, True
            self.setpoint, self.fan_speed = 27, 1
        elif name == "away":
            self.light = self.ac = self.fan = self.cooling = False
        else:
            raise ValueError("Kịch bản không hợp lệ")
        self.update_thermostat()
