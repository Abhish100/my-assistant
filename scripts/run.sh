#!/bin/bash
# This script is used to run the hybrid voice assistant application.
# TODO: Implement run logic.

# Activate the virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "Virtual environment not found. Please set it up first."
    exit 1
fi

# Run the main application
python src/hybrid_voice_assistant/main.py