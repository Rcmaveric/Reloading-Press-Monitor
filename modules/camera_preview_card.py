"""Live USB camera preview card with Start/Stop and snapshot capture."""

import cv2
import base64
from pathlib import Path
from datetime import datetime
import re
from nicegui import app, run, ui
from modules.camera_tools import Camera, discover_cameras


def _encode_frame_jpeg(frame):
    """Encode an OpenCV BGR frame to a base64 JPEG data URI (runs off-loop)."""
    success, encoded = cv2.imencode(".jpg", frame)
    if not success:
        return None
    data = base64.b64encode(encoded.tobytes()).decode("ascii")
    return f"data:image/jpeg;base64,{data}"

# Path.home() resolves to the current user's home folder (e.g. /home/rye).
SNAPSHOT_DIR = Path.home() / "Pictures" / "Reloading_Press_Monitor"

# SERVER-LEVEL set shared across ALL browser tabs/cards so two tabs cannot try
# to open the same physical USB camera at the same time.
active_devices = set()


def camera_preview_card(title="Camera", slot_id=None, device=""):

    slot_id = slot_id or title

    # Private per-card state (modified inside inner functions using `nonlocal`).
    camera = None
    active_device = None
    last_frame_id = None
    encoding = False

    def availability_text():

        if not device:
            return "Assign camera in Settings"

        if device not in discover_cameras():
            return "Assigned camera unavailable"

        return "Ready"

    def release_camera():
        nonlocal camera, active_device, last_frame_id

        if camera is not None:
            camera.stop()
            camera = None

        last_frame_id = None

        if active_device is not None:
            # discard() removes the item if present and does NOT crash if missing.
            active_devices.discard(active_device)
            active_device = None

    def stop_camera():

        release_camera()

        preview.set_visibility(False)
        status.set_text("Stopped")

        capture_button.disable()
        toggle_button.set_text("Start")

    def start_camera():
        nonlocal camera, active_device

        if not device:
            ui.notify("Assign a camera in Settings")
            return

        if device not in discover_cameras():
            status.set_text("Assigned camera unavailable")
            return

        if device in active_devices:
            ui.notify("Camera is already in use")
            return

        # Reserve the device before connecting so another tab can't grab it mid-setup.
        active_device = device
        active_devices.add(active_device)

        try:
            camera = Camera(
                name=title,
                device=active_device,
            )

            camera.connect()
            camera.start()

            status.set_text("Connected")

            capture_button.enable()
            toggle_button.set_text("Stop")

        except Exception as error:
            stop_camera()
            status.set_text(str(error))

    def toggle_camera():

        if camera is None:
            start_camera()
        else:
            stop_camera()

    def capture_image():

        if camera is None or not camera.running.is_set():
            ui.notify("Camera is not running")
            return

        frame = camera.get_frame()

        if frame is None:
            ui.notify("No image available")
            return

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        # Replace any weird characters (spaces, slashes, etc.) with "_" so the
        # saved filename is always valid on Linux/Windows/macOS.
        safe_name = re.sub(
            r"[^a-zA-Z0-9_-]", "_", str(slot_id)
        )

        filename = f"{safe_name}_{timestamp}.jpg"
        filepath = SNAPSHOT_DIR / filename

        try:
            SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)

            # Use frame.copy() so the camera thread replacing self.frame can't
            # interfere while OpenCV writes the JPEG to disk.
            if not cv2.imwrite(str(filepath), frame.copy()):
                ui.notify("Image save failed", type="negative")
                return

        except (OSError, cv2.error) as error:
            ui.notify(f"Capture failed: {error}", type="negative")
            return

        ui.notify(f"Saved: {filename}", type="positive")
        print("Image saved:", filepath)

    async def update_preview():
        nonlocal last_frame_id, encoding

        if camera is None or encoding:
            return

        if not camera.running.is_set():
            stop_camera()
            status.set_text("Disconnected")
            return

        frame = camera.get_frame()
        if frame is None or id(frame) == last_frame_id:
            return

        # Offload JPEG/base64 encoding so the shared asyncio UI loop stays responsive.
        encoding = True
        try:
            source = await run.io_bound(_encode_frame_jpeg, frame.copy())
            if source is not None and camera is not None:
                last_frame_id = id(frame)
                preview.set_source(source)
                preview.set_visibility(True)
        finally:
            encoding = False

    with ui.card().classes("w-[600px] items-center"):

        ui.label(title).classes("text-xl")

        preview = ui.interactive_image(
            size=(640, 480)
        ).classes("w-full")

        preview.set_visibility(False)

        status = ui.label(availability_text())

        with ui.row().classes(
            "w-full justify-center items-center gap-2"
        ):

            toggle_button = ui.button(
                "Start",
                on_click=toggle_camera,
            ).classes("w-20")

            capture_button = ui.button(
                "Capture",
                on_click=capture_image,
            )

        capture_button.disable()

    # Runs at ~20 fps while live; returns immediately when stopped (camera is None).
    ui.timer(0.05, update_preview)

    # Register BOTH hooks so the USB camera is always released — whether the
    # whole server shuts down OR the user simply closes this browser tab.
    app.on_shutdown(release_camera)
    ui.context.client.on_delete(release_camera)
