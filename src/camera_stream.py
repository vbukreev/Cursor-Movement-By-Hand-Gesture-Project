# camera_stream.py
import cv2
from settings import CAMERA_FALLBACK_INDICES, CAMERA_INDEX

def open_camera(index=CAMERA_INDEX):
    indices = [index] + [i for i in CAMERA_FALLBACK_INDICES if i != index]
    for camera_index in indices:
        cap = cv2.VideoCapture(camera_index)
        if cap.isOpened():
            return cap
        cap.release()
    raise RuntimeError(
        f"Could not open any camera. Tried indices: {', '.join(map(str, indices))}."
    )

def read_frame(cap):
    ok, frame = cap.read()
    if not ok:
        return None
    return cv2.flip(frame, 1)  # mirror view
