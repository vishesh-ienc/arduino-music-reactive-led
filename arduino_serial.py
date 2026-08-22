"""
Arduino USB Serial Communication Layer - Milestone 4
===================================================
This module provides the `ArduinoSerial` class for sending numerical data
from Python to an Arduino UNO R4 Minima over USB serial.

Features:
---------
1. Automatic COM Port Detection:
   Scans available ports for Arduino devices (USB VID 0x2341 for Arduino)
   or connects to a user-specified port (e.g. 'COM5').
2. Rate-Limited Transmission:
   Throttles outgoing data packets (e.g., 20 Hz / every 50ms) so the Arduino's
   serial buffer is never overwhelmed.
3. Robust Error Handling:
   If the Arduino is unplugged or the port is busy (e.g. Serial Monitor open),
   the module logs a warning and fails gracefully without crashing the audio loop.
4. Non-Blocking Feedback:
   Can read incoming response/echo messages (e.g. "ACK: 120") from the Arduino.
"""

import time
import serial
import serial.tools.list_ports


def find_arduino_port():
    """
    Scans system COM ports and returns the port name of a connected Arduino.
    Arduino boards typically have Vendor ID (VID) 0x2341.
    """
    for port in serial.tools.list_ports.comports():
        # Check USB VID/PID (0x2341 is official Arduino VID)
        if port.vid == 0x2341:
            return port.device
        # Also check description for 'Arduino' or 'USB Serial Device'
        if port.description and "Arduino" in port.description:
            return port.device
    return None


class ArduinoSerial:
    """
    Manages USB Serial connection and throttled transmission to Arduino.
    """

    def __init__(self, port=None, baud_rate=115200, send_rate_hz=20.0):
        """
        Parameters:
        - port: COM port string (e.g. 'COM5'). If None, attempts auto-detection.
        - baud_rate: Communication speed in bps (default 115200).
        - send_rate_hz: Maximum packet send rate per second (default 20 Hz = 50ms interval).
        """
        self.port = port
        self.baud_rate = baud_rate
        self.min_send_interval_sec = 1.0 / send_rate_hz
        self.last_send_time = 0.0

        self.ser = None
        self.connected = False
        self.last_error = None
        self.last_ack = ""

        self.connect()

    def connect(self):
        """Attempts to open the serial port."""
        if self.port is None:
            self.port = find_arduino_port()

        if self.port is None:
            self.connected = False
            self.last_error = "No Arduino found on any COM port."
            print(f"[Serial Warning] {self.last_error}")
            return False

        try:
            print(f"[Serial] Connecting to Arduino on {self.port} at {self.baud_rate} baud...")
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                timeout=0.05,        # 50ms read timeout
                write_timeout=0.05    # 50ms write timeout
            )
            # Short pause to allow serial interface on Arduino to stabilize
            time.sleep(0.5)
            self.connected = True
            self.last_error = None
            print(f"[Serial] Connected successfully to {self.port}!")
            return True
        except serial.SerialException as e:
            self.connected = False
            self.ser = None
            self.last_error = str(e)
            print(f"[Serial Error] Could not open {self.port}: {e}")
            print("  (Tip: If Arduino IDE Serial Monitor is open, close it and retry.)")
            return False

    def send_value(self, value, force=False):
        """
        Sends a numerical value as a newline-terminated ASCII string (e.g. "120\\n").

        Parameters:
        - value: int or float to transmit.
        - force: If True, bypasses the rate-limiting throttle.

        Returns:
        - True if sent successfully, False if skipped/failed.
        """
        if not self.connected or self.ser is None:
            return False

        now = time.time()
        # Rate-limiting throttle
        if not force and (now - self.last_send_time < self.min_send_interval_sec):
            return False

        try:
            if isinstance(value, str):
                msg = f"{value.strip()}\n"
            elif isinstance(value, float):
                msg = f"{value:.1f}\n"
            else:
                msg = f"{int(value)}\n"

            self.ser.write(msg.encode('ascii'))
            self.last_send_time = now
            return True
        except (serial.SerialException, serial.SerialTimeoutException) as e:
            self.last_error = str(e)
            self.connected = False
            return False

    def read_feedback(self):
        """
        Reads any available incoming response line from the Arduino (non-blocking).

        Returns:
        - String response from Arduino if available, or None.
        """
        if not self.connected or self.ser is None:
            return None

        try:
            if self.ser.in_waiting > 0:
                raw = self.ser.readline()
                if raw:
                    text = raw.decode('ascii', errors='ignore').strip()
                    if text:
                        self.last_ack = text
                        return text
        except Exception:
            pass
        return None

    def close(self):
        """Closes the serial port cleanly."""
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
                print(f"[Serial] Port {self.port} closed.")
            except Exception:
                pass
        self.connected = False
