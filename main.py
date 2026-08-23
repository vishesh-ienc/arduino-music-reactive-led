"""
Beat-Locked LED Visualizer - Rhythm-Sync + Clap Punch
======================================================
Live microphone → Beat onset detector → Arduino LED

Terminal shows:
  [Vol] [Bass] [KickFlux] [LED: 255/255 |████████████|] [>> BEAT <<] [>> CLAP <<]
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


def wave_bar(val, length=16):
    filled = int((val / 255.0) * length)
    return "█" * filled + "░" * (length - filled)


def audio_callback(indata, frames, time_info, status):
    if status:
        print(f"\n[Audio] {status}", file=sys.stderr)

    now = time.time()
    m = analyzer.process_frame(indata, current_time=now)

    arduino.send_value(m['brightness'])

    beat_tag = "[>> BEAT  <<]" if m['is_beat'] else "             "
    clap_tag = "[>> CLAP  <<]" if m['is_clap'] else "             "
    serial_s = f"{arduino.port} OK" if arduino.connected else "NO SERIAL"

    line = (
        f"\r[Vol:{m['rms']:4.2f}] "
        f"[Bass:{m['bass_energy']:4.2f}] "
        f"[Kick:{m['kick_flux']:4.2f}] "
        f"[LED:{m['brightness']:3d}/255 |{wave_bar(m['brightness'])}|] "
        f"{beat_tag} {clap_tag} "
        f"[{serial_s}]"
    )
    sys.stdout.write(line)
    sys.stdout.flush()


def main():
    print("=" * 90)
    print("  Beat-Locked LED Visualizer  |  Kick Pulse + Smooth Wave + Clap Punch")
    print("=" * 90)
    try:
        di = sd.query_devices(AUDIO_DEVICE, 'input')
        print(f"Audio : {di['name']}")
    except Exception as e:
        print(f"Audio : Default ({e})")
    print(f"Serial: {arduino.port or 'Not connected'} @ {SERIAL_BAUD} baud")
    print("-" * 90)
    print("  WAVE (20-80): Full-spectrum breathing that follows the song")
    print("  BEAT (200+) : Kick drum / bass hit  →  sharp swell on every beat")
    print("  CLAP (255)  : Snare / handclap      →  instant max brightness")
    print("-" * 90)
    print("Play music and watch the LED pulse to the beat. Ctrl+C to stop.\n")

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
        print("\n\nStopped. Closing serial...")
    except Exception as e:
        print(f"\n[Error] {e}", file=sys.stderr)
    finally:
        arduino.close()


if __name__ == "__main__":
    main()
