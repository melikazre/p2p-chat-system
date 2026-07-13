# گزارش پروژه پایانی - سیستم چت Peer-to-Peer

**درس:** شبکه‌های کامپیوتری  
**دانشگاه:** صنعتی امیرکبیر (پلی‌تکنیک تهران)  
**نیمسال:** پاییز 1404

---

## فهرست مطالب

1. [معرفی پروژه](#1-معرفی-پروژه)
2. [معماری سیستم](#2-معماری-سیستم)
3. [پیاده‌سازی فاز اول](#3-پیادهسازی-فاز-اول)
4. [پیاده‌سازی فاز دوم](#4-پیادهسازی-فاز-دوم)
5. [ویژگی‌های پیاده‌سازی شده](#5-ویژگیهای-پیادهسازی-شده)
6. [تست و اعتبارسنجی](#6-تست-و-اعتبارسنجی)
7. [Docker و مجازی‌سازی](#7-docker-و-مجازیسازی)
8. [نتیجه‌گیری](#8-نتیجهگیری)

---

## 1. معرفی پروژه

### 1.1 هدف
پیاده‌سازی یک سیستم چت Peer-to-Peer که در آن:
- کاربران با HTTP به سرور مرکزی (STUN) متصل می‌شوند
- اطلاعات شبکه‌ای را ثبت می‌کنند
- به صورت مستقیم با TCP به یکدیگر متصل شده و پیام رد و بدل می‌کنند

### 1.2 مزایای P2P
- سرعت بالا در تبادل پیام (Real-time)
- کاهش بار سرور مرکزی
- مناسب برای سیستم‌های بی‌درنگ
- حریم خصوصی بهتر (اتصال مستقیم)

### 1.3 چالش‌های P2P
- یافتن آدرس همتاها
- مدیریت NAT traversal
- هماهنگی اتصالات
- مدیریت وضعیت آنلاین/آفلاین

---

## 2. معماری سیستم

### 2.1 اجزای سیستم

#### STUN Server (Session Traversal Utilities for NAT)
- **تکنولوژی:** Flask (Python)
- **پروتکل:** HTTP/JSON
- **پورت:** 8000
- **وظایف:**
  - ثبت‌نام همتاها
  - ذخیره IP و Port
  - ارائه لیست همتاها
  - مدیریت اطلاعات شبکه

#### Peer (همتا)
- **تکنولوژی:** Socket Programming (Python)
- **پروتکل‌ها:** HTTP (برای STUN) + TCP (برای چت)
- **پورت:** 5000-5100 (قابل تنظیم)
- **قابلیت‌ها:**
  - Client و Server همزمان
  - ارسال و دریافت پیام
  - مدیریت اتصالات

### 2.2 فلوچارت ارتباطات

```
┌──────────────────────────────────────────────────────────┐
│                    فاز 1: ثبت‌نام                        │
└──────────────────────────────────────────────────────────┘

    Peer A                STUN Server              Peer B
      │                        │                      │
      │──POST /register────>   │                      │
      │<─────201 Created───────│                      │
      │                        │<──POST /register─────│
      │                        │─────201 Created────> │
      │                        │                      │

┌──────────────────────────────────────────────────────────┐
│                 فاز 2: کشف همتاها                        │
└──────────────────────────────────────────────────────────┘

    Peer A                STUN Server              Peer B
      │                        │                      │
      │───GET /peers───────>   │                      │
      │<──200 OK (list)────────│                      │
      │                        │                      │
      │─GET /peerinfo?user=B─> │                      │
      │<──200 OK (B's info)────│                      │
      │                        │                      │

┌──────────────────────────────────────────────────────────┐
│              فاز 3: اتصال مستقیم TCP                      │
└──────────────────────────────────────────────────────────┘

    Peer A                                         Peer B
      │                                              │
      │──TCP Connect (call_request)───────────────> │
      │<──────call_response (accepted)──────────────│
      │                                              │
      │═══════════ TCP Connection ═════════════════ │
      │                                              │
      │──────────message (Hello!)────────────────>  │
      │<─────────message (Hi there!)────────────────│
      │                                              │
```

---

## 3. پیاده‌سازی فاز اول

### 3.1 STUN Server - Endpoints

#### POST /register
```json
Request:
{
  "username": "alice",
  "ip": "192.168.1.100",
  "port": 5001
}

Response (201 Created):
{
  "message": "Peer registered successfully",
  "username": "alice"
}
```

**ویژگی‌ها:**
- Validation ورودی‌ها
- بررسی منحصر به فرد بودن username
- ذخیره timestamp ثبت‌نام
- بازگشت کد HTTP مناسب (200/201)

#### GET /peers
```json
Response (200 OK):
{
  "peers": [
    {
      "username": "alice",
      "ip": "192.168.1.100",
      "port": 5001,
      "status": "online"
    },
    {
      "username": "bob",
      "ip": "192.168.1.101",
      "port": 5002,
      "status": "online"
    }
  ],
  "count": 2
}
```

**ویژگی‌ها:**
- لیست کامل همتاهای آنلاین
- اطلاعات IP و Port
- وضعیت آنلاین

#### GET /peerinfo?username=alice
```json
Response (200 OK):
{
  "username": "alice",
  "ip": "192.168.1.100",
  "port": 5001,
  "status": "online",
  "registered_at": "2025-01-19T10:30:00"
}
```

**ویژگی‌ها:**
- جستجو بر اساس username
- اطلاعات کامل یک همتا
- خطای 404 برای همتای ناموجود

### 3.2 ساختار داده

```python
peers_database = {
    "alice": {
        "ip": "192.168.1.100",
        "port": 5001,
        "registered_at": "2025-01-19T10:30:00",
        "status": "online"
    },
    "bob": {
        "ip": "192.168.1.101",
        "port": 5002,
        "registered_at": "2025-01-19T10:31:00",
        "status": "online"
    }
}
```

### 3.3 کدهای پاسخ HTTP

| کد | وضعیت | کاربرد |
|----|-------|--------|
| 200 | OK | بازگشت موفق داده‌ها |
| 201 | Created | ثبت‌نام موفق |
| 400 | Bad Request | داده‌های ورودی نامعتبر |
| 404 | Not Found | همتا پیدا نشد |
| 500 | Internal Server Error | خطای سرور |

---

## 4. پیاده‌سازی فاز دوم

### 4.1 معماری TCP

هر Peer همزمان:
- **TCP Server:** منتظر اتصالات ورودی
- **TCP Client:** اتصال به همتاهای دیگر

### 4.2 پروتکل پیام‌ها

#### Call Request
```json
{
  "type": "call_request",
  "username": "alice"
}
```

#### Call Response
```json
{
  "type": "call_response",
  "accepted": true,
  "username": "bob"
}
```

#### Message
```json
{
  "type": "message",
  "from": "alice",
  "content": "Hello Bob!",
  "timestamp": 1705660800.123
}
```

#### Disconnect
```json
{
  "type": "disconnect",
  "username": "alice"
}
```

### 4.3 فرآیند اتصال

1. **Discovery:** Alice لیست همتاها را از STUN می‌گیرد
2. **Selection:** Alice، Bob را انتخاب می‌کند
3. **Lookup:** Alice اطلاعات Bob را از STUN می‌گیرد
4. **Connect:** Alice به TCP Server Bob متصل می‌شود
5. **Request:** Alice درخواست چت می‌فرستد
6. **Accept/Reject:** Bob تصمیم می‌گیرد
7. **Chat:** در صورت قبول، چت شروع می‌شود

### 4.4 مدیریت خطا

- **Connection Timeout:** 10 ثانیه
- **Socket Timeout:** 1 ثانیه (برای check کردن is_running)
- **Graceful Shutdown:** ارسال پیام disconnect قبل از بستن
- **Exception Handling:** Try-catch در تمام توابع شبکه
- **Logging:** ثبت تمام رویدادها و خطاها

---

## 5. ویژگی‌های پیاده‌سازی شده

### 5.1 الزامات فاز اول ✅

- [x] STUN Server با Flask
- [x] Endpoint /register با POST
- [x] Endpoint /peers با GET
- [x] Endpoint /peerinfo با GET
- [x] پروتکل JSON
- [x] کدهای پاسخ صحیح
- [x] Validation ورودی‌ها
- [x] ذخیره‌سازی در حافظه

### 5.2 الزامات فاز دوم ✅

- [x] TCP Server در هر Peer
- [x] TCP Client در هر Peer
- [x] ارسال درخواست اتصال
- [x] پذیرش/رد درخواست
- [x] چت Real-time
- [x] مدیریت قطع اتصال
- [x] مدیریت خطاها
- [x] رابط کاربری CLI

### 5.3 ویژگی‌های اضافی (امتیازی) ✅

- [x] Thread-safe implementation
- [x] Concurrent connections support
- [x] Health check endpoint
- [x] Unregister endpoint
- [x] Comprehensive logging
- [x] Detailed error messages
- [x] Docker support (Dockerfile + docker-compose)
- [x] Automated testing script
- [x] Complete documentation

### 5.4 ویژگی‌های قابل توسعه

- [ ] File transfer
- [ ] GUI (Graphical User Interface)
- [ ] Redis integration
- [ ] End-to-end encryption
- [ ] Group chat
- [ ] Message history
- [ ] NAT traversal با STUN/TURN

---

## 6. تست و اعتبارسنجی

### 6.1 تست‌های خودکار

فایل `tests/test_stun_server.py` شامل 7 تست:

1. **Health Check** - بررسی وضعیت سرور
2. **Peer Registration** - ثبت‌نام چند همتا
3. **Get All Peers** - دریافت لیست کامل
4. **Get Peer Info** - دریافت اطلاعات خاص
5. **Non-existent Peer** - بررسی خطای 404
6. **Invalid Registration** - بررسی validation
7. **Peer Unregistration** - حذف همتا

### 6.2 نتایج تست

```
============================================================
  TEST SUMMARY
============================================================
✅ PASSED: Health Check
✅ PASSED: Peer Registration
✅ PASSED: Get All Peers
✅ PASSED: Get Peer Info
✅ PASSED: Non-existent Peer
✅ PASSED: Invalid Registration
✅ PASSED: Peer Unregistration
============================================================
  Results: 7/7 tests passed
============================================================
```

### 6.3 تست دستی

**سناریو 1: چت بین دو کاربر**
- راه‌اندازی STUN Server
- اجرای Peer Alice
- اجرای Peer Bob
- Alice به Bob متصل می‌شود
- تبادل پیام
- قطع ارتباط

**سناریو 2: همتای ناموجود**
- Alice سعی می‌کند به Charlie متصل شود
- سیستم خطای مناسب نشان می‌دهد

**سناریو 3: قطع اتصال ناگهانی**
- در حین چت، یکی از Peer ها قطع می‌شود
- طرف دیگر متوجه قطع ارتباط می‌شود
- پیام مناسب نمایش داده می‌شود

---

## 7. Docker و مجازی‌سازی

### 7.1 مزایای Docker در این پروژه

1. **ایزولاسیون کامل:** هر کانتینر مستقل است
2. **شبیه‌سازی شبکه:** ایجاد شبکه مجازی P2P
3. **قابل حمل بودن:** اجرا در هر محیطی
4. **مدیریت آسان:** با docker-compose
5. **تست آسان:** ایجاد چند peer به سرعت

### 7.2 ساختار Docker

```
docker-compose.yml
├── stun-server (1 instance)
│   └── Port: 8000
├── peer-alice (optional)
│   └── Port: 5001
└── peer-bob (optional)
    └── Port: 5002

Network: p2p-network (172.20.0.0/16)
```

### 7.3 دستورات Docker

```bash
# Build
docker-compose build

# Start STUN Server
docker-compose up stun-server

# Start Peers
docker-compose run --rm peer-alice
docker-compose run --rm peer-bob

# Stop all
docker-compose down
```

---

## 8. نتیجه‌گیری

### 8.1 دستاوردها

✅ **پیاده‌سازی کامل فاز 1 و 2**
- STUN Server کامل با تمام endpoint ها
- Peer client با قابلیت Server و Client همزمان
- چت Real-time با TCP
- مدیریت کامل خطاها

✅ **ویژگی‌های اضافی**
- Docker support
- Automated testing
- Comprehensive documentation
- Thread-safe implementation

✅ **کیفیت کد**
- Clean code principles
- Error handling جامع
- Logging دقیق
- Type hints (Python 3.8+)

### 8.2 درس‌های آموخته شده

1. **Protocol Design:** طراحی پروتکل JSON برای ارتباط
2. **Socket Programming:** کار با TCP سوکت‌ها
3. **Concurrency:** استفاده از threading
4. **Error Handling:** مدیریت خطاهای شبکه
5. **API Design:** طراحی REST API با Flask
6. **Testing:** نوشتن تست‌های خودکار

### 8.3 چالش‌ها و راه‌حل‌ها

| چالش | راه‌حل |
|------|--------|
| همزمانی اتصالات | استفاده از threading |
| مدیریت timeout | Socket timeout + تست‌های دوره‌ای |
| قطع ناگهانی | Graceful shutdown + exception handling |
| دیباگ شبکه | Logging جامع |

### 8.4 امکانات توسعه

**کوتاه‌مدت:**
- پشتیبانی از ارسال فایل
- رابط گرافیکی با Tkinter/PyQt
- استفاده از Redis برای persistence

**بلندمدت:**
- رمزنگاری end-to-end
- چت گروهی
- Video/Voice chat با WebRTC
- Mobile app (React Native)
- NAT traversal کامل با STUN/TURN

### 8.5 نتیجه نهایی

این پروژه نشان می‌دهد که:
- معماری P2P برای Real-time messaging مناسب است
- ترکیب HTTP (برای مدیریت) و TCP (برای داده) موثر است
- STUN Server نقش مهمی در کشف همتاها دارد
- Docker برای توسعه و تست بسیار مفید است

---

## منابع

1. Flask Documentation: https://flask.palletsprojects.com/
2. Python Socket Programming: https://docs.python.org/3/library/socket.html
3. HTTP Status Codes: https://developer.mozilla.org/en-US/docs/Web/HTTP/Status
4. Docker Documentation: https://docs.docker.com/
5. RFC 5389 - STUN Protocol: https://tools.ietf.org/html/rfc5389

---

**تاریخ:** 19 ژانویه 2026  
**زبان برنامه‌نویسی:** Python 3.9+  
**تکنولوژی‌ها:** Flask, Socket, Threading, Docker  
**خطوط کد:** ~800 lines
