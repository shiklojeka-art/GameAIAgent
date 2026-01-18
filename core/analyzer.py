import time

class SituationAnalyzer:
    def __init__(self):
        self.history = [] # Last 30 frames of detections
        self.threat_level = "LOW" # LOW, MEDIUM, HIGH
        self.scene_type = "IDLE" # MOVEMENT, COMBAT, RACE, IDLE
        
    def analyze(self, detections):
        """
        Updates internal state based on current detections.
        """
        now = time.time()
        self.history.append({'time': now, 'dets': detections})
        if len(self.history) > 60: self.history.pop(0) # Keep ~3 sec
        
        # 1. Threat Level Assessment
        enemy_count = sum(1 for d in detections if d['label'] in ['person', 'enemy', 'target'])
        if enemy_count == 0:
            self.threat_level = "LOW"
        elif enemy_count < 3:
            self.threat_level = "MEDIUM"
        else:
            self.threat_level = "HIGH"
            
        # 2. Scene Type Logic (Simple heuristic)
        if len(detections) > 0:
            if any(d['label'] in ['car', 'vehicle'] for d in detections):
                self.scene_type = "RACE"
            elif self.threat_level == "HIGH":
                self.scene_type = "COMBAT"
            else:
                self.scene_type = "MOVEMENT"
        else:
            self.scene_type = "IDLE"
            
        return {
            "threat": self.threat_level,
            "scene": self.scene_type,
            "enemy_count": enemy_count,
            "density": len(detections)
        }
