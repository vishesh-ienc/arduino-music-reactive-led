# Audio Tech - Liquid Wave Breathing Music Visualizer (Zero Silence + Clap Punch)

## Overview
This system captures live audio from your microphone and drives the **Arduino UNO R4 Minima** built-in LED (`Pin 13` / `LED_BUILTIN`) with **liquid wave breathing** and **zero baseline activity during silence**:
1. **Silence Gate**: When no music is playing, the LED stays **completely OFF ($0\%$)** with zero background ticking or baseline blinking.
2. **Liquid Wave Breathing**: A 2nd-order sinusoidal follower ensures the LED swells and breathes like **smooth ocean waves** without any jitter or stepping.
3. **High-Beam Clap Punch ($255$)**: On handclaps, snares, and sharp drum hits, the LED explodes to **$100\%$ full brightness ($255$)** and smoothly glides back into the wave.

---

## Technical Architecture

| State | Visual Behavior | Range |
| :--- | :--- | :--- |
| **Silence / No Music** | **Completely OFF ($0$)** | $0\%$ |
| **Music Playing** | Liquid sinusoidal breathing wave | $12 - 70$ |
| **Clap / Snare Hit** | Instant High-Beam Punch | **$255$ (100%)** |
| **Decay** | Asymmetrical low-pass lerp ($\alpha_{\text{down}} = 0.10$) | Smooth release |

---

## How to Upload & Run

### Step 1: Upload the Updated Arduino Sketch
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
[Vol: 0.04] [WAVE BREATHING] [ClapFlux: 0.12] [LED:  58/255 |█████░░░░░░░░░|] [>> CLAP PUNCH <<] [Serial: COM5 (OK)]
```

### What You Will Observe:
- **When music stops**: The LED goes **completely dark ($0\%$)** with zero blinking.
- **When music plays**: The LED **swells and breathes like silky ocean waves**.
- **When you clap**: The LED **explodes to 100% full brightness ($255$)** and glides smoothly back into the wave!
