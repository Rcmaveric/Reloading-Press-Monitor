"""USB camera discovery and background frame-reading thread using OpenCV."""

import threading
from pathlib import Path


def discover_cameras():
    """Return {stable_device_path: friendly_name} for attached USB cameras."""
    # Using /dev/v4l/by-id gives stable paths tied to the camera's hardware ID,
    # unlike /dev/video0 which can swap numbers after a reboot or replug.
    return {
        str(device): device.name
        .removeprefix("usb-")
        .removesuffix("-video-index0")
        .replace("_", " ")

        for device in sorted(
            Path("/dev/v4l/by-id").glob("*-video-index0")
        )
        if device.exists()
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

        # CAP_V4L2 explicitly selects Linux's Video4Linux2 backend on the Pi.
        self.capture = cv2.VideoCapture(
            self.device, cv2.CAP_V4L2
        )

        if not self.capture.isOpened():
            self.capture.release()
            self.capture = None
            raise RuntimeError(
                f"{self.name} failed to connect"
            )

        print(f"{self.name} connected")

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
        try:
            while self.running.is_set():

                success, frame = self.capture.read()

                if success:
                    self.frame = frame
                else:
                    print(f"{self.name} read failed")
                    break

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
