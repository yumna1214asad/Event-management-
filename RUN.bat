@echo off
title EventFlow - Smart Event Management System
cd /d "%~dp0"
py app.py
if errorlevel 1 python app.py
pause
