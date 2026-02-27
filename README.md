# 🌤️ ESP32 BMP280 Weather Station

یک ایستگاه آب‌وهوای هوشمند با ESP32 و سنسور BMP280 که داده‌های محیطی را از طریق WiFi به یک نرم‌افزار گرافیکی PyQt6 ارسال می‌کند.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Arduino](https://img.shields.io/badge/Arduino-ESP32-teal?logo=arduino)
![PyQt6](https://img.shields.io/badge/PyQt-6-green?logo=qt)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 📸 تصویر پروژه

> نرم‌افزار PyQt6 با نمودارهای زنده دما، فشار، ارتفاع و شاخص گرمایی

---

## ✨ ویژگی‌ها

- 🌡️ **دما** — اندازه‌گیری مستقیم از سنسور BMP280
- 🌀 **فشار هوا** — بر حسب hPa
- 🏔️ **ارتفاع** — محاسبه شده از روی فشار هوا
- 🔥 **شاخص گرمایی** — احساس واقعی دما
- 📊 **نمودار زنده** — ۴ نمودار real-time
- 📈 **آمار** — کمینه، بیشینه، میانگین هر پارامتر
- 🔔 **هشدار** — آستانه قابل تنظیم برای دما و فشار
- 💾 **ذخیره CSV** — خروجی برای آنالیز در اکسل
- 📶 **RSSI** — نمایش قدرت سیگنال WiFi
- 🌐 **WiFi TCP** — ارتباط بی‌سیم ESP32 به لپ‌تاپ

---

## 🛒 وسایل مورد نیاز

| وسیله | تعداد |
|-------|-------|
| ESP32 DevKit V1 | ۱ عدد |
| ماژول BMP280 (HW-611) | ۱ عدد |
| سیم جامپر Female to Female | ۴ عدد |
| کابل Micro USB | ۱ عدد |

---

## 🔌 سیم‌کشی

| BMP280 | ESP32 |
|--------|-------|
| VCC | 3.3V |
| GND | GND |
| SCL | GPIO 22 |
| SDA | GPIO 21 |

> ⚠️ **مهم:** حتماً به **3.3V** وصل کنید، نه 5V!

---

## 📁 ساختار پروژه

```
ESP32-BMP280-WeatherStation/
│
├── arduino/
│   ├── esp32_bmp280_server/
│   │   └── esp32_bmp280_server.ino   # کد اصلی ESP32
│   └── i2c_scanner/
│       └── i2c_scanner.ino           # ابزار پیدا کردن آدرس I2C
│
├── python/
│   └── weather_station.py            # نرم‌افزار PyQt6
│
└── README.md
```

---

## 🚀 راه‌اندازی

### ۱. ESP32

**نصب کتابخانه‌ها در Arduino IDE:**
- `Adafruit BMP280 Library`
- `Adafruit Unified Sensor`

**تنظیم WiFi در کد:**
```cpp
const char* ssid     = "نام_وای_فای";
const char* password = "پسورد_وای_فای";
```

**آپلود و دریافت IP:**

بعد از آپلود، Serial Monitor را با baud **115200** باز کنید:
```
✅ متصل شد!
📡 آدرس IP: 192.168.X.XX
سرور آماده است...
```

---

### ۲. نرم‌افزار Python

**نصب dependencies:**
```bash
pip install PyQt6 pyqtgraph
```

**اجرا:**
```bash
cd python
python weather_station.py
```

**اتصال:**
1. آدرس IP را در فیلد مربوطه وارد کنید
2. روی دکمه **🔌 اتصال** کلیک کنید
3. داده‌ها شروع به نمایش می‌کنند!

---

## ⚙️ نحوه کار

```
BMP280 ──► ESP32 ──► WiFi TCP ──► PyQt6
 سنسور      برد      بی‌سیم      نرم‌افزار
```

ESP32 هر **۱ ثانیه** داده‌ها را به صورت JSON ارسال می‌کند:

```json
{
  "temperature": 24.53,
  "pressure": 1013.25,
  "altitude": 312.40,
  "heat_index": 23.91,
  "rssi": -50
}
```

---

## 🔧 عیب‌یابی

| مشکل | راه‌حل |
|------|--------|
| BMP280 پیدا نشد | کد `i2c_scanner.ino` را آپلود کنید تا آدرس I2C پیدا شود |
| وصل نمی‌شود | ESP32 و لپ‌تاپ باید به یک شبکه وصل باشند |
| نمودار نشان نمی‌دهد | `pip install pyqtgraph` را اجرا کنید |

---

## 📦 Dependencies

### Arduino
- [Adafruit BMP280](https://github.com/adafruit/Adafruit_BMP280_Library)
- [Adafruit Unified Sensor](https://github.com/adafruit/Adafruit_Sensor)

### Python
- [PyQt6](https://pypi.org/project/PyQt6/)
- [pyqtgraph](https://pypi.org/project/pyqtgraph/)

---

## 📄 License

MIT License — آزاد برای استفاده و تغییر
