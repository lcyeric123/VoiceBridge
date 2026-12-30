@echo off
rem VoiceBridge Windows setup
python -m venv venv
venv\Scripts\pip install --no-cache-dir -r requirements.txt
echo VoiceBridge installed. Run VB setup or double-click GUI.
pause
