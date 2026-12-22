@echo off
title TikTok Clip Studio — Desktop App
cd /d "%~dp0"
if not exist "node_modules\electron" (
  echo Installing Electron for standalone desktop mode...
  call npm install --no-save electron
)
npx electron .
