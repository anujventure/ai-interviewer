import base64
import time
import threading
import io
import mss
from PIL import Image


class VideoProcessor:
    def __init__(self):
        self.frames = []          # ALL frames captured during the session
        self.recording = False
        self.thread = None
        self._latest_frame = None

    # ------------------------------------------------------------------ #
    #  MSS screen capture — captures the primary monitor
    # ------------------------------------------------------------------ #
    def start_recording(self):
        """
        Starts a background thread that captures the local screen using MSS.
        Frames are captured every 3 seconds and ALL are kept.
        """
        self.frames = []
        self._latest_frame = None
        self.recording = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def stop_recording(self):
        """Stops the capture loop."""
        self.recording = False
        if self.thread is not None:
            self.thread.join(timeout=2.0)

    def _capture_loop(self):
        """
        Captures the primary monitor every 3 seconds.
        Keeps ALL frames (not just last 4!) so that when the user switches
        back to the browser to click STOP, the earlier presentation frames
        are still available.
        """
        with mss.mss() as sct:
            monitor = sct.monitors[1]

            while self.recording:
                try:
                    sct_img = sct.grab(monitor)
                    img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                    self.frames.append(img)
                    self._latest_frame = img
                except Exception:
                    pass  # Silently skip any capture errors

                time.sleep(3.0)

    # ------------------------------------------------------------------ #
    #  Shared helpers
    # ------------------------------------------------------------------ #
    def get_latest_frame_preview(self):
        """Return the most recent captured PIL Image (for UI preview)."""
        return self._latest_frame

    def get_base64_frames(self, max_frames: int = 4) -> list:
        """
        Converts captured PIL frames into base64 JPEG strings for OpenAI Vision API.

        If more frames were captured than `max_frames`, evenly samples from
        the FIRST 75% of captured frames — this avoids the last few frames
        which are typically the user switching back to the Streamlit UI.
        """
        if not self.frames:
            return []

        total = len(self.frames)

        # Use the first 75% of frames (skip the tail where user switched back)
        usable_count = max(1, int(total * 0.75))
        usable_frames = self.frames[:usable_count]

        # Evenly sample up to max_frames
        if len(usable_frames) <= max_frames:
            selected = usable_frames
        else:
            step = len(usable_frames) / max_frames
            indices = [int(i * step) for i in range(max_frames)]
            selected = [usable_frames[i] for i in indices]

        # Convert to base64 JPEG
        base64_frames = []
        for pil_img in selected:
            pil_img = pil_img.copy()
            pil_img.thumbnail((800, 800))

            buffer = io.BytesIO()
            pil_img.save(buffer, format="JPEG", quality=80)
            base64_frames.append(base64.b64encode(buffer.getvalue()).decode("utf-8"))

        return base64_frames
