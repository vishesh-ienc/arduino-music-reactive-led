"""
Flowing Wave + Clap Flash Visualizer — main.py
"""

import sys
import time
import sounddevice as sd
from analyzer import RhythmAnalyzer
from arduino_serial import ArduinoSerial

SAMPLE_RATE  = 44100
BLOCK_SIZE   = 512
CHANNELS     = 1
AUDIO_DEVICE = None
SERIAL_PORT  = None
SERIAL_BAUD  = 115200
SERIAL_HZ    = 40.0

analyzer = RhythmAnalyzer(sample_rate=SAMPLE_RATE, block_size=BLOCK_SIZE)
arduino  = ArduinoSerial(port=SERIAL_PORT, baud_rate=SERIAL_BAUD, send_rate_hz=SERIAL_HZ)


def bar(val, length=20):
    f = int((val / 255.0) * length)
    return "█" * f + "░" * (length - f)


def audio_callback(indata, frames, time_info, status):
    if status:
        print(f"\n[Audio] {status}", file=sys.stderr)

    m = analyzer.process_frame(indata, current_time=time.time())
    arduino.send_value(m['brightness'])

    clap_tag = " *** CLAP ***" if m['is_clap'] else "             "
    serial_s = f"{arduino.port} OK" if arduino.connected else "NO SERIAL"

    sys.stdout.write(
        f"\r[Vol:{m['rms']:4.2f}] "
        f"[Wave:{m['wave_level']:2d}] "
        f"[LED:{m['brightness']:3d}/255 |{bar(m['brightness'])}|]"
        f"{clap_tag}  [{serial_s}]"
    )
    sys.stdout.flush()


def main():
    print("=" * 70)
    print("  Flowing Wave + Clap Flash  |  Music → LED")
    print("=" * 70)
    try:
        print(f"Audio : {sd.query_devices(AUDIO_DEVICE, 'input')['name']}")
    except Exception:
        print("Audio : Default mic")
    print(f"Serial: {arduino.port or 'Not connected'} @ {SERIAL_BAUD} baud")
    print("-" * 70)
    print("  WAVE  : LED breathes smoothly with the music energy (20-90)")
    print("  CLAP  : Sharp flash to 255 on every clap/snare, then wave returns")
    print("-" * 70)
    print("Play music. Ctrl+C to stop.\n")

    try:
        with sd.InputStream(
            samplerate=SAMPLE_RATE, blocksize=BLOCK_SIZE,
            device=AUDIO_DEVICE, channels=CHANNELS,
            dtype='float32', callback=audio_callback
        ):
            while True:
                time.sleep(0.04)
    except KeyboardInterrupt:
        print("\n\nStopped.")
    except Exception as e:
        print(f"\n[Error] {e}", file=sys.stderr)
    finally:
        arduino.close()


if __name__ == "__main__":
    main()
