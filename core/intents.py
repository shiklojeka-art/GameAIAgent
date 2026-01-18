class IntentEngine:
    def __init__(self):
        self.current_intent = "WAIT"
        self.reason = "Scanning environment"
        self.confidence = 1.0

    def generate(self, context, detections):
        """
        Deduces intent based on analyzed context.
        """
        threat = context['threat']
        scene = context['scene']
        
        if scene == "IDLE":
            self.current_intent = "SEARCH"
            self.reason = "No targets in view"
            self.confidence = 0.95
        elif scene == "COMBAT":
            if threat == "HIGH":
                self.current_intent = "EVADE"
                self.reason = "Multiple enemies detected"
                self.confidence = 0.88
            else:
                self.current_intent = "ATTACK"
                self.reason = "Engaging target"
                self.confidence = 0.92
        elif scene == "RACE":
            self.current_intent = "MOVE_FORWARD"
            self.reason = "Following track"
            self.confidence = 0.85
        elif scene == "MOVEMENT":
            self.current_intent = "FOLLOW"
            self.reason = "Safe movement"
            self.confidence = 0.90
            
        return {
            "intent": self.current_intent,
            "reason": self.reason,
            "confidence": self.confidence
        }
