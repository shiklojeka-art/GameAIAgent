#!/usr/bin/env python3
"""
Game AI Agent v1 - Autonomous Assistant
"""

import sys
import os
import cv2
import numpy as np
import time
from threading import Thread, Lock

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QGroupBox, QCheckBox, QComboBox, QTextEdit, QLineEdit, QMessageBox
)
from PySide6.QtCore import Qt, QTimer, Signal, QRect, QPoint
from PySide6.QtGui import QImage, QPainter, QPen, QColor, QFont, QPolygon

import pygame

# Project Modules
from core.vision import VisionEngine
from core.analyzer import SituationAnalyzer
from core.intents import IntentEngine
from core.mapper import ActionMapper
from ui.themes import TERMINATOR_THEME, POKEMON_THEME, TELEGRAM_THEME, THEME_COLORS

class HUDOverlay(QWidget):
    """
    Transparent overlay for visual hints (arrows, pulses).
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.entities = [] # BBoxes and labels to draw
        self.intent = None
        self.threat_level = "LOW"
        self.theme = "Terminator"

    def update_hud(self, entities, intent, threat, theme):
        self.entities = entities
        self.intent = intent
        self.threat_level = threat
        self.theme = theme
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        colors = THEME_COLORS.get(self.theme, THEME_COLORS["Terminator"])
        
        # 1. Draw Intent Arrow if needed
        if self.intent and self.intent['intent'] in ["MOVE_FORWARD", "TURN_LEFT", "TURN_RIGHT"]:
            painter.setPen(QPen(QColor(*colors["bbox"]), 4))
            painter.setBrush(QColor(*colors["bbox"], 100))
            
            mid_x, mid_y = self.width() // 2, self.height() // 2
            if self.intent['intent'] == "MOVE_FORWARD":
                arrow = QPolygon([QPoint(mid_x, mid_y-50), QPoint(mid_x-30, mid_y), QPoint(mid_x+30, mid_y)])
                painter.drawPolygon(arrow)
            elif self.intent['intent'] == "TURN_LEFT":
                arrow = QPolygon([QPoint(mid_x-50, mid_y), QPoint(mid_x, mid_y-30), QPoint(mid_x, mid_y+30)])
                painter.drawPolygon(arrow)
            elif self.intent['intent'] == "TURN_RIGHT":
                arrow = QPolygon([QPoint(mid_x+50, mid_y), QPoint(mid_x, mid_y-30), QPoint(mid_x, mid_y+30)])
                painter.drawPolygon(arrow)

        # 2. Draw Pulsating Threat Border
        if self.threat_level == "HIGH":
            alpha = int(127 + 127 * np.sin(time.time() * 10))
            painter.setPen(QPen(QColor(255, 0, 0, alpha), 8))
            painter.drawRect(self.rect().adjusted(4,4,-4,-4))

        painter.end()

class PreviewWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.frame = None
        self.detections = []
        self.setMinimumSize(480, 270)
        self.setStyleSheet("background-color: black; border: 1px solid #444;")

    def update_frame(self, frame, detections):
        self.frame = frame
        self.detections = detections
        self.update()

    def paintEvent(self, event):
        if self.frame is None: return
        painter = QPainter(self)
        h, w = self.frame.shape[:2]
        scaled = self.rect()
        rgb = cv2.cvtColor(self.frame, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (scaled.width(), scaled.height()))
        qimg = QImage(rgb.data, scaled.width(), scaled.height(), scaled.width() * 3, QImage.Format_RGB888)
        painter.drawImage(0, 0, qimg)
        painter.end()

class RegionSelector(QWidget):
    region_selected = Signal(int, int, int, int)
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setWindowOpacity(0.3)
        self.start_pos = None
        self.current_pos = None
        self.setGeometry(QApplication.primaryScreen().geometry())
    def mousePressEvent(self, event):
        self.start_pos = event.globalPosition().toPoint()
    def mouseMoveEvent(self, event):
        self.current_pos = event.globalPosition().toPoint()
        self.update()
    def mouseReleaseEvent(self, event):
        p1, p2 = self.start_pos, event.globalPosition().toPoint()
        x, y = min(p1.x(), p2.x()), min(p1.y(), p2.y())
        w, h = abs(p1.x()-p2.x()), abs(p1.y()-p2.y())
        if w > 10: self.region_selected.emit(x, y, w, h)
        self.close()
    def paintEvent(self, event):
        if self.start_pos and self.current_pos:
            p = QPainter(self)
            p.setPen(QPen(Qt.green, 2))
            p.drawRect(QRect(self.start_pos, self.current_pos).normalized())

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🧠 Game AI Agent v1")
        self.resize(1000, 650)
        
        # Engines
        self.vision = VisionEngine()
        self.analyzer = SituationAnalyzer()
        self.intents = IntentEngine()
        self.mapper = ActionMapper()
        
        self.mode = "OFF" # OFF, OBSERVE, ADVISE, AUTO
        self.theme = "Terminator"
        self.running = False
        
        self.setup_audio()
        self.setup_ui()
        self.apply_theme("Terminator")
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.process)
        
    def setup_audio(self):
        try:
            pygame.mixer.init()
            self.snd_beep = pygame.mixer.Sound("/home/w/.gemini/antigravity/scratch/Desktop/game_ai_agent/assets/beep.wav")
            self.snd_danger = pygame.mixer.Sound("/home/w/.gemini/antigravity/scratch/Desktop/game_ai_agent/assets/danger.wav")
        except: self.snd_beep = self.snd_danger = None

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        
        # Left: Preview & Overlay Container
        vid_container = QWidget()
        vid_layout = QVBoxLayout(vid_container)
        self.preview = PreviewWidget()
        vid_layout.addWidget(self.preview)
        
        self.log_area = QTextEdit()
        self.log_area.setReadOnly(True)
        self.log_area.setFixedHeight(150)
        vid_layout.addWidget(self.log_area)
        layout.addWidget(vid_container, stretch=3)
        
        # Right: Control Panel
        panel = QWidget()
        panel.setFixedWidth(280)
        p_layout = QVBoxLayout(panel)
        
        title = QLabel("🧠 AI CORE")
        title.setObjectName("title")
        p_layout.addWidget(title)
        
        # Mode
        mode_grp = QGroupBox("🎮 РЕЖИМ РОБОТИ")
        m_lay = QVBoxLayout(mode_grp)
        self.combo_mode = QComboBox()
        self.combo_mode.addItems(["AI OFF", "AI OBSERVE", "AI ADVISE", "AI AUTO"])
        self.combo_mode.currentTextChanged.connect(self.change_mode)
        m_lay.addWidget(self.combo_mode)
        p_layout.addWidget(mode_grp)
        
        # Theme
        theme_grp = QGroupBox("🎨 СТИЛЬ")
        t_lay = QVBoxLayout(theme_grp)
        self.combo_theme = QComboBox()
        self.combo_theme.addItems(["Terminator", "Pokémon", "Telegram"])
        self.combo_theme.currentTextChanged.connect(self.apply_theme)
        t_lay.addWidget(self.combo_theme)
        p_layout.addWidget(theme_grp)
        
        # AI Quality (NEW)
        quality_grp = QGroupBox("💎 ЯКІСТЬ ШІ")
        q_lay = QVBoxLayout(quality_grp)
        self.combo_quality = QComboBox()
        self.combo_quality.addItems(["Nano (Швидкий)", "Small (Баланс)", "Medium (Точний)"])
        self.combo_quality.currentTextChanged.connect(self.change_quality)
        q_lay.addWidget(self.combo_quality)
        p_layout.addWidget(quality_grp)
        
        # Region
        reg_grp = QGroupBox("🖥️ ЗОНА ГРИ")
        r_lay = QVBoxLayout(reg_grp)
        btn_reg = QPushButton("📐 Виділити Екран")
        btn_reg.clicked.connect(self.select_region)
        r_lay.addWidget(btn_reg)
        self.edit_reg = QLineEdit("0, 0, 1920, 1080")
        r_lay.addWidget(self.edit_reg)
        p_layout.addWidget(reg_grp)
        
        # Power
        self.btn_run = QPushButton("▶️ ЗАПУСТИТИ АГЕНТА")
        self.btn_run.setCheckable(True)
        self.btn_run.setObjectName("power")
        self.btn_run.clicked.connect(self.toggle)
        p_layout.addWidget(self.btn_run)
        
        p_layout.addStretch()
        layout.addWidget(panel)
        
        # HUD Overlay (Global Window)
        self.hud = HUDOverlay()
        self.hud.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.hud.setAttribute(Qt.WA_TranslucentBackground)

    def apply_theme(self, name):
        self.theme = name
        if name == "Terminator": self.setStyleSheet(TERMINATOR_THEME)
        elif name == "Pokémon": self.setStyleSheet(POKEMON_THEME)
        elif name == "Telegram": self.setStyleSheet(TELEGRAM_THEME)
        self.log(f"Стиль: {name}")

    def change_quality(self, text):
        mapping = {
            "Nano (Швидкий)": "yolov8n.pt",
            "Small (Баланс)": "yolov8s.pt",
            "Medium (Точний)": "yolov8m.pt"
        }
        model_name = mapping.get(text, "yolov8n.pt")
        self.vision.set_model(model_name)
        self.log(f"Якість ШІ змінена на: {text}")

    def change_mode(self, mode):
        self.mode = mode
        self.log(f"Режим: {mode}")
        if "ADVISE" in mode:
            self.hud.show()
        else:
            self.hud.hide()

    def select_region(self):
        self.sel = RegionSelector()
        self.sel.region_selected.connect(self.on_reg)
        self.sel.show()

    def on_reg(self, x, y, w, h):
        self.vision.set_region(x, y, w, h)
        self.edit_reg.setText(f"{x}, {y}, {w}, {h}")
        self.hud.setGeometry(x, y, w, h)
        self.log(f"Зона: {w}x{h}")

    def log(self, msg):
        self.log_area.append(f"[{time.strftime('%H:%M:%S')}] {msg}")

    def toggle(self, checked):
        if checked:
            self.running = True
            self.btn_run.setText("⏹️ ЗУПИНИТИ")
            self.timer.start(40) # 25 FPS
            self.log("🚀 Агент активовано")
        else:
            self.running = False
            self.btn_run.setText("▶️ ЗАПУСТИТИ АГЕНТА")
            self.timer.stop()
            self.log("🛑 Агент деактивовано")

    def process(self):
        frame = self.vision.capture()
        if frame is not None:
            detections = self.vision.detect(frame)
            self.preview.update_frame(frame, detections)
            
            if self.mode != "AI OFF":
                context = self.analyzer.analyze(detections)
                intent = self.intents.generate(context, detections)
                
                # Update HUD
                if self.hud.isVisible():
                    self.hud.update_hud(detections, intent, context['threat'], self.theme)
                
                # Logging
                if self.mode in ["AI OBSERVE", "AI ADVISE", "AI AUTO"]:
                    if intent['confidence'] > 0.8:
                        last_msg = self.log_area.toPlainText().split('\n')[-2] if '\n' in self.log_area.toPlainText() else ""
                        new_msg = f"AI: {intent['intent']} ({intent['reason']})"
                        if new_msg not in last_msg:
                            self.log(new_msg)
                            if context['threat'] == "HIGH" and self.snd_danger: self.snd_danger.play()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
