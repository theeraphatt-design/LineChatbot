# 📋 LINE Task Reminder Bot
# ระบบแจ้งเตือนงานและกำหนดการผ่าน LINE

ระบบ LINE Chatbot สำหรับจัดการงานและแจ้งเตือนกำหนดการ พร้อมระบบจัดลำดับความสำคัญอัตโนมัติ
และแจ้งเตือนหลายระดับตามความเร่งด่วน

---

## ✨ ฟีเจอร์หลัก

- **จัดการงาน** — เพิ่ม / ดู / แก้ไข / ลบ / ทำเสร็จ ผ่านการพิมพ์ข้อความ
- **จัดลำดับความสำคัญอัตโนมัติ** — ระบบจะวิเคราะห์ความเร่งด่วนจากเวลาที่เหลือ
- **แจ้งเตือนหลายระดับ** — 🔴 ด่วนมาก / 🟠 ด่วน / 🟡 ใกล้ถึงกำหนด / 🟢 ปกติ
- **Push Notification อัตโนมัติ** — แจ้งเตือนล่วงหน้า 1 วัน, 3 ชม., 1 ชม., 30 นาที, 15 นาที
- **Flex Message** — UI สวยงาม อ่านง่าย พร้อมปุ่มกดโต้ตอบ
- **รองรับภาษาไทย** — พิมพ์คำสั่งเป็นภาษาไทยได้ทั้งหมด

---

## 📱 คำสั่งที่ใช้ได้

| คำสั่งเต็ม | คำสั่งย่อ | คำอธิบาย | ตัวอย่าง |
|------------|----------|---------|---------|
| เพิ่มงาน | เพิ่ม | บันทึกงานใหม่ | `เพิ่ม ส่งรายงาน วันศุกร์ 18:00` |
| งานวันนี้ | ดู | แสดงงานวันนี้ | `ดู` |
| งานทั้งหมด | ทั้งหมด | แสดงงานทั้งหมด | `ทั้งหมด` |
| ลบงาน | ลบ | ลบงานที่เลือก | `ลบ 3` |
| แก้ไขงาน | แก้ | แก้ไขชื่อ/เวลา | `แก้ 2 ชื่อ ประชุมทีม` |
| เสร็จแล้ว | เสร็จ | ทำเครื่องหมายเสร็จ | `เสร็จ 1` |
| ช่วยเหลือ | เมนู | แสดงคู่มือ | `เมนู` |

### ตัวอย่างการเพิ่มงาน

```
เพิ่ม ส่งรายงาน พรุ่งนี้ 18:00
เพิ่ม ประชุมทีม วันศุกร์ 10:00
เพิ่ม ส่งงาน วันนี้ 15:00
เพิ่ม นัดหมอ 25/12/2025 14:30
เพิ่ม ส่งการบ้าน 2025-12-25 09:00
```

### ตัวอย่างการแก้ไข

```
แก้ 1 ชื่อ ส่งรายงานฉบับแก้ไข
แก้ 1 เวลา พรุ่งนี้ 14:00
แก้ 1 ส่งรายงานใหม่ มะรืน 10:00
```

---

## 🔔 ระดับการแจ้งเตือน

| ระดับ | สัญลักษณ์ | เงื่อนไข | ตัวอย่างข้อความ |
|------|----------|---------|---------------|
| ด่วนมาก | 🔴 | ภายใน 1 ชั่วโมง | "อีก 30 นาที จะถึงเวลา ส่งรายงาน" |
| ด่วน | 🟠 | ภายใน 3 ชั่วโมง | "อีก 2 ชั่วโมง จะถึงเวลา ประชุมทีม" |
| ใกล้ถึงกำหนด | 🟡 | ภายใน 1 วัน | "อีก 5 ชั่วโมง จะถึงเวลา ส่งงาน" |
| ปกติ | 🟢 | มากกว่า 1 วัน | - |

### ช่วงเวลาแจ้งเตือน

ระบบจะส่ง Push Notification อัตโนมัติที่:
- ⏰ **24 ชั่วโมง** ก่อนกำหนด
- ⏰ **3 ชั่วโมง** ก่อนกำหนด
- ⏰ **1 ชั่วโมง** ก่อนกำหนด
- ⏰ **30 นาที** ก่อนกำหนด
- ⏰ **15 นาที** ก่อนกำหนด

---

## 🛠️ การติดตั้ง

### ขั้นตอนที่ 1: สร้าง LINE Bot

1. เข้า [LINE Developers Console](https://developers.line.biz/console/)
2. สร้าง Provider ใหม่ (หรือเลือกที่มีอยู่)
3. สร้าง **Messaging API Channel**
4. จดบันทึก:
   - **Channel Secret** (อยู่ใน tab "Basic settings")
   - **Channel Access Token** (อยู่ใน tab "Messaging API" → กด Issue)

### ขั้นตอนที่ 2: ติดตั้งโปรเจกต์

```bash
# Clone โปรเจกต์
git clone <your-repo-url>
cd line-task-bot

# สร้าง Virtual Environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# ติดตั้ง Dependencies
pip install -r requirements.txt

# ตั้งค่า Environment Variables
cp .env.example .env
# แก้ไขไฟล์ .env ใส่ค่า LINE_CHANNEL_ACCESS_TOKEN และ LINE_CHANNEL_SECRET
```

### ขั้นตอนที่ 3: รันแอป

```bash
# Development
python app.py

# Production (ด้วย Gunicorn)
gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 4 app:app
```

### ขั้นตอนที่ 4: ตั้ง Webhook URL

1. ใช้ ngrok เพื่อสร้าง public URL (สำหรับทดสอบ):
   ```bash
   ngrok http 5000
   ```
2. นำ URL ที่ได้ (เช่น `https://xxxx.ngrok.io/callback`) ไปตั้งค่าใน LINE Developers Console:
   - Messaging API → Webhook settings → Webhook URL
   - เปิดใช้ "Use webhook"

---

## 🐳 Deploy ด้วย Docker

```bash
# Build image
docker build -t line-task-bot .

# Run container
docker run -d \
  -p 5000:5000 \
  -e LINE_CHANNEL_ACCESS_TOKEN=your_token \
  -e LINE_CHANNEL_SECRET=your_secret \
  --name task-bot \
  line-task-bot
```

---

## 📁 โครงสร้างโปรเจกต์

```
line-task-bot/
├── app.py                # Flask application + LINE webhook handler
├── config.py             # Configuration & constants
├── database.py           # SQLite database operations (CRUD)
├── message_parser.py     # Thai-language command parser
├── message_formatter.py  # LINE Flex Message builders
├── scheduler.py          # Background notification scheduler
├── requirements.txt      # Python dependencies
├── Dockerfile            # Docker configuration
├── .env.example          # Environment variable template
└── README.md             # Documentation (this file)
```

---

## 🔧 สถาปัตยกรรมระบบ

```
┌─────────────────────────────────────────────────────────────┐
│                      LINE Platform                          │
│                                                             │
│  User ──message──> LINE Server ──webhook──> Flask App       │
│  User <──reply──── LINE Server <──reply──── Flask App       │
│  User <──push───── LINE Server <──push───── Scheduler       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────── Flask App ───────────────────┐
│                                                  │
│  Webhook Handler                                 │
│       │                                          │
│       ▼                                          │
│  Message Parser (Thai NLP)                       │
│       │                                          │
│       ▼                                          │
│  Command Router                                  │
│       │                                          │
│       ├──> Database (SQLite)                     │
│       │                                          │
│       ▼                                          │
│  Flex Message Formatter ──> LINE Reply           │
│                                                  │
│  Background Scheduler                            │
│       │                                          │
│       ├──> Check deadlines every 60s             │
│       ├──> Calculate urgency level               │
│       └──> Push notification via LINE API        │
└──────────────────────────────────────────────────┘
```

---

## 🌐 Deploy บน Cloud (แนะนำ)

### Railway
```bash
# ติดตั้ง Railway CLI
npm install -g @railway/cli

# Login & Deploy
railway login
railway init
railway up
```

### Render
1. สร้าง Web Service ใหม่
2. เชื่อมต่อ GitHub repo
3. ตั้งค่า:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 4 app:app`
4. เพิ่ม Environment Variables

### Heroku
```bash
heroku create your-task-bot
heroku config:set LINE_CHANNEL_ACCESS_TOKEN=your_token
heroku config:set LINE_CHANNEL_SECRET=your_secret
git push heroku main
```

---

## ⚙️ ปรับแต่งระบบ

### เปลี่ยนช่วงเวลาแจ้งเตือน
แก้ไขใน `config.py`:
```python
REMINDER_INTERVALS_MINUTES = [
    1440,   # 1 วัน
    180,    # 3 ชั่วโมง
    60,     # 1 ชั่วโมง
    30,     # 30 นาที
    15,     # 15 นาที
]
```

### เปลี่ยนระดับความเร่งด่วน
แก้ไขใน `config.py`:
```python
NOTIFICATION_LEVELS = {
    "critical": {"threshold_minutes": 60},   # ปรับเวลาตามต้องการ
    "urgent":   {"threshold_minutes": 180},
    ...
}
```

---

## 📝 License

MIT License
