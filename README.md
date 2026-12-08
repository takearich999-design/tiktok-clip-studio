# 🎬 TikTok Shop Clip Studio (9:16)

เว็บแอปสตูดิโอตัดต่อและประกอบคลิปสั้นแนวตั้ง **9:16** สำหรับขายของปักตะกร้า **TikTok Shop** โดยเฉพาะ เปิดใช้งานผ่านเบราว์เซอร์ได้ทันทีทั้งบนคอมพิวเตอร์และมือถือ

🔗 **Live Web App (GitHub Pages):** [https://takearich999-design.github.io/tiktok-clip-studio/](https://takearich999-design.github.io/tiktok-clip-studio/)  
🔗 **GitHub Repository:** [https://github.com/takearich999-design/tiktok-clip-studio](https://github.com/takearich999-design/tiktok-clip-studio)

---

## ✨ ฟีเจอร์หลัก
- **ประกอบคลิปหลายฉาก (Storyboard 9:16):** ลากวางรูปสินค้า (`.jpg`, `.png`, `.webp`) และคลิปวิดีโอ (`.mp4`, `.webm`) ได้หลายฉาก พร้อมสลับลำดับ คัดลอก และตัดช่วงเวลา (Trim)
- **สูตรชุดคลิปขายดี 1 คลิก:** โครงสร้าง `HOOK ➔ DEMO ➔ PROOF ➔ CTA` พร้อมข้อความและแคปชันสำหรับหมวดสัตว์เลี้ยง, ของใช้แก้ปัญหาในบ้าน, และอาหาร/ขนม
- **เอฟเฟกต์ภาพ & ข้อความตัดคำไทยอัตโนมัติ:** Ken Burns (ซูมเข้า/ออก/แพน/Punch), โหมด Fit + พื้นหลังเบลอสำหรับภาพแนวนอน/สี่เหลี่ยม, ทรานซิชัน (Cut / Fade / Flash / Slide Up), และตัดบรรทัดภาษาไทยด้วย `Intl.Segmenter`
- **ป้ายชี้ตะกร้าเหลืองแอนิเมชัน + กรอบ TikTok Safe Zone:** วางตำแหน่งป้ายชี้ตะกร้าเหนือปุ่มตะกร้าจริง และเปิดดูกรอบกันข้อความโดนปุ่มขวา/แถบล่างบัง (กรอบจะถูกซ่อนอัตโนมัติตอนส่งออก)
- **ตัวตรวจกฎ TikTok Shop แบบเรียลไทม์:** เตือนทันทีหากเผลอพิมพ์ราคา/สกุลเงิน, คำเคลมเกินจริง (`100%`, `หายขาด`) หรือคำชวนออกนอกแอป
- **ผสมเสียง + ส่งออกวิดีโอ 9:16 จริง:** อัปโหลดเพลง/เสียงพากย์ หรือใช้บีตสังเคราะห์ไม่มีลิขสิทธิ์ แล้วเรนเดอร์ดาวน์โหลดเป็น `.mp4` (บน Chrome/Edge/Safari รุ่นใหม่) หรือ `.webm` ความละเอียด `720×1280` / `1080×1920`

## 💻 วิธีรันในเครื่อง (Local Development)
เปิดไฟล์ `index.html` ใน Google Chrome หรือ Microsoft Edge ได้ทันที หรือรันผ่านคำสั่ง:

```bash
git clone https://github.com/takearich999-design/tiktok-clip-studio.git
cd tiktok-clip-studio
npx serve .
```
