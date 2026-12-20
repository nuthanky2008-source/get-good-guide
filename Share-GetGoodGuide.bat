@echo off
title Get Good Guide - Quick Share & QR Launcher
cd /d "%~dp0"
echo Starting Get Good Guide server + public share link...
start "Get Good Guide Server" /MIN "C:\Users\darsh\AppData\Local\Python\pythoncore-3.15-64\python.exe" server.py
timeout /t 2 /nobreak >nul
echo.
echo Creating your single public HTTPS link via SSH tunnel...
echo (Wait a few seconds for the https://....lhr.life link to appear, then open it or paste it into Share ^& QR!)
echo.
ssh -o StrictHostKeyChecking=no -R 80:127.0.0.1:8080 nokey@localhost.run
pause
