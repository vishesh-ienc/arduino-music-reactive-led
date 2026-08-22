# Audio Tech - Auto-Calibrated Music Activity Detector & Liquid Wave Visualizer

## Overview
This system captures live audio from your laptop microphone and drives the **Arduino UNO R4 Minima** built-in LED (`Pin 13` / `LED_BUILTIN`) with **Dynamic Ambient Noise Auto-Calibration & Statistical SNR Music Gating**:
1. **Dynamic Noise Auto-Calibration**: Automatically measures your microphone's exact room noise floor (learning when your laptop mic sits around `Vol: 0.02`) and tracks noise variance ($\sigma$).
2. **Statistical SNR Gate**: Requires real music to be significantly above the room baseline ($\text{Signal} > \text{Floor} \times 1.8 + 2.5\sigma$). Laptop fan hum, typing, mouse clicks, and room acoustics are **strictly locked to 0% (100% OFF)**.
3. **Liquid Wave Breathing**: A 2nd-order sinusoidal follower ensures the LED swells and breathes like **smooth ocean waves** ($12 - 70$) during active music.
4. **High-Beam Clap Punch ($255$)**: On handclaps and snares, the LED explodes to **$100\%$ full brightness ($255$)** and smoothly glides back into the wave.

---

## Statistical SNR Architecture

| Audio State | Detection Math | LED Behavior |
| :--- | :--- | :--- |
| **Room Noise / Silence** | $\text{RMS} < \text{Floor} \times 1.30 + \sigma$ | **100% OFF ($0$)** |
| **Music Active** | $\text{RMS} \ge \text{Floor} \times 1.80 + 2.5\sigma$ with structured bass/mid energy | **Liquid Wave Breathing ($12 - 70$)** |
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
[Vol: 0.02 (Floor: 0.02)] [NO MUSIC (OFF)]   [ClapFlux: 0.06] [LED:   0/255 |░░░░░░░░░░░░░░|] [Serial: COM5 (OK)]
[Vol: 0.05 (Floor: 0.02)] [MUSIC ACTIVE]     [ClapFlux: 0.12] [LED:  58/255 |█████░░░░░░░░░|] [>> CLAP PUNCH <<]
```

### What You Will Observe:
- **When no music plays**: The LED is **$100\%$ OFF (pure black)** (the terminal shows `[NO MUSIC (OFF)]`).
- **When music starts**: The LED immediately **starts breathing in smooth sinusoidal waves**.
- **When you clap**: The LED **explodes to 100% full brightness ($255$)** and glides smoothly back into the wave!
