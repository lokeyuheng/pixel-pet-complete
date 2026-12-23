@echo off
cd /d "%~dp0"
echo Keep this window open while playing. Close it to stop Pixel Pet.
source\python\python.exe -B Web\serve.py
if errorlevel 1 pause
