# 🎭 ชุดเรนเดอร์ละครซีรีส์ผี AI อัตโนมัติ (Windows Kit — สไตล์นายจ๋อง)

สคริปต์เรนเดอร์คลิปละครซีรีส์ AI อัตโนมัติด้วย **Python + Edge-TTS (พากย์เสียงไทยหลายตัวละครฟรี!) + FFmpeg**

## 🚀 วิธีใช้งานบน Windows 10/11 (ดับเบิลคลิกจบ!)
1. ดาวน์โหลดหรือ `git clone` โปรเจกต์ `tiktok-clip-studio` ลงเครื่อง
2. เปิดโฟลเดอร์ `windows_drama_kit`
3. ดับเบิลคลิกไฟล์ **`RUN_RENDER_EP01.bat`**
4. เลือกรูปแบบที่ต้องการ:
   - `1` ➔ เรนเดอร์แนวตั้ง **9:16 (1080×1920)** สำหรับลง TikTok / YouTube Shorts
   - `2` ➔ เรนเดอร์แนวนอน **16:9 (1920×1080)** สำหรับลง YouTube
   - `3` ➔ เรนเดอร์ทั้งสองสัดส่วนพร้อมกัน!
5. ไฟล์ `.mp4` พร้อมเสียงพากย์แยกตัวละคร + ซับแยกสี จะถูกบันทึกไว้ในโฟลเดอร์ `output/`

## 🎬 วิธีทำตอนใหม่ (EP.2, EP.3...) และรวมเป็น Full Movie ลง YouTube
1. ก๊อปไฟล์ `ep01_dorm900.json` ตั้งชื่อใหม่เป็น `ep02_dorm900.json`
2. แก้บทพูดใน `scenes` และชี้ `media` ไปที่ภาพ `.jpg` หรือคลิป AI เคลื่อนไหว `.mp4` (จาก Veo 3.1 / Kling / Hailuo) ได้เลย
3. เรนเดอร์ตอนใหม่:
   ```bash
   python render_drama_episode.py ep02_dorm900.json --ratio 16:9
   ```
4. รวมหลายตอนเป็น **Full Movie ยาวลง YouTube** ในคำสั่งเดียว:
   ```bash
   python render_drama_episode.py --merge-full-movie output/ep01_dorm900_16x9_youtube.mp4 output/ep02_dorm900_16x9_youtube.mp4 -o output/หอพักลุงมั่น_FULL_MOVIE.mp4
   ```
