# Audio Tech - Music Activity Detector (MAD) & Liquid Wave Visualizer

## Overview
This system captures live audio from your laptop microphone and drives the **Arduino UNO R4 Minima** built-in LED (`Pin 13` / `LED_BUILTIN`) with an intelligent **Music Activity Detector (MAD)**:
1. **Zero Noise Floor (100% OFF in Silence)**: Dynamically learns ambient room noise and uses hysteresis to ensure keyboard typing, mouse clicks, fan hum, and room acoustics **never trigger the LED**.
2. **Liquid Wave Breathing**: A 2nd-order sinusoidal follower ensures the LED swells and breathes like **smooth ocean waves** ($12 - 70$) while music is playing.
3. **High-Beam Clap Punch ($255$)**: On handclaps, snares, and sharp drum hits, the LED explodes to **$100\%$ full brightness ($255$)** and smoothly glides back into the wave.

---

## Music Activity Detector (MAD) Architecture

| Audio State | Detection Criteria | LED Behavior |
| :--- | :--- | :--- |
| **No Music / Room Noise** | $\text{RMS} < T_{\text{stop}}$ or unstructured diffuse noise | **Completely OFF ($0$)** |
| **Music Playing** | $\text{RMS} \ge T_{\text{start}}$ with structured bass/mid energy | **Liquid Wave Breathing ($12 - 70$)** |
| **Handclap / Snare** | Sharp mid impulse + high crest factor | **High-Beam Punch ($255$)** |

---

## How to Upload & Run

### Step 1: Upload the Arduino Sketch
1. In your terminal, stop any running Python script with `Ctrl+C`.
2. Open [arduino/serial_receiver/serial_receiver.ino](file:///c:/Users/VISHESH/Desktop/Audio%20tech/arduino/serial_receiver/serial_receiver.ino) in the **Arduino IDE**.
3. Select Board **Arduino UNO R4 Minima** and Port **`COM5`**, then click **Upload**.
4. **IMPORTANT**: Close the Arduino IDE Serial Monitor.

### Step 2: Run the Live System
```bash
python main.py
```

### Live Terminal UI:
```text
[Vol: 0.04] [MUSIC ACTIVE]   [ClapFlux: 0.12] [LED:  58/255 |█████░░░░░░░░░|] [>> CLAP PUNCH <<] [Serial: COM5 (OK)]
```

### What You Will Observe:
- **When music stops**: The LED turns **completely OFF within a fraction of a second** (typing, clicking, and fan noise produce 0 blinks).
- **When music starts**: The LED immediately **starts breathing in smooth sinusoidal waves**.
- **When you clap**: The LED **explodes to 100% full brightness ($255$)** and glides smoothly back into the wave!
