/*
  ESP32 + BMP280 - TCP Socket Server
  
  سیم‌کشی BMP280:
  VCC  -> 3.3V
  GND  -> GND
  SCL  -> GPIO 22
  SDA  -> GPIO 21
*/

#include <Wire.h>
#include <Adafruit_BMP280.h>
#include <WiFi.h>

// ========== اینجا را عوض کن ==========
const char* ssid     = "نام_وای_فای";
const char* password = "پسورد_وای_فای";
// ======================================

const int PORT = 8888;

Adafruit_BMP280 bmp;
WiFiServer server(PORT);
WiFiClient client;

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);

  // راه‌اندازی BMP280
  if (!bmp.begin(0x76)) {
    if (!bmp.begin(0x77)) {
      Serial.println("BMP280 پیدا نشد!");
      while (1) delay(1000);
    }
  }
  Serial.println("BMP280 OK");

  // تنظیم دقت
  bmp.setSampling(
    Adafruit_BMP280::MODE_NORMAL,
    Adafruit_BMP280::SAMPLING_X2,
    Adafruit_BMP280::SAMPLING_X16,
    Adafruit_BMP280::FILTER_X16,
    Adafruit_BMP280::STANDBY_MS_500
  );

  // اتصال به وای‌فای
  Serial.print("در حال اتصال به وای‌فای");
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\n✅ متصل شد!");
  Serial.print("📡 آدرس IP: ");
  Serial.println(WiFi.localIP());
  Serial.println("این IP را در نرم‌افزار PyQt6 وارد کن");

  server.begin();
  Serial.println("سرور آماده است...");
}

void loop() {
  // قبول کلاینت جدید
  if (!client || !client.connected()) {
    client = server.available();
    if (client) {
      Serial.println("کلاینت متصل شد!");
    }
  }

  // ارسال داده
  if (client && client.connected()) {
    float temperature = bmp.readTemperature();
    float pressure    = bmp.readPressure() / 100.0F;
    float altitude    = bmp.readAltitude(1013.25);
    float heatIndex   = temperature + 0.33 * (pressure / 100.0) - 4.0;

    // ساخت JSON و ارسال
    String json = "{";
    json += "\"temperature\":" + String(temperature, 2) + ",";
    json += "\"pressure\":"    + String(pressure, 2)    + ",";
    json += "\"altitude\":"    + String(altitude, 2)    + ",";
    json += "\"heat_index\":"  + String(heatIndex, 2)   + ",";
    json += "\"rssi\":"        + String(WiFi.RSSI());
    json += "}\n";

    client.print(json);

    Serial.print("دما: ");    Serial.print(temperature); Serial.print("C  |  ");
    Serial.print("فشار: ");   Serial.print(pressure);    Serial.print("hPa  |  ");
    Serial.print("ارتفاع: "); Serial.print(altitude);    Serial.println("m");
  }

  delay(1000);
}
