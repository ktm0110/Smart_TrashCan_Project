#include <Wire.h>

#include <LiquidCrystal_I2C.h>
LiquidCrystal_I2C lcd(0x27, 16, 2);

// 0.96" SSD1306 OLED
// #include <Adafruit_SSD1306.h>
// #define SCREEN_WIDTH 128
// #define SCREEN_HEIGHT 64
// Adafruit_SSD1306 lcd(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);

const int trigPin = 13;
const int echoPin = 12;
const int buzzerPin = A1;
const int irPin = A3;

const int IR_THRESHOLD = 400;
bool buzzer_on = false;

String line1 = "Smart Bin";
String line2 = "Ready";

void updateDisplay() {
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print(line1);
  lcd.setCursor(0, 1);
  lcd.print(line2);

  // OLED
  // lcd.clearDisplay();
  // lcd.setTextSize(2);
  // lcd.setCursor(0,10);
  // lcd.println(line1);
  // lcd.setCursor(0,40);
  // lcd.println(line2);
  // lcd.display();
}

void playFullMelody() {
  // 도-미-솔 (부드러운 알림음)
  tone(buzzerPin, 1047);  // C6
  delay(120);
  tone(buzzerPin, 1319);  // E6
  delay(120);
  tone(buzzerPin, 1568);  // G6
  delay(200);
  noTone(buzzerPin);
}


void setup() {
  Serial.begin(115200);
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);

  lcd.init();
  lcd.backlight();
  // OLED 사용 시 lcd.begin(SSD1306_SWITCHCAPVCC, 0x3C);   // 또는 0x3D

  updateDisplay();
  delay(1000);
}

void loop() {
  // === 초음파 거리 측정 ===
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
//  long duration = pulseIn(echoPin, HIGH);  // 타임아웃 30ms
//  int distance = duration * 0.034 / 2;
  long duration = pulseIn(echoPin, HIGH, 60000);  // 60ms(최대 10m)
  int distance;

  if (duration == 0) {
      distance = 999;   // 실패값
  }
  else {
      distance = duration * 0.034 / 2;
  }
  // === IR 센서 (라인트레이서 센서) ===
  int ir_analog = analogRead(irPin);
  int ir_state = (ir_analog < IR_THRESHOLD) ? 1 : 0;   // 쓰레기 있으면 1

  // === 시리얼로 계속 전송 (Python이 기존 방식 그대로 읽게) ===
  Serial.print("IR:");
  Serial.print(ir_state);
  Serial.print(",DIST:");
  Serial.print(distance);
  Serial.println();

  // === 부저 제어 ===
  static unsigned long lastBuzzerTime = 0;
  unsigned long now = millis();

  if (buzzer_on && now - lastBuzzerTime > 1200) {
    playFullMelody();
    lastBuzzerTime = now;
  }


  // === PC에서 명령 수신 ===
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd.startsWith("DISPLAY:")) {
      String msg = cmd.substring(8);
      line1 = "Trash:";
      line2 = msg;
      if (msg.length() > 11) line2 = msg.substring(0, 11);
      updateDisplay();
    }
    else if (cmd.startsWith("FULL:")) {
      String bin = cmd.substring(5);
      line1 = bin + " FULL!";
      line2 = "Empty Please";
      buzzer_on = true;
      updateDisplay();
    }
    else if (cmd == "BUZZER:ON") {
      buzzer_on = true;
    }
    else if (cmd == "BUZZER:OFF") {
      buzzer_on = false;
    }
    else if (cmd == "DISPLAY:READY") {
      line1 = "Smart Bin";
      line2 = "Ready";
      buzzer_on = false;
      updateDisplay();
    }
  }

  delay(150);
}
