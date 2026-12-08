@echo off
chcp 65001 >nul
title Thai AI Drama Renderer — หอพักลุงมั่น EP.1 (สไตล์นายจ๋อง)
echo ====================================================================
echo   Thai AI Drama Series Renderer (Edge-TTS หลายเสียง + FFmpeg)
echo ====================================================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] ไม่พบ Python กรุณาติดตั้ง Python 3.10+ จาก python.org แล้วลองใหม่
    pause
    exit /b 1
)

where ffmpeg >nul 2>nul
if %errorlevel% neq 0 (
    echo [WARNING] ไม่พบ FFmpeg กำลังติดตั้งอัตโนมัติผ่าน winget...
    winget install -e --id Gyan.FFmpeg
)

echo [1/3] ตรวจสอบและติดตั้งไลบรารี edge-tts + gTTS + Pillow...
python -m pip install --quiet --upgrade edge-tts gTTS Pillow

echo.
echo เลือกสัดส่วนที่ต้องการเรนเดอร์:
echo   1 = แนวตั้ง 9:16 (TikTok / YouTube Shorts / Reels)
echo   2 = แนวนอน 16:9 (YouTube Full Movie)
echo   3 = เรนเดอร์ทั้ง 9:16 และ 16:9 พร้อมกัน!
echo.
set /p CHOICE="พิมพ์ตัวเลข (1, 2, หรือ 3) แล้วกด Enter: "

if "%CHOICE%"=="2" (
    python "%~dp0render_drama_episode.py" "%~dp0ep01_dorm900.json" --ratio 16:9
) else if "%CHOICE%"=="3" (
    python "%~dp0render_drama_episode.py" "%~dp0ep01_dorm900.json" --ratio 9:16
    python "%~dp0render_drama_episode.py" "%~dp0ep01_dorm900.json" --ratio 16:9
) else (
    python "%~dp0render_drama_episode.py" "%~dp0ep01_dorm900.json" --ratio 9:16
)

echo.
echo เปิดโฟลเดอร์ output เพื่อดูไฟล์วิดีโอ...
if exist "%~dp0output" explorer "%~dp0output"
pause
