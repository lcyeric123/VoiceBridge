#!/bin/bash
# VoiceBridge Linux install
set -e
python3 -m venv venv
./venv/bin/pip install --no-cache-dir -r requirements.txt
echo "VoiceBridge installed. Run: ./venv/bin/python VB.py  or  VB setup"
