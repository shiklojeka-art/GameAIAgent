import cv2
import numpy as np
import mss
import time
from threading import Lock
try:
    from ultralytics import YOLO
    HAS_YOLO = True
except ImportError:
    HAS_YOLO = False

class VisionEngine:
    def __init__(self, model_name="yolov8n.pt"):
        self.sct = mss.mss()
        self.model = None
        self.model_name = model_name
        self.region = None # MSS format: {"left":.., "top":.., "width":.., "height":..}
        self.lock = Lock()
        self.load_model(model_name)

    def load_model(self, model_name):
        if HAS_YOLO:
            try:
                # Load from local dir if exists
                path = os.path.join(os.path.dirname(os.path.dirname(__file__)), model_name)
                if os.path.exists(path):
                    self.model = YOLO(path)
                else:
                    self.model = YOLO(model_name)
                self.model_name = model_name
                print(f"Model loaded: {model_name}")
            except Exception as e:
                print(f"YOLO load error: {e}")

    def set_model(self, name):
        with self.lock:
            self.load_model(name)

    def set_region(self, x, y, w, h):
        with self.lock:
            self.region = {"left": int(x), "top": int(y), "width": int(w), "height": int(h)}

    def capture(self):
        with self.lock:
            monitor = self.region if self.region else self.sct.monitors[1]
        
        try:
            screenshot = self.sct.grab(monitor)
            frame = np.array(screenshot)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            return frame
        except Exception as e:
            print(f"Capture error: {e}")
            return None

    def detect(self, frame):
        if self.model is None:
            return []
        
        results = self.model.predict(frame, conf=0.35, verbose=False)
        detections = []
        for r in results:
            for box in r.boxes:
                b = box.xyxy[0].cpu().numpy() # [x1, y1, x2, y2]
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                label = self.model.names[cls]
                
                # Filter noise
                if label in ['tvmonitor', 'laptop']: continue
                
                detections.append({
                    'label': label,
                    'conf': conf,
                    'bbox': [int(b[0]), int(b[1]), int(b[2]-b[0]), int(b[3]-b[1])], # [x, y, w, h]
                    'center': (int((b[0]+b[2])/2), int((b[1]+b[3])/2))
                })
        return detections
