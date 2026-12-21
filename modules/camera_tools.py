import threading
from pathlib import Path

def discover_cameras():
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

    def __init__(self, name: str, device: int | str):

        self.name = name
        self.device = device

        self.capture = None
        self.frame = None
        self.worker = None

        self.running = threading.Event()

    def connect(self):

        import cv2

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

        self.worker = threading.Thread(
            target=self.read_camera
        )

        self.worker.start()

    def read_camera(self):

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
            self.worker.join()
            self.worker = None

        if self.capture is not None:
            self.capture.release()
            self.capture = None

        self.frame = None

        print(f"{self.name} stopped")
