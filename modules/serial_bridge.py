import threading
import time
import serial
from serial.tools import list_ports


class SerialCounterBridge:
    def __init__(self, on_press, on_reset, baudrate=115200):
        self.on_press = on_press
        self.on_reset = on_reset
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        self.thread = None
        self._lock = threading.Lock()

    def find_pico_port(self):
        """Auto-detect a Raspberry Pi Pico (VID 0x2E8A) over USB."""
        for port in list_ports.comports():
            # Raspberry Pi's official USB Vendor ID is 0x2E8A
            if port.vid == 0x2E8A:
                return port.device
        return None

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        with self._lock:
            if self.ser and self.ser.is_open:
                self.ser.close()

    def send(self, message):
        """Send a command (e.g., 'RESET') to the Pico if connected."""
        with self._lock:
            if self.ser and self.ser.is_open:
                try:
                    self.ser.write(f"{message}\n".encode("utf-8"))
                    self.ser.flush()
                    print(f"Sent to Pico: {message}", flush=True)
                except serial.SerialException as e:
                    print(f"Send failed: {e}", flush=True)
            else:
                print("Send skipped: serial not open", flush=True)

    def _run(self):
        while self.running:
            port = self.find_pico_port()
            if not port:
                # No Pico plugged in right now; keep waiting quietly
                time.sleep(2)
                continue

            try:
                with serial.Serial(port, self.baudrate, timeout=0.2) as ser:
                    with self._lock:
                        self.ser = ser
                    print(f"Connected to Pico on {port}", flush=True)

                    while self.running and ser.is_open:
                        raw = ser.readline()
                        if not raw:
                            continue
                        line = raw.decode("utf-8", errors="ignore").strip()
                        if line == "PRESS":
                            self.on_press()
                        elif line == "RESET":
                            self.on_reset()

            except (serial.SerialException, OSError) as e:
                print(f"Serial disconnected ({e}), retrying...", flush=True)
            finally:
                with self._lock:
                    self.ser = None
                time.sleep(2)