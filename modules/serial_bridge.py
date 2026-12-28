"""Background USB serial listener for Raspberry Pi Pico controllers."""

import json
import threading
import time
import serial
from serial.tools import list_ports


class PicoSerialBridge:
    """Auto-connects to a Pico over USB for Counter (PRESS/RESET) or Feeder/Powder (STATE:) messages."""

    def __init__(self, on_press=None, on_reset=None, on_state=None, serial_number=None, baudrate=115200):
        # Callbacks are passed in WITHOUT () so main.py decides what each event does.
        # Leave unused callbacks as None (e.g., Feeder bridge only passes on_state).
        self.on_press = on_press
        self.on_reset = on_reset
        self.on_state = on_state
        # Optional USB serial number: None matches the first Pico found; setting it
        # locks this bridge to one specific board when two Picos are plugged in.
        self.serial_number = serial_number
        self.baudrate = baudrate
        self.ser = None
        self.running = False
        self.thread = None
        # Thread lock (mutex): prevents the UI thread calling send() and the
        # background reader thread calling _run() from using self.ser at the
        # exact same moment (which would crash or garble serial bytes).
        self._lock = threading.Lock()

    def find_pico_port(self):
        """Auto-detect a Raspberry Pi Pico (VID 0x2E8A) over USB."""
        for port in list_ports.comports():
            # Matching Raspberry Pi's official USB Vendor ID (0x2E8A) finds the
            # Pico even if Linux renumbers it from /dev/ttyACM0 to /dev/ttyACM1.
            if port.vid == 0x2E8A:
                # If no serial_number is specified, accept any Pico; otherwise
                # match only the board assigned to this bridge instance.
                if self.serial_number is None or port.serial_number == self.serial_number:
                    return port.device
        return None

    def start(self):
        """Start the background listener thread (safe to call if already running)."""
        if self.running:
            return
        self.running = True
        # daemon=True ensures this background thread won't hang Python when the
        # main program exits (e.g., on Ctrl+C or Shutdown).
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        """Stop the loop and close the serial port safely."""
        self.running = False
        with self._lock:
            if self.ser and self.ser.is_open:
                self.ser.close()

    def send(self, message):
        """Send a command (e.g., 'RESET') to the Pico if connected."""
        with self._lock:
            if self.ser and self.ser.is_open:
                try:
                    # Pico expects newline-terminated UTF-8 text commands.
                    self.ser.write(f"{message}\n".encode("utf-8"))
                    self.ser.flush()
                    print(f"Sent to Pico: {message}", flush=True)
                except serial.SerialException as e:
                    print(f"Send failed: {e}", flush=True)
            else:
                print("Send skipped: serial not open", flush=True)

    def _run(self):
        # Outer loop keeps retrying forever so unplugging/replugging the Pico
        # automatically reconnects without restarting the app.
        while self.running:
            port = self.find_pico_port()
            if not port:
                # No Pico plugged in right now; keep waiting quietly
                time.sleep(2)
                continue

            try:
                # timeout=0.2 keeps readline() from blocking forever so stop()
                # can shut down quickly instead of hanging for the next line.
                with serial.Serial(port, self.baudrate, timeout=0.2) as ser:
                    # Give RP2040 USB-CDC DTR a moment to settle so the first
                    # GET_STATE command isn't dropped on connect.
                    time.sleep(0.1)
                    with self._lock:
                        self.ser = ser
                        # Ask the Pico to push its saved state immediately on connect
                        # (kept inside the lock so UI send() calls can't collide).
                        if self.on_state is not None:
                            ser.write(b"GET_STATE\n")
                            ser.flush()
                    print(f"Connected to Pico on {port}", flush=True)

                    while self.running and ser.is_open:
                        raw = ser.readline()
                        if not raw:
                            continue
                        line = raw.decode("utf-8", errors="ignore").strip()
                        if line == "PRESS" and self.on_press is not None:
                            self.on_press()
                        elif line == "RESET" and self.on_reset is not None:
                            self.on_reset()
                        elif line.startswith("STATE:") and self.on_state is not None:
                            # line[6:] strips the 6-char "STATE:" prefix so json.loads
                            # only parses the {...} payload.
                            try:
                                data = json.loads(line[6:])
                                if isinstance(data, dict):
                                    self.on_state(data)
                            except ValueError:
                                # Ignore partial/garbled serial lines safely.
                                pass

            except (serial.SerialException, OSError) as e:
                print(f"Serial disconnected ({e}), retrying...", flush=True)
            finally:
                with self._lock:
                    self.ser = None
                time.sleep(2)


# Backward-compatible alias in case older scripts import the original class name.
SerialCounterBridge = PicoSerialBridge
