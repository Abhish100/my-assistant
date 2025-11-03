# Packaging and distribution

## Build one-file executable with PyInstaller
Install:
  pip install pyinstaller

Example to build a single binary (Linux):
  pyinstaller --onefile --name hybrid-voice-assistant src/main.py

Notes:
- VOSK models are large and should not be bundled. Download model separately and place it at runtime in src/resources/vosk-model (or point MAIN to the path).
- Include any data files or additional resources if needed with --add-data.

Cross-platform:
- Build on the target platform (PyInstaller is not reliably cross-compiling).
- Windows: use Windows build machine, ensure correct audio backends and Microsoft redistributables.
- Linux: build on the same distro for best compatibility.

Systemd unit example (Linux)
----------------------------
Create /etc/systemd/system/hybrid-voice-assistant.service:

[Unit]
Description=Hybrid Voice Assistant
After=network.target

[Service]
User=youruser
WorkingDirectory=/path/to/hybrid-voice-assistant
ExecStart=/path/to/hybrid-voice-assistant
Restart=on-failure
Environment=PATH=/usr/bin:/usr/local/bin

[Install]
WantedBy=multi-user.target

Enable and start:
  sudo systemctl enable hybrid-voice-assistant
  sudo systemctl start hybrid-voice-assistant