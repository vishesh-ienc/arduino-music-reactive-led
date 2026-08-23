/*
  Arduino UNO R4 Minima - Full-Spectrum Liquid Wave Visualizer
  ============================================================
  Drives the built-in LED (Pin 13 / LED_BUILTIN) with:
  1. Liquid Wave Breathing (15 - 75): Sinusoidal fluid wave following music volume & bass groove.
  2. High-Beam Clap Punch (255)     : Instant strike on claps and snares with silky wave decay.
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
          currentBrightness = 255.0; // Instant strike
        } else {
          int val = inputBuffer.toInt();
          val = constrain(val, 0, 255);
          targetBrightness = (float)val;
          if (val == 255) {
            currentBrightness = 255.0; // Instant punch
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

    float diff = targetBrightness - currentBrightness;

    if (diff > 0.0) {
      currentBrightness += diff * 0.35f; // Fast, responsive swell
    } else {
      currentBrightness += diff * 0.10f; // Silky wave decay
    }

    analogWrite(LED_PIN, (int)currentBrightness);
  }
}
