/*
  اسکنر I2C - پیدا کردن آدرس BMP280
  این کد را آپلود کن و Serial Monitor را باز کن
*/

#include <Wire.h>

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);
  delay(1000);
  
  Serial.println("=== اسکن I2C شروع شد ===");
  
  int deviceCount = 0;
  
  for (byte address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    byte error = Wire.endTransmission();
    
    if (error == 0) {
      Serial.print("✅ دستگاه پیدا شد! آدرس: 0x");
      if (address < 16) Serial.print("0");
      Serial.println(address, HEX);
      deviceCount++;
    }
  }
  
  if (deviceCount == 0) {
    Serial.println("❌ هیچ دستگاهی پیدا نشد! سیم‌کشی را چک کن.");
  } else {
    Serial.print("تعداد دستگاه‌های پیدا شده: ");
    Serial.println(deviceCount);
  }
  
  Serial.println("=== اسکن تموم شد ===");
}

void loop() {
  // هر 3 ثانیه دوباره اسکن کن
  delay(3000);
  
  Serial.println("\n--- اسکن مجدد ---");
  for (byte address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    byte error = Wire.endTransmission();
    if (error == 0) {
      Serial.print("✅ آدرس: 0x");
      if (address < 16) Serial.print("0");
      Serial.println(address, HEX);
    }
  }
}
