@echo off
rem Song marker: open http://127.0.0.1:8781 after this starts. Audio comes from D:\Tools\BraviaDebloat\amv-audio
cd /d "%~dp0"
start "" http://127.0.0.1:8781
python song_marker.py D:\Tools\BraviaDebloat\amv-audio
