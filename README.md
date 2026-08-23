# Audio Tech - Full-Spectrum Liquid Wave Breathing Music Visualizer

## Overview
This system captures live audio from your laptop microphone across all frequencies and drives the **Arduino UNO R4 Minima** built-in LED (`Pin 13` / `LED_BUILTIN`) with **Full-Spectrum Liquid Wave Breathing & High-Beam Clap Punches**:
1. **Full-Spectrum Musical Flow**: Captures Bass & Sub-Bass ($35 - 280\text{ Hz}$), Chords & Vocals ($300 - 4500\text{ Hz}$), Treble ($4.5 - 16\text{ kHz}$), and RMS volume.
2. **Liquid Sinusoidal Wave Breathing ($15 - 75$)**: A 2nd-order smooth follower ensures the LED swells and breathes organically like **smooth ocean waves** with dynamic Automatic Gain Control (AGC).
3. **High-Beam Clap Punch ($255$)**: On handclaps, snares, and sharp drum hits, the LED explodes to **$100\%$ full brightness ($255$)** and smoothly glides back into the wave.

---

## Technical Architecture

| Feature | Frequency / Logic | Visual Output |
| :--- | :--- | :--- |
| **Bass & Groove** | $35 - 280\text{ Hz}$ | Deep rhythmic breathing swell |
| **Vocals & Chords** | $300 - 4500\text{ Hz}$ | Fluid melodic flow |
| **Liquid Wave Smoother** | Asymmetrical low-pass ($\alpha_{\text{up}} = 0.22, \alpha_{\text{down}} = 0.08$) | $15 - 75$ smooth ambient wave |
| **Clap / Snare Punch** | Sharp mid impulse + high crest factor | **$255$ (100% High Beam)** |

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
[Vol: 0.04] [Bass: 0.08] [ClapFlux: 0.12] [LED:  58/255 |█████░░░░░░░░░|] [>> CLAP PUNCH <<] [Serial: COM5 (OK)]
```

### What You Will Observe:
- **As music plays**: The LED **swells and breathes in silky, fluid waves with the entire musical flow**.
- **When you clap**: The LED **explodes with an instant high-beam punch ($255$)** and smoothly glides back into the wave!
