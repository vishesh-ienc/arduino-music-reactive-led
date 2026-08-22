/*
  Arduino UNO R4 Minima - Music Activity Detector & Liquid Wave Visualizer
  ========================================================================
  Drives the built-in LED (Pin 13 / LED_BUILTIN) with:
  1. Strict Silence Gate: 100% OFF (0) when music stops (ambient noise ignored).
  2. Liquid Wave Breathing: Sinusoidal fluid wave during active music.
  3. High-Beam Clap Punch: Instant 255 explosion on claps and snares.
  - 100% Non-Blocking using `millis()`.
*/

const int LED_PIN = LED_BUILTIN; // Built-in LED on Pin 13

float currentBrightness = 0.0;
float targetBrightness = 0.0;
unsigned long lastLerpTime = 0;
String inputBuffer = "";

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);

  Serial.begin(115200);
  while (!Serial && millis() < 1500) {
    ;
  }

  inputBuffer.reserve(16);
}

void loop() {
  unsigned long now = millis();

  // ==========================================================================
  // 1. SERIAL BRIGHTNESS RECEPTION (Non-Blocking)
  // ==========================================================================
  while (Serial.available() > 0) {
    char inChar = (char)Serial.read();

    if (inChar == '\n' || inChar == '\r') {
      if (inputBuffer.length() > 0) {
        inputBuffer.trim();

        if (inputBuffer == "!" || inputBuffer == "C" || inputBuffer == "K") {
          targetBrightness = 255.0;
          currentBrightness = 255.0; // Instant punch
        } else {
          int val = inputBuffer.toInt();
          val = constrain(val, 0, 255);
          targetBrightness = (float)val;
          if (val == 255) {
            currentBrightness = 255.0;
          }
        }

        inputBuffer = "";
      }
    } else {
      if (isDigit(inChar) || inChar == '!' || inChar == 'C' || inChar == 'K') {
        inputBuffer += inChar;
      }
    }
  }

  // ==========================================================================
  // 2. CONTINUOUS LIQUID WAVE LERP (Every 5ms)
  // ==========================================================================
  if (now - lastLerpTime >= 5) {
    lastLerpTime = now;

    if (targetBrightness <= 0.5) {
      // Rapid collapse to absolute zero in silence
      currentBrightness *= 0.70f;
      if (currentBrightness <= 1.0) {
        currentBrightness = 0.0;
        digitalWrite(LED_PIN, LOW);
      } else {
        analogWrite(LED_PIN, (int)currentBrightness);
      }
    } else {
      // Active music: smooth liquid lerp
      float diff = targetBrightness - currentBrightness;
      if (diff > 0.0) {
        currentBrightness += diff * 0.35f; // Fast swell
      } else {
        currentBrightness += diff * 0.10f; // Silky wave decay
      }
      analogWrite(LED_PIN, (int)currentBrightness);
    }
  }
}
