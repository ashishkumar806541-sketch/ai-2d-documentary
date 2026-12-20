#!/usr/bin/env bash
# SecretDoc 33 Video Factory — macOS/Linux install check
set -u
echo "== SecretDoc 33 Video Factory setup =="

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python3 nahi mila. macOS: brew install python | Linux: sudo apt install python3 python3-pip"
  exit 1
fi
python3 --version

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg nahi mila. macOS: brew install ffmpeg | Linux: sudo apt install ffmpeg"
  exit 1
fi
ffmpeg -version | head -1

echo "Python packages install ho rahe hain..."
python3 -m pip install -r requirements.txt
mkdir -p projects

echo ""
echo "Setup ho gaya!"
echo "Ab is folder me Claude Code kholo:  claude"
echo "Phir bolo:  /new-video Nokia kyun haara? 8"
echo "Exact voice sync ke liye optional:  pip install -r requirements-whisper.txt"
