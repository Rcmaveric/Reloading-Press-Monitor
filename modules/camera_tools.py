"""USB camera discovery and background frame-reading thread using OpenCV."""

import threading
import time
from pathlib import Path


def discover_cameras():
    """Return {stable_device_path: friendly_name} for attached USB cameras."""
    # Using /dev/v4l/by-path gives stable paths tied to each physical USB port,
    # unlike /dev/video0 which can swap numbers — and unlike /dev/v4l/by-id, it
    # keeps identical webcams separate even when they share a generic serial (SN0001).
    return {
        str(device): f"USB Camera ({device.name.split('-usb-', 1)[1].split(':1.0', 1)[0]})"
        for device in sorted(
            Path("/dev/v4l/by-path").glob("*-usb-*-video-index0")
        )
        if device.exists() and "-usb-" in device.name
    }


class Camera:
    """Continuously grabs the latest frame from a USB camera on its own thread."""

    def __init__(self, name: str, device: int | str):

        self.name = name
        self.device = device

        self.capture = None
        self.frame = None
        self.worker = None

        # threading.Event() is a thread-safe True/False flag shared between the
        # main UI thread and the background camera reader thread.
        self.running = threading.Event()

    def connect(self):
        # Lazy import: OpenCV (cv2) is heavy and optional, so only import it
        # when someone actually tries to connect a live camera.
        import cv2

        # Retry up to 3 times with a warm-up read so cheap UVC webcams that
        # intermittently fail their first VIDIOC_STREAMON connect on one click.
        for attempt in range(1, 4):
            # CAP_V4L2 explicitly selects Linux's Video4Linux2 backend on the Pi.
            cap = cv2.VideoCapture(self.device, cv2.CAP_V4L2)
            if cap.isOpened():
                # Request MJPG so two USB 2.0 webcams share the Pi 4's single USB 2.0 bus cleanly.
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                cap.set(cv2.CAP_PROP_FPS, 30)  # Smooth motion; Pi 4 stays well under load with MJPG
                cap.set(cv2.CAP_PROP_SATURATION, 64)  # Restore full color on webcams that default to 0

                ok, frame = cap.read()
                if ok and frame is not None:
                    self.capture = cap
                    self.frame = frame
                    print(f"{self.name} connected (attempt {attempt})")
                    return

            cap.release()
            print(f"{self.name} connect attempt {attempt} failed, retrying...")
            time.sleep(0.25)

        self.capture = None
        raise RuntimeError(f"{self.name} failed to connect")

    def start(self):

        if self.capture is None:
            raise RuntimeError("Camera not connected")

        if self.worker is not None:
            raise RuntimeError("Camera already started")

        self.running.set()

        # Pass self.read_camera WITHOUT () so the thread runs it in the background.
        self.worker = threading.Thread(
            target=self.read_camera
        )

        self.worker.start()

    def read_camera(self):
        # Runs continuously on the worker thread so slow USB reads never freeze the UI.
        # Allow a few consecutive missed frames before disconnecting so a brief
        # startup hiccup (common on cheap UVC webcams behind a hub) self-heals.
        misses = 0
        try:
            while self.running.is_set():

                success, frame = self.capture.read()

                if success:
                    misses = 0
                    self.frame = frame
                else:
                    misses += 1
                    if misses >= 10:
                        print(f"{self.name} read failed")
                        break
                    time.sleep(0.02)

        finally:
            self.running.clear()

    def get_frame(self):

        return self.frame

    def stop(self):

        self.running.clear()

        if self.worker is not None:
            # timeout=2.0 keeps a hung USB camera read from freezing the UI forever.
            self.worker.join(timeout=2.0)
            if self.worker.is_alive():
                print(f"{self.name}: reader thread did not stop within 2s")
            self.worker = None

        if self.capture is not None:
            self.capture.release()
            self.capture = None

        self.frame = None

        print(f"{self.name} stopped")
