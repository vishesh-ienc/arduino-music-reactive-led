"""
Auto-Calibrated Music Activity Detector (MAD) & Liquid Wave Visualizer
======================================================================
Captures live audio from microphone, automatically learns your microphone's
ambient noise floor (e.g. Vol ~0.02), keeps the LED 100% OFF during room noise/silence,
generates liquid wave breathing during music, and punches to 100% (255) on claps.
"""

import sys
import time
import sounddevice as sd
from analyzer import RhythmAnalyzer
from arduino_serial import ArduinoSerial

# ==============================================================================
# CONFIGURATION SETTINGS
# ==============================================================================
SAMPLE_RATE = 44100  # Samples per second (Hz)
BLOCK_SIZE = 512    # Fast 512-sample blocks (~11.6ms latency)
CHANNELS = 1        # Mono microphone
AUDIO_DEVICE = None # Default microphone

SERIAL_PORT = None  # None = Auto-detect Arduino (e.g. COM5)
SERIAL_BAUD = 115200# Standard baud rate for UNO R4 Minima
SERIAL_HZ = 40.0    # 40 Hz streaming rate for liquid smooth animation

# Initialize modular pipeline
analyzer = RhythmAnalyzer(sample_rate=SAMPLE_RATE, block_size=BLOCK_SIZE)
arduino = ArduinoSerial(port=SERIAL_PORT, baud_rate=SERIAL_BAUD, send_rate_hz=SERIAL_HZ)


def create_wave_bar(level_0_to_255, bar_length=14):
    """Creates a smooth visual gradient wave bar for terminal output."""
    filled_len = int((level_0_to_255 / 255.0) * bar_length)
    return "█" * filled_len + "░" * (bar_length - filled_len)


def audio_callback(indata, frames, time_info, status):
    """
    Called by sounddevice on every 512-sample audio block.
    Extracts statistical SNR music state and liquid wave brightness, streaming to Arduino.
    """
    if status:
        print(f"\n[Warning] Audio Status: {status}", file=sys.stderr)

    now = time.time()

    # 1. Process audio through auto-calibrated MAD & liquid wave visualizer engine
    metrics = analyzer.process_frame(indata, current_time=now)
    brightness = metrics['brightness']
    is_music_active = metrics['is_music_active']
    is_clap = metrics['is_clap']
    ambient_floor = metrics['ambient_floor']
    rms = metrics['rms']
    clap_flux = metrics['clap_flux']

    # 2. Stream real-time brightness to Arduino (0 - 255)
    arduino.send_value(brightness)

    # Visual status
    if not is_music_active and brightness == 0:
        state_str = "[NO MUSIC (OFF)]"
        wave_bar = "░" * 14
    else:
        state_str = "[MUSIC ACTIVE]  "
        wave_bar = create_wave_bar(brightness, bar_length=14)

    clap_tag = "[>> CLAP PUNCH <<]" if is_clap else "                  "
    serial_status = f"{arduino.port} (OK)" if arduino.connected else "NO SERIAL"

    # Single-line dynamic terminal UI
    line = (
        f"\r[Vol: {rms:4.2f} (Floor: {ambient_floor:4.2f})] "
        f"{state_str} "
        f"[ClapFlux: {clap_flux:4.2f}] "
        f"[LED: {brightness:3d}/255 |{wave_bar}|] "
        f"{clap_tag} "
        f"[Serial: {serial_status}]"
    )
    sys.stdout.write(line)
    sys.stdout.flush()


def main():
    print("=" * 95)
    print("  Auto-Calibrated Music Activity Detector (MAD) & Liquid Wave Visualizer")
    print("=" * 95)
    print(f"Sample Rate      : {SAMPLE_RATE} Hz | Block Size: {BLOCK_SIZE} samples (~11.6ms latency)")
    print(f"Arduino Port     : {arduino.port or 'Disconnected'} @ {SERIAL_BAUD} Baud (Stream: {SERIAL_HZ} Hz)")

    try:
        device_info = sd.query_devices(AUDIO_DEVICE, 'input')
        print(f"Audio Input      : {device_info['name']}")
    except Exception as e:
        print(f"Audio Input      : Default ({e})")

    print("-" * 95)
    print("Statistical SNR Music Activity Detection Architecture:")
    print("  - AUTO-CALIBRATION   : Dynamically tracks your microphone's exact room noise floor")
    print("  - STATISTICAL SNR    : Capped strictly at 100% OFF (0) during room noise / silence")
    print("  - LIQUID WAVE SMOOTH : Breathes smoothly in fluid sinusoidal waves during active music")
    print("  - HIGH-BEAM CLAP     : Explodes to 100% (255) on claps, settling seamlessly back to wave")
    print("-" * 95)
    print("Listening to microphone... Play music or clap to watch the MAD response!")
    print("Press Ctrl+C to stop.")
    print("-" * 95)

    try:
        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            blocksize=BLOCK_SIZE,
            device=AUDIO_DEVICE,
            channels=CHANNELS,
            dtype='float32',
            callback=audio_callback
        ):
            while True:
                time.sleep(0.04)

    except KeyboardInterrupt:
        print("\n\nCapture stopped by user. Closing serial and exiting cleanly.")
    except Exception as e:
        print(f"\n[Error] Could not start audio stream: {e}", file=sys.stderr)
    finally:
        arduino.close()


if __name__ == "__main__":
    main()
