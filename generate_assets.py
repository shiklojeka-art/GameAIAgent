import wave
import struct
import math
import os

def generate_beep(filename, duration=0.1, freq=800):
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    sample_rate = 44100
    num_samples = int(duration * sample_rate)
    with wave.open(filename, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        for i in range(num_samples):
            fade = 1.0
            if i < 400: fade = i / 400
            if i > num_samples - 400: fade = (num_samples - i) / 400
            value = int(32767 * fade * math.sin(2 * math.pi * freq * i / sample_rate))
            wav.writeframesraw(struct.pack('<h', value))

if __name__ == "__main__":
    generate_beep("/home/w/.gemini/antigravity/scratch/Desktop/game_ai_agent/assets/beep.wav", 0.1, 1000)
    generate_beep("/home/w/.gemini/antigravity/scratch/Desktop/game_ai_agent/assets/danger.wav", 0.3, 400)
    generate_beep("/home/w/.gemini/antigravity/scratch/Desktop/game_ai_agent/assets/select.wav", 0.05, 1500)
