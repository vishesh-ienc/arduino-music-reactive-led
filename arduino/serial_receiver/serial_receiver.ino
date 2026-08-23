/*
  Arduino UNO R4 Minima - Beat-Locked Liquid Wave Visualizer
  ===========================================================
  Drives LED (Pin 13 / LED_BUILTIN) with:
  1. INSTANT BEAT/CLAP ATTACK : Fast lerp (0.6) upward so 255 hits in ~10ms
  2. SMOOTH WAVE DECAY        : Slow lerp (0.08) downward for liquid feel
  3. 100% Non-Blocking        : Uses millis() only, no delay()
*/

const int LED_PIN = LED_BUILTIN;

float currentBrightness = 0.0;
float targetBrightness = 0.0;
unsigned long lastLerpTime = 0;
String inputBuffer = "";

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  Serial.begin(115200);
  while (!Serial && millis() < 1500);
  inputBuffer.reserve(16);
}

void loop() {
  unsigned long now = millis();

  // ── 1. SERIAL INPUT (non-blocking) ──────────────────────────────────────
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (inputBuffer.length() > 0) {
        inputBuffer.trim();
        int val = constrain(inputBuffer.toInt(), 0, 255);
        targetBrightness = (float)val;
        // Hard-set current on instant punch so it's visible immediately
        if (val >= 200) {
          currentBrightness = (float)val;
        }
        inputBuffer = "";
      }
    } else if (isDigit(c)) {
      inputBuffer += c;
    }
  }

  // ── 2. LIQUID LERP (every 4ms = ~250 Hz update rate) ───────────────────
  if (now - lastLerpTime >= 4) {
    lastLerpTime = now;
    float diff = targetBrightness - currentBrightness;
    if (diff > 0.0f) {
      currentBrightness += diff * 0.55f;   // Fast attack (beat/clap punch visible in ~2 ticks)
    } else {
      currentBrightness += diff * 0.08f;   // Slow, silky wave decay
    }
    analogWrite(LED_PIN, (int)currentBrightness);
  }
}
