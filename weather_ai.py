"""Open-Meteo + mô hình học máy dự báo nhiệt độ ngoài trời 6 giờ.

Không dùng dữ liệu tương lai để huấn luyện. Dữ liệu Open-Meteo là đầu ra
mô hình khí tượng, không phải số đo cảm biến tại phòng hay trạm địa phương.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import json
import math
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

VN_TZ = timezone(timedelta(hours=7))
CITIES = {
    "TP. Hồ Chí Minh": (10.8231, 106.6297, 29.5),
    "Hà Nội": (21.0285, 105.8542, 23.0),
    "Đà Nẵng": (16.0544, 108.2022, 26.5),
    "Cần Thơ": (10.0452, 105.7469, 28.5),
    "Đà Lạt": (11.9404, 108.4583, 19.0),
}


def vn_now():
    return datetime.now(VN_TZ).replace(tzinfo=None)


def condition(code):
    if code == 0:
        return "Trời quang"
    if code in (1, 2, 3):
        return "Có mây"
    if code in (45, 48):
        return "Sương mù"
    if code in (51, 53, 55, 56, 57):
        return "Mưa phùn"
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "Có mưa"
    if code in (71, 73, 75, 77, 85, 86):
        return "Có tuyết"
    if code in (95, 96, 99):
        return "Dông"
    return "Chưa rõ"


@dataclass
class Weather:
    city: str
    demo: bool
    current_temp: float
    humidity: float
    wind: float
    code: int
    observed_at: datetime
    times: list
    temperatures: list
    future_times: list
    api_forecast: list
    rain: list
    ai_forecast: list = field(default_factory=list)
    mae: float = 0.0
    baseline_mae: float = 0.0
    samples: int = 0
    test_samples: int = 0
    training_end: datetime = None


def make_demo(city, now=None):
    """Dữ liệu tổng hợp có seed cố định; luôn được đánh dấu DEMO."""
    now = now or vn_now()
    end = now.replace(minute=0, second=0, microsecond=0)
    rng = np.random.default_rng(2026 + list(CITIES).index(city))
    mean = CITIES[city][2]
    times = [end - timedelta(hours=45 * 24 - 1 - i) for i in range(45 * 24)]
    all_times = times + [end + timedelta(hours=i) for i in range(1, 7)]
    values = []
    previous = 0.0
    for i, stamp in enumerate(all_times):
        previous = 0.78 * previous + rng.normal(0, 0.13)
        values.append(mean + 3.1 * math.sin(2 * math.pi * (stamp.hour - 8) / 24)
                      + 0.7 * math.sin(i / 95) + previous)
    return Weather(city, True, values[len(times)-1], 64, 9.5, 2, now,
                   times, values[:len(times)], all_times[-6:], values[-6:],
                   [20, 25, 30, 30, 25, 20])


def parse_weather(payload, city):
    if payload.get("error"):
        raise ValueError(payload.get("reason", "API báo lỗi"))
    current = payload["current"]
    current_time = datetime.fromisoformat(current["time"])
    base_hour = current_time.replace(minute=0, second=0, microsecond=0)
    hourly = payload["hourly"]
    times, temps, mapping = [], [], {}
    raw_times = hourly["time"]
    raw_temps = hourly["temperature_2m"]
    if len(raw_times) != len(raw_temps):
        raise ValueError("Dữ liệu thời tiết không đồng bộ")
    for i, (stamp, temp) in enumerate(zip(raw_times, raw_temps)):
        dt = datetime.fromisoformat(stamp)
        if temp is None or not math.isfinite(float(temp)):
            continue
        mapping[dt] = (float(temp), i)
        if dt <= base_hour:
            # Chỉ giữ đoạn dữ liệu liên tục gần hiện tại nhất.
            if times and dt - times[-1] != timedelta(hours=1):
                times, temps = [], []
            times.append(dt)
            temps.append(float(temp))
    if not times or times[-1] != base_hour or len(times) < 24 * 8:
        raise ValueError("Chưa đủ ít nhất 8 ngày dữ liệu liên tục để huấn luyện AI")
    future_times = [base_hour + timedelta(hours=i) for i in range(1, 7)]
    if any(t not in mapping for t in future_times):
        raise ValueError("API thiếu dự báo 6 giờ tiếp theo")
    rain = hourly.get("precipitation_probability", [])
    probabilities = []
    for stamp in future_times:
        idx = mapping[stamp][1]
        probability = rain[idx] if idx < len(rain) else None
        probabilities.append(None if probability is None else float(probability))
    return Weather(city, False, float(current["temperature_2m"]),
                   float(current["relative_humidity_2m"]), float(current["wind_speed_10m"]),
                   int(current["weather_code"]), current_time, times, temps, future_times,
                   [mapping[t][0] for t in future_times], probabilities)


def fetch_weather(city):
    latitude, longitude, _ = CITIES[city]
    params = {
        "latitude": latitude, "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
        "hourly": "temperature_2m,precipitation_probability",
        "past_days": 45, "forecast_days": 2, "timezone": "Asia/Ho_Chi_Minh",
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urlencode(params)
    request = Request(url, headers={"User-Agent": "SmartRoom-PyQt5-Education/1.0"})
    with urlopen(request, timeout=20) as response:
        payload = json.load(response)
    return parse_weather(payload, city)


def features(history, target_time):
    history = np.asarray(history[-24:], dtype=float)
    if len(history) != 24 or not np.isfinite(history).all():
        raise ValueError("Đặc trưng AI cần 24 nhiệt độ hợp lệ gần nhất")
    return np.r_[history[::-1], history[-6:].mean(), history[-6:].std(),
                 history[-1] - history[-2],
                 math.sin(2 * math.pi * target_time.hour / 24),
                 math.cos(2 * math.pi * target_time.hour / 24)]


def train_and_predict(weather):
    """Dự báo trực tiếp nhiều đầu ra: 6 giờ, không lặp dự đoán giả làm dữ liệu."""
    values = np.asarray(weather.temperatures, dtype=float)
    if len(values) < 24 * 8 or not np.isfinite(values).all():
        raise ValueError("Thiếu dữ liệu AI hợp lệ")
    indices = list(range(24, len(values) - 5))
    x = np.array([features(values[:i], weather.times[i]) for i in indices])
    y = np.array([values[i:i+6] for i in indices])
    split = int(len(x) * 0.8)
    # Bỏ 5 mẫu giữa tập train/test: nhãn 6h của train không chạm tập test.
    model = RandomForestRegressor(n_estimators=90, max_depth=14,
                                  min_samples_leaf=3, random_state=42, n_jobs=1)
    model.fit(x[:split-5], y[:split-5])
    weather.mae = float(mean_absolute_error(y[split:], model.predict(x[split:])))
    baseline = np.array([[values[i-1]] * 6 for i in indices[split:]])
    weather.baseline_mae = float(mean_absolute_error(y[split:], baseline))
    model.fit(x, y)
    target_time = weather.future_times[0]
    weather.ai_forecast = model.predict([features(values, target_time)])[0].tolist()
    weather.samples, weather.test_samples = len(x), len(x) - split
    weather.training_end = weather.times[-1]
    return weather
