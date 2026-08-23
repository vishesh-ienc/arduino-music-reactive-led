/*
  Arduino UNO R4 Minima - Flowing Wave + Clap Flash
  ==================================================
  - Values 0-254  → smooth lerp (wave breathing)
  - Value 255     → instant set (clap flash), then slow decay
  - Update tick   : every 4ms (~250 Hz)
*/

const int LED_PIN = LED_BUILTIN;

float cur = 0.0;
float tgt = 0.0;
unsigned long lastTick = 0;
String buf = "";

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  Serial.begin(115200);
  while (!Serial && millis() < 1500);
  buf.reserve(8);
}

void loop() {
  // ── Read serial ────────────────────────────────────────────────────────────
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (buf.length() > 0) {
        int val = constrain(buf.toInt(), 0, 255);
        tgt = (float)val;
        if (val == 255) cur = 255.0;   // Clap: instant full brightness
        buf = "";
      }
    } else if (isDigit(c)) {
      buf += c;
    }
  }

  // ── Smooth lerp tick every 4ms ─────────────────────────────────────────────
  unsigned long now = millis();
  if (now - lastTick >= 4) {
    lastTick = now;
    float diff = tgt - cur;
    if (diff > 0.0f) {
      cur += diff * 0.45f;   // Responsive swell
    } else {
      cur += diff * 0.07f;   // Slow silky decay
    }
    analogWrite(LED_PIN, (int)cur);
  }
}
