import time
from pynput import keyboard, mouse

class ActionMapper:
    """
    Connects Intents to Keyboard/Mouse actions.
    Includes 'Learning' logic by observing user input.
    """
    def __init__(self):
        self.mapping = {
            "MOVE_FORWARD": "w",
            "TURN_LEFT": "a",
            "TURN_RIGHT": "d",
            "ATTACK": "left_click",
            "EVADE": "s"
        }
        self.learning_mode = False
        self.observation_log = [] # List of (time, key, active_detections)

    def start_learning(self):
        self.learning_mode = True
        self.listener = keyboard.Listener(on_press=self.on_press)
        self.listener.start()

    def stop_learning(self):
        self.learning_mode = False
        if hasattr(self, 'listener'):
            self.listener.stop()

    def on_press(self, key):
        if self.learning_mode:
            try:
                k = key.char
            except AttributeError:
                k = str(key)
            self.observation_log.append((time.time(), k))
            # In a real system, we'd analyze what label was on screen when 'w' was pressed.

    def execute(self, intent):
        # Placeholder for pyautogui execution in Auto mode
        pass
