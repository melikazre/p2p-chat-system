# راهنمای سریع استفاده از سیستم P2P Chat

## نصب و راه‌اندازی اولیه

### گام 1: نصب وابستگی‌ها
```bash
cd p2p-chat-system
pip install -r requirements.txt
```

## روش 1: اجرای مستقیم (بدون Docker)

### گام 2: راه‌اندازی STUN Server
در یک ترمینال:
```bash
cd stun_server
python app.py
```

خروجی مورد انتظار:
```
* Running on http://0.0.0.0:8000
INFO:__main__:Starting STUN Server on port 8000
```

### گام 3: تست سرور
در ترمینال دیگر:
```bash
python tests/test_stun_server.py
```

### گام 4: راه‌اندازی Peer اول (Alice)
در ترمینال جدید:
```bash
cd peer
python client.py alice http://localhost:8000 5001
```

### گام 5: راه‌اندازی Peer دوم (Bob)
در ترمینال جدید:
```bash
cd peer
python client.py bob http://localhost:8000 5002
```

### گام 6: شروع چت
در ترمینال Alice:
1. انتخاب گزینه `1` برای مشاهده لیست همتاها
2. انتخاب گزینه `2` برای اتصال
3. وارد کردن `bob` به عنوان نام کاربری
4. شروع تایپ پیام‌ها

## روش 2: اجرای با Docker

### راه‌اندازی STUN Server با Docker:
```bash
docker-compose up stun-server
```

### راه‌اندازی Peer با Docker:
```bash
# Terminal 1 - Alice
docker-compose run --rm -e USERNAME=alice -e TCP_PORT=5001 peer-alice

# Terminal 2 - Bob  
docker-compose run --rm -e USERNAME=bob -e TCP_PORT=5002 peer-bob
```

## دستورات مفید

### تست API با curl:

**ثبت‌نام یک peer:**
```bash
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test","ip":"192.168.1.1","port":5000}'
```

**دریافت لیست همتاها:**
```bash
curl http://localhost:8000/peers | jq
```

**دریافت اطلاعات یک همتا:**
```bash
curl "http://localhost:8000/peerinfo?username=alice" | jq
```

**Health check:**
```bash
curl http://localhost:8000/health | jq
```

## نکات مهم

1. **ترتیب راه‌اندازی:** حتماً ابتدا STUN Server را اجرا کنید
2. **پورت‌های منحصر به فرد:** هر peer باید پورت TCP منحصر به فرد داشته باشد
3. **خروج از چت:** برای خروج از چت `quit` یا `exit` تایپ کنید
4. **خروج از برنامه:** در منوی اصلی گزینه `3` را انتخاب کنید

## عیب‌یابی

### STUN Server اجرا نمی‌شود:
- بررسی کنید پورت 8000 آزاد باشد: `lsof -i :8000`
- در صورت اشغال بودن: `kill -9 <PID>`

### Peer متصل نمی‌شود:
- بررسی کنید STUN Server در حال اجرا باشد
- URL صحیح STUN Server را وارد کرده باشید
- Firewall پورت TCP را مسدود نکرده باشد

### پیام‌ها ارسال نمی‌شوند:
- بررسی کنید هر دو peer آنلاین باشند
- اتصال شبکه را بررسی کنید
- لاگ‌های خطا را مشاهده کنید

## ساختار فایل‌ها

```
p2p-chat-system/
├── stun_server/
│   └── app.py                  # STUN Server
├── peer/
│   └── client.py               # Peer Client
├── tests/
│   └── test_stun_server.py     # Test Script
├── docs/
│   └── quickstart-fa.md        # This file
├── docker/
│   ├── stun.Dockerfile
│   └── peer.Dockerfile
├── requirements.txt
├── README.md
└── docker-compose.yml
```

## مثال کامل

```bash
# Terminal 1: STUN Server
cd p2p-chat-system/stun_server
python app.py

# Terminal 2: Test
cd p2p-chat-system
python tests/test_stun_server.py

# Terminal 3: Alice
cd p2p-chat-system/peer
python client.py alice http://localhost:8000 5001
# در منو: 1 → 2 → bob

# Terminal 4: Bob
cd p2p-chat-system/peer
python client.py bob http://localhost:8000 5002
# پس از دریافت تماس: yes
# شروع چت!
```

## مشکلات رایج و راه‌حل‌ها

| مشکل | راه‌حل |
|------|--------|
| `Connection refused` | STUN Server را اجرا کنید |
| `Address already in use` | پورت دیگری انتخاب کنید |
| `Module not found` | `pip install -r requirements.txt` |
| Peer پیدا نمی‌شود | بررسی کنید ثبت‌نام شده باشد |

## منابع بیشتر

- [README.md](../README.md) - مستندات کامل (انگلیسی)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Python Socket Programming](https://docs.python.org/3/library/socket.html)

---

**موفق باشید! 🚀**
