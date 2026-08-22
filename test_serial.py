"""
High-Beam Punch Diagnostic Test
===============================
Tests sending high-beam strikes to the Arduino over USB Serial at 115200 baud
to visually verify:
1. LED starts at 0% (pure dark).
2. Strikes to 100% High Beam (255) immediately on trigger.
3. Snaps sharply back to pure dark within ~35ms.
"""

import time
import serial.tools.list_ports
from arduino_serial import ArduinoSerial, find_arduino_port


def main():
    print("=" * 75)
    print("  ARDUINO HIGH-BEAM PUNCH DIAGNOSTIC TEST")
    print("=" * 75)

    detected_port = find_arduino_port()
    if not detected_port:
        ports = list(serial.tools.list_ports.comports())
        if ports:
            detected_port = ports[0].device

    print(f"Target Arduino Port: {detected_port or 'Not detected'}")
    if not detected_port:
        print("\n[Error] No COM port found. Please connect Arduino UNO R4 Minima.")
        return

    arduino = ArduinoSerial(port=detected_port, baud_rate=115200)
    if not arduino.connected:
        print(f"\n[Test Failed] Could not open {detected_port}.")
        print("  (Tip: Ensure Arduino IDE Serial Monitor is closed.)")
        return

    print("\n1. Testing individual high-beam punches (4 strikes, 0.7s spacing)...")
    print("   Watch Pin 13 LED: It strikes with high-beam intensity and snaps back to black!")
    for i in range(4):
        arduino.send_value("!", force=True)
        print(f"  -> High-Beam Strike #{i+1}")
        time.sleep(0.7)

    print("\n2. Testing dynamic drum groove (Kick -> Clap -> Kick -> Clap)...")
    for hit_type in ["KICK", "CLAP", "KICK", "CLAP", "KICK", "CLAP"]:
        arduino.send_value("!", force=True)
        print(f"  -> High-Beam Punch: {hit_type}")
        time.sleep(0.35)

    time.sleep(0.5)
    print("\n" + "=" * 75)
    print("  HIGH-BEAM PUNCH TEST COMPLETED SUCCESSFULLY")
    print("=" * 75)
    arduino.close()


if __name__ == "__main__":
    main()
