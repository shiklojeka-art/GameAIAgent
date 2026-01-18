#!/bin/bash
TARGET_DIR="/home/w/.gemini/antigravity/scratch/Desktop/game_ai_agent"
DESKTOP_DIR="/home/w/Desktop"

echo "Configuring Game AI Agent v1..."
chmod +x "$TARGET_DIR/main.py"
chmod +x "$TARGET_DIR/GameAIAgent.desktop"

# Copy to Desktop if exists
if [ -d "$DESKTOP_DIR" ]; then
    cp "$TARGET_DIR/GameAIAgent.desktop" "$DESKTOP_DIR/"
    gio set "$DESKTOP_DIR/GameAIAgent.desktop" "metadata::trusted" yes
    chmod +x "$DESKTOP_DIR/GameAIAgent.desktop"
    echo "Icon installed to Desktop."
fi

echo "Done."
