import threading
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import Optional
import sqlite3
import os
import psycopg2

DATABASE_URL = os.environ.get("DATABASE_URL")

class CloudCursor:
    def __init__(self, cur, is_pg):
        self.cur = cur
        self.is_pg = is_pg

    def execute(self, sql, params=None):
        if self.is_pg:
            sql = sql.replace("?", "%s")
            sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
            sql = sql.replace("INSERT OR IGNORE INTO sayt_sozlamalari VALUES (%s, %s)",
                              "INSERT INTO sayt_sozlamalari (kalit, qiymat) VALUES (%s, %s) ON CONFLICT (kalit) DO NOTHING")
            sql = sql.replace("INSERT OR REPLACE INTO sayt_sozlamalari (kalit, qiymat) VALUES (%s, %s)",
                              "INSERT INTO sayt_sozlamalari (kalit, qiymat) VALUES (%s, %s) ON CONFLICT (kalit) DO UPDATE SET qiymat = EXCLUDED.qiymat")
        if params is not None:
            return self.cur.execute(sql, params)
        return self.cur.execute(sql)

    def fetchone(self):
        return self.cur.fetchone()

    def fetchall(self):
        return self.cur.fetchall()

class CloudConn:
    def __init__(self):
        self.is_pg = bool(DATABASE_URL)
        if self.is_pg:
            self.conn = psycopg2.connect(DATABASE_URL)
        else:
            self.conn = sqlite3.connect("smartcleaning.db")

    def cursor(self):
        return CloudCursor(self.conn.cursor(), self.is_pg)

    def commit(self):
        self.conn.commit()

    def close(self):
        self.conn.close()
import random
import urllib.request
import urllib.parse

BOT_TOKEN = "9290495532:AAGjaXESjDN38OSrZsWVKGvcnDxEg5jQoxI"
CHAT_ID = "8772165024"

def telegramga_yuborish(matn: str):
    def yubor():
        try:
            url = "https://" + "api.telegram.org/bot9290495532:AAGjaXESjDN38OSrZsWVKGvcnDxEg5jQoxI/sendMessage"
            data = urllib.parse.urlencode({"chat_id": "8772165024", "text": matn}).encode("utf-8")
            res = urllib.request.urlopen(url, data=data, timeout=10)
            print("✅ Telegram javobi:", res.read().decode())
        except Exception as e:
            print("❌ Telegram xatosi:", e)
    threading.Thread(target=yubor, daemon=True).start()
     
app = FastAPI(title="SmartCleaning To'liq SRS Backend API")
app = FastAPI(title="SmartCleaning To'liq SRS Backend API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
DB_NAME = "smartcleaning.db"
def init_db():
    conn = CloudConn()
    c = conn.cursor()
    pk = "SERIAL PRIMARY KEY" if conn.is_pg else "INTEGER PRIMARY KEY AUTOINCREMENT"

    c.execute(f'''CREATE TABLE IF NOT EXISTS foydalanuvchilar (
        id {pk}, ism TEXT, telefon TEXT UNIQUE, rol TEXT, lavozim TEXT, login TEXT UNIQUE, parol TEXT
    )''')
    c.execute(f'''CREATE TABLE IF NOT EXISTS klinerlar (
        id {pk}, ism TEXT, reyting REAL, tajriba TEXT
    )''')
    c.execute(f'''CREATE TABLE IF NOT EXISTS xizmatlar (
        id {pk}, nomi TEXT, tarif REAL, rasm TEXT DEFAULT '1.jpg'
    )''')
    c.execute(f'''CREATE TABLE IF NOT EXISTS buyurtmalar (
        id {pk}, mijoz_ismi TEXT, mijoz_telefon TEXT, kliner_id INTEGER, xizmat_id INTEGER,
        maydon REAL, sana_vaqt TEXT, manzil TEXT, narx REAL, holat TEXT
    )''')

    c.execute("SELECT COUNT(*) FROM foydalanuvchilar")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO foydalanuvchilar (ism, telefon, rol, lavozim, login, parol) VALUES (?, ?, ?, ?, ?, ?)",
                  ("Bosh Admin", "+998901234567", "Admin", "Direktor", "Muslimmm", "Muslimmm1"))
        c.execute("INSERT INTO foydalanuvchilar (ism, telefon, rol, lavozim, login, parol) VALUES (?, ?, ?, ?, ?, ?)",
                  ("Sardor Menejer", "+998901112233", "Menejer", "Katta menejer", "menejer", "12345"))
        c.execute("INSERT INTO foydalanuvchilar (ism, telefon, rol, lavozim, login, parol) VALUES (?, ?, ?, ?, ?, ?)",
                  ("Dilshod Operator", "+998904445566", "Operator", "Operator", "operator", "12345"))

    c.execute("SELECT COUNT(*) FROM klinerlar")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO klinerlar (ism, reyting, tajriba) VALUES (?, ?, ?)", ("Malika Karimova", 4.9, "5 yil"))
        c.execute("INSERT INTO klinerlar (ism, reyting, tajriba) VALUES (?, ?, ?)", ("Aziza Rustamova", 4.8, "3 yil"))
        c.execute("INSERT INTO klinerlar (ism, reyting, tajriba) VALUES (?, ?, ?)", ("Dilnoza Sobirova", 4.7, "4 yil"))

    c.execute("SELECT COUNT(*) FROM xizmatlar")
    if c.fetchone()[0] == 0:
        bosh_xizmatlar = [
            ("Ofis binolarini tozalash", 15000, "1.jpg"),
            ("Fasad va quyosh panellari", 25000, "2.jpg"),
            ("Mebelni chuqur tozalash", 60000, "3.jpg"),
            ("Jamoaviy kompleks klining", 20000, "4.jpg"),
            ("Oshxona va xonadon kliningi", 18000, "5.jpg"),
            ("Yumshoq mebel kimyoviy yuvish", 80000, "6.jpg"),
            ("Ta'mirdan keyingi tozalash", 28000, "7.jpg"),
            ("Parda va jalyuzi yuvish", 50000, "8.jpg")
        ]
        for nom, tar, rsm in bosh_xizmatlar:
            c.execute("INSERT INTO xizmatlar (nomi, tarif, rasm) VALUES (?, ?, ?)", (nom, tar, rsm))

    conn.commit()
    conn.close()
init_db()
class SmsSorash(BaseModel):
    telefon: str

class SmsTasdiqlash(BaseModel):
    telefon: str
    kod: str
    ism: Optional[str] = "Mijoz"

class XodimKirish(BaseModel):
    login: str
    parol: str

class BuyurtmaIn(BaseModel):
    mijoz_ismi: str
    mijoz_telefon: str
    kliner_id: int
    xizmat_id: int
    maydon: float
    sana_vaqt: str
    manzil: str
    yaratuvchi_rol: str = "Mijoz"

class BahoIn(BaseModel):
    ball: int
    izoh: Optional[str] = ""

@app.post("/auth/sms-yuborish", tags=["1. Kirish (Auth)"])
def sms_yuborish(data: SmsSorash):
    kod = str(random.randint(1000, 9999))
    conn = sqlite3.connect(DB_NAME)
    conn.execute("REPLACE INTO sms_kodlar (telefon, kod, yaratilgan_vaqt) VALUES (?, ?, ?)", (data.telefon, kod, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    telegramga_yuborish(f"рџ§№ SmartCleaning\nрџ“ћ Raqam: {data.telefon}\nрџ”ђ Tasdiqlash kodi: {kod}\nвЏі Kod 2 daqiqa amal qiladi.")
    
    return {"xabar": "Tasdiqlash kodi Telegram botingizga yuborildi!", "test_uchun_kod": kod}


@app.post("/auth/sms-kirish", tags=["1. Kirish (Auth)"])
def sms_kirish(data: SmsTasdiqlash):
    conn = sqlite3.connect(DB_NAME)
    row = conn.execute("SELECT kod, yaratilgan_vaqt FROM sms_kodlar WHERE telefon = ?", (data.telefon,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(400, "Avval SMS-kod so'rang")
    saqlangan_kod, vaqt_str = row
    if datetime.now() - datetime.fromisoformat(vaqt_str) > timedelta(minutes=2):
        conn.close()
        raise HTTPException(400, "Kod eskirgan (2 daqiqadan oshdi), yangi kod so'rang")
    if data.kod != saqlangan_kod:
        conn.close()
        raise HTTPException(400, "Kod noto'g'ri")
    user = conn.execute("SELECT id, ism, rol FROM foydalanuvchilar WHERE telefon = ?", (data.telefon,)).fetchone()
    if not user:
        conn.execute("INSERT INTO foydalanuvchilar (ism, telefon, rol) VALUES (?, ?, ?)", (data.ism, data.telefon, "Mijoz"))
        conn.commit()
        user = conn.execute("SELECT id, ism, rol FROM foydalanuvchilar WHERE telefon = ?", (data.telefon,)).fetchone()
    conn.close()
    return {"xabar": "Tizimga muvaffaqiyatli kirdingiz", "user": {"id": user[0], "ism": user[1], "rol": user[2]}}

@app.post("/auth/xodim-kirish", tags=["1. Kirish (Auth)"])
def xodim_kirish(data: XodimKirish):
    conn = sqlite3.connect(DB_NAME)
    user = conn.execute("SELECT id, ism, rol FROM foydalanuvchilar WHERE login = ? AND parol = ?", (data.login, data.parol)).fetchone()
    conn.close()
    if not user:
        raise HTTPException(401, "Login yoki parol noto'g'ri")
    return {"xabar": "Xush kelibsiz", "user": {"id": user[0], "ism": user[1], "rol": user[2]}}

@app.get("/xizmatlar", tags=["2. Mijoz & Buyurtmalar"])
def xizmatlar():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    res = [dict(r) for r in conn.execute("SELECT * FROM xizmatlar").fetchall()]
    conn.close()
    return res

@app.get("/klinerlar", tags=["2. Mijoz & Buyurtmalar"])
def klinerlar():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    res = [dict(r) for r in conn.execute("SELECT * FROM klinerlar WHERE tatil = 0 ORDER BY reyting DESC").fetchall()]
    conn.close()
    return res

@app.get("/narx-hisoblash", tags=["2. Mijoz & Buyurtmalar"])
def narx_hisoblash(xizmat_id: int, maydon: float, qoshimcha: float = 0):
    if maydon <= 0:
        raise HTTPException(400, "Maydon 0 dan katta bo'lishi kerak")
    conn = sqlite3.connect(DB_NAME)
    xizmat = conn.execute("SELECT nomi, tarif FROM xizmatlar WHERE id = ?", (xizmat_id,)).fetchone()
    conn.close()
    if not xizmat:
        raise HTTPException(404, "Xizmat topilmadi")
    return {"xizmat": xizmat[0], "maydon": maydon, "jami_narx": (xizmat[1] * maydon) + qoshimcha}
@app.post("/buyurtmalar", tags=["2. Mijoz & Buyurtmalar"])
@app.post("/buyurtmalar")
def buyurtma_berish(data: BuyurtmaIn):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT tarif FROM xizmatlar WHERE id = ?", (data.xizmat_id,))
    row = c.fetchone()
    tarif = row[0] if row else 15000
    narx = tarif * data.maydon
    c.execute(
        "INSERT INTO buyurtmalar (mijoz_ismi, mijoz_telefon, kliner_id, xizmat_id, maydon, sana_vaqt, manzil, narx, holat) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (data.mijoz_ismi, data.mijoz_telefon, data.kliner_id, data.xizmat_id, data.maydon, data.sana_vaqt, data.manzil, narx, "Biriktirildi")
    )
    conn.commit()
    conn.close()
    telegramga_yuborish(f"🆕 Yangi buyurtma!\n👤 Mijoz: {data.mijoz_ismi} ({data.mijoz_telefon})\n📍 Manzil: {data.manzil}\n💰 Summa: {narx:,.0f} UZS")
    return {"xabar": "Buyurtmangiz muvaffaqiyatli qabul qilindi!"}
@app.delete("/buyurtmalar/{buyurtma_id}", tags=["2. Mijoz & Buyurtmalar"])
def buyurtmani_bekor_qilish(buyurtma_id: int, rol: str = "Mijoz"):
    conn = sqlite3.connect(DB_NAME)
    b = conn.execute("SELECT sana_vaqt, holat FROM buyurtmalar WHERE id = ?", (buyurtma_id,)).fetchone()
    if not b:
        conn.close()
        raise HTTPException(404, "Buyurtma topilmadi")
    if rol == "Mijoz":
        boshlanish = datetime.fromisoformat(b[0])
        if boshlanish - datetime.now() < timedelta(hours=24):
            conn.close()
            raise HTTPException(400, "Buyurtmani boshlanishiga 24 soatdan kam qolganda bekor qilib bo'lmaydi, operatorga qo'ng'iroq qiling")
    conn.execute("UPDATE buyurtmalar SET holat = 'Bekor qilindi' WHERE id = ?", (buyurtma_id,))
    log_yozish(conn, buyurtma_id, rol, "Buyurtma bekor qilindi")
    conn.commit()
    conn.close()
    return {"xabar": "Buyurtma bekor qilindi"}

@app.post("/buyurtmalar/{buyurtma_id}/baho", tags=["2. Mijoz & Buyurtmalar"])
def xizmatni_baholash(buyurtma_id: int, data: BahoIn):
    if data.ball < 1 or data.ball > 5:
        raise HTTPException(400, "Baho 1 dan 5 gacha bo'lishi kerak")
    conn = sqlite3.connect(DB_NAME)
    b = conn.execute("SELECT kliner_id, holat FROM buyurtmalar WHERE id = ?", (buyurtma_id,)).fetchone()
    if not b:
        conn.close()
        raise HTTPException(404, "Buyurtma topilmadi")
    if b[1] != "Tugadi":
        conn.close()
        raise HTTPException(400, "Faqat 'Tugadi' holatidagi buyurtmani baholash mumkin")
    conn.execute("INSERT INTO baholar (buyurtma_id, ball, izoh, sana) VALUES (?, ?, ?, ?)", (buyurtma_id, data.ball, data.izoh, datetime.now().isoformat()))
    k = conn.execute("SELECT reyting, baholar_soni FROM klinerlar WHERE id = ?", (b[0],)).fetchone()
    yangi_soni = k[1] + 1
    yangi_reyting = round(((k[0] * k[1]) + data.ball) / yangi_soni, 2)
    conn.execute("UPDATE klinerlar SET reyting = ?, baholar_soni = ? WHERE id = ?", (yangi_reyting, yangi_soni, b[0]))
    conn.commit()
    conn.close()
    return {"xabar": "Rahmat! Bahoingiz saqlandi.", "kliner_yangi_reytingi": yangi_reyting}

@app.get("/buyurtmalar", tags=["3. Kliner & Menejer"])
def barcha_buyurtmalar(kliner_id: Optional[int] = None):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    if kliner_id:
        res = [dict(r) for r in conn.execute("SELECT * FROM buyurtmalar WHERE kliner_id = ? ORDER BY sana_vaqt", (kliner_id,)).fetchall()]
    else:
        res = [dict(r) for r in conn.execute("SELECT * FROM buyurtmalar ORDER BY sana_vaqt").fetchall()]
    conn.close()
    return res

@app.patch("/buyurtmalar/{buyurtma_id}/qayta-biriktirish", tags=["3. Kliner & Menejer"])
def klinerga_biriktirish(buyurtma_id: int, yangi_kliner_id: int):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("UPDATE buyurtmalar SET kliner_id = ?, holat = 'Biriktirildi' WHERE id = ?", (yangi_kliner_id, buyurtma_id))
    log_yozish(conn, buyurtma_id, "Menejer", f"Kliner ID={yangi_kliner_id} ga biriktirildi")
    conn.commit()
    conn.close()
    return {"xabar": "Buyurtma klinerga biriktirildi"}

@app.patch("/buyurtmalar/{buyurtma_id}/status", tags=["3. Kliner & Menejer"])
def status_ozgartirish(buyurtma_id: int, yangi_status: str):
    ketma_ketlik = ["Biriktirildi", "Yo'lda", "Boshlandi", "Tugadi"]
    conn = sqlite3.connect(DB_NAME)
    b = conn.execute("SELECT holat FROM buyurtmalar WHERE id = ?", (buyurtma_id,)).fetchone()
    if not b:
        conn.close()
        raise HTTPException(404, "Buyurtma topilmadi")
    if b[0] not in ketma_ketlik or yangi_status not in ketma_ketlik:
        conn.close()
        raise HTTPException(400, "Noto'g'ri status")
    if ketma_ketlik.index(yangi_status) != ketma_ketlik.index(b[0]) + 1:
        conn.close()
        raise HTTPException(400, "Statuslar ketma-ket bo'lishi kerak: Biriktirildi -> Yo'lda -> Boshlandi -> Tugadi")
    conn.execute("UPDATE buyurtmalar SET holat = ? WHERE id = ?", (yangi_status, buyurtma_id))
    log_yozish(conn, buyurtma_id, "Kliner", f"Status '{yangi_status}' ga o'zgardi")
    conn.commit()
    conn.close()
    return {"xabar": f"Status '{yangi_status}' ga yangilandi"}

@app.patch("/admin/kliner-tatil/{kliner_id}", tags=["4. Administrator & Audit"])
def kliner_tatil_belgilash(kliner_id: int, tatil_holati: bool):
    conn = sqlite3.connect(DB_NAME)
    conn.execute("UPDATE klinerlar SET tatil = ? WHERE id = ?", (1 if tatil_holati else 0, kliner_id))
    tasirlangan = []
    if tatil_holati:
        rows = conn.execute("SELECT id, mijoz_ismi, mijoz_telefon FROM buyurtmalar WHERE kliner_id = ? AND holat = 'Biriktirildi'", (kliner_id,)).fetchall()
        for r in rows:
            conn.execute("UPDATE buyurtmalar SET holat = 'Ko''chirish kerak' WHERE id = ?", (r[0],))
            log_yozish(conn, r[0], "Tizim", "Kliner ta'tilga chiqqani uchun mijozga SMS yuborildi")
            tasirlangan.append({"buyurtma_id": r[0], "mijoz": r[1], "telefon": r[2]})
    conn.commit()
    conn.close()
    return {"xabar": "Kliner ta'til holati yangilandi", "sms_yuborilgan_buyurtmalar": tasirlangan}

@app.get("/admin/oylik-hisobot", tags=["4. Administrator & Audit"])
def oylik_hisobot():
    conn = sqlite3.connect(DB_NAME)
    jami = conn.execute("SELECT COUNT(*) FROM buyurtmalar").fetchone()[0]
    bekor = conn.execute("SELECT COUNT(*) FROM buyurtmalar WHERE holat = 'Bekor qilindi'").fetchone()[0]
    tugagan = conn.execute("SELECT COUNT(*) FROM buyurtmalar WHERE holat = 'Tugadi'").fetchone()[0]
    daromad = conn.execute("SELECT COALESCE(SUM(narx), 0) FROM buyurtmalar WHERE holat = 'Tugadi'").fetchone()[0]
    bekor_foiz = round((bekor / jami) * 100, 1) if jami > 0 else 0.0
    conn.row_factory = sqlite3.Row
    kliner_reyting = [dict(r) for r in conn.execute("SELECT ism, reyting, baholar_soni FROM klinerlar").fetchall()]
    conn.close()
    return {"jami_buyurtmalar": jami, "tugagan_buyurtmalar": tugagan, "bekor_qilinganlar": bekor, "bekor_qilish_foizi": f"{bekor_foiz}%", "jami_tushum": daromad, "klinerlar_reytingi": kliner_reyting}

@app.get("/admin/audit-log", tags=["4. Administrator & Audit"])
def audit_logni_korish():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    res = [dict(r) for r in conn.execute("SELECT * FROM audit_log ORDER BY id DESC").fetchall()]
    conn.close()
    return res
import shutil
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles

# Rasmlar kompyuterdan yuklanganda brauzerda darhol ko'rinishi uchun
app.mount("/files", StaticFiles(directory="."), name="files")

def init_cms():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS sayt_sozlamalari (kalit TEXT PRIMARY KEY, qiymat TEXT)''')
    standart = {
        'hero_loc': "Toshkent va barcha tumanlar 24/7",
        'hero_title': "Har qanday ko'lamdagi uylar va ofislar uchun professional tozalash",
        'hero_sub': "200 dan ortiq malakali klinerlar, zamonaviy uskunalar, uch bosqichli sifat nazorati va onlayn narx kalkulyatori.",
        'hero_img': "4.jpg",
        'img1': "1.jpg", 's1_t': "Ofis binolarini tozalash", 's1_p': "15 000 UZS / m²",
        'img2': "2.jpg", 's2_t': "Fasad va quyosh panellari", 's2_p': "25 000 UZS / m²",
        'img3': "3.jpg", 's3_t': "Mebelni chuqur tozalash", 's3_p': "60 000 UZS / dona",
        'img4': "4.jpg", 's4_t': "Jamoaviy kompleks klining", 's4_p': "20 000 UZS / m²",
        'ba_after': "5.jpg", 'ba_before': "7.jpg",
        'telefon': "+998901234567",
        'tarif_oddiy_mult': "1.0",
        'tarif_oddiy_desc': "Barcha yuvish vositalari, latta-putta va changyutkich mijoz tomonidan taqdim etiladi.",
        'tarif_standart_mult': "1.2",
        'tarif_standart_desc': "Asosiy kimyoviy yuvish vositalari va maxsus salfetkalar kompaniya tomonidan olib boriladi (changyutkich mijozdan).",
        'tarif_vip_mult': "1.5",
        'tarif_vip_desc': "100% barcha professional uskunalar (Karcher changyutkich, bug' tozalagich) va eco-vositalar kompaniya hisobidan olib boriladi."
    }
    for k, v in standart.items():
        c.execute("INSERT OR IGNORE INTO sayt_sozlamalari VALUES (?, ?)", (k, v))
    conn.commit()
    conn.close()

init_cms()

@app.get("/sozlamalar")
def get_sozlamalar():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT kalit, qiymat FROM sayt_sozlamalari")
    res = dict(c.fetchall())
    conn.close()
    return res

@app.post("/admin/bitta-sozlama")
def save_one_setting(data: dict):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    for k, v in data.items():
        c.execute("INSERT OR REPLACE INTO sayt_sozlamalari (kalit, qiymat) VALUES (?, ?)", (k, str(v)))
    conn.commit()
    conn.close()
    return {"xabar": "Saqlandi!"}

import base64

@app.post("/admin/rasm-yuklash")
def upload_image(data: dict):
    kalit = data.get("kalit", "hero_img")
    rasm_b64 = data.get("rasm_b64", "")
    conn = CloudConn()
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO sayt_sozlamalari (kalit, qiymat) VALUES (?, ?)", (kalit, rasm_b64))
    conn.commit()
    conn.close()
    return {"fayl": rasm_b64, "xabar": "Yangi rasm bulutli bazaga abadiy saqlandi!"}

class YangiXodimIn(BaseModel):
    ism: str
    telefon: str
    rol: str
    lavozim: Optional[str] = "Mutaxassis"
    login: str
    parol: str

@app.post("/admin/xodim-qoshish")
def add_xodim(data: YangiXodimIn):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("ALTER TABLE foydalanuvchilar ADD COLUMN lavozim TEXT DEFAULT 'Xodim'")
    except Exception:
        pass
    try:
        c.execute("INSERT INTO foydalanuvchilar (ism, telefon, rol, lavozim, login, parol) VALUES (?, ?, ?, ?, ?, ?)",
                  (data.ism, data.telefon, data.rol, data.lavozim, data.login, data.parol))
        conn.commit()
    except Exception:
        conn.close()
        raise HTTPException(status_code=400, detail="Bu telefon raqami yoki login band!")
    conn.close()
    return {"xabar": f"Yangi {data.rol} — {data.ism} ({data.lavozim}) yaratildi!"}

@app.get("/admin/xodimlar")
def list_xodimlar():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("ALTER TABLE foydalanuvchilar ADD COLUMN lavozim TEXT DEFAULT 'Xodim'")
    except Exception:
        pass
    c.execute("SELECT id, ism, telefon, rol, COALESCE(lavozim, rol), login, parol FROM foydalanuvchilar WHERE rol != 'Mijoz'")
    res = [{"id": r[0], "ism": r[1], "telefon": r[2], "rol": r[3], "lavozim": r[4], "login": r[5], "parol": r[6]} for r in c.fetchall()]
    conn.close()
    return res

# --- YANGILIKLAR VA AKSIYALAR (NEWS CMS) ---
def init_news():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS yangiliklar (id INTEGER PRIMARY KEY AUTOINCREMENT, sarlavha TEXT, matn TEXT, rasm TEXT, sana TEXT)''')
    conn.commit()
    conn.close()

init_news()

@app.get("/yangiliklar")
def get_yangiliklar():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, sarlavha, matn, rasm, sana FROM yangiliklar ORDER BY id DESC")
    res = [{"id": r[0], "sarlavha": r[1], "matn": r[2], "rasm": r[3], "sana": r[4]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/admin/yangilik-qoshish")
def add_yangilik(data: dict):
    sarlavha = data.get("sarlavha", "").strip()
    matn = data.get("matn", "").strip()
    rasm_nomi = data.get("rasm_nomi", "4.jpg")
    rasm_b64 = data.get("rasm_b64", "")
    fayl_nomi = "4.jpg"
    if rasm_b64:
        if "," in rasm_b64:
            rasm_b64 = rasm_b64.split(",")[1]
        fayl_nomi = f"news_{random.randint(1000,9999)}_{rasm_nomi}"
        with open(fayl_nomi, "wb") as f:
            f.write(base64.b64decode(rasm_b64))
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO yangiliklar (sarlavha, matn, rasm, sana) VALUES (?, ?, ?, ?)",
              (sarlavha, matn, fayl_nomi, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()
    return {"xabar": "Yangilik rasm bilan birga saytga joylandi!"}

@app.delete("/admin/yangilik/{id}")
def del_yangilik(id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM yangiliklar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "Yangilik o'chirildi!"}
# --- CHEKSIZ "OLDIN VA KEYIN" (BEFORE / AFTER) GALEREYASI ---
def init_ba():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS natijalar (id INTEGER PRIMARY KEY AUTOINCREMENT, sarlavha TEXT, oldin_rasm TEXT, keyin_rasm TEXT)''')
    c.execute("SELECT COUNT(*) FROM natijalar")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO natijalar (sarlavha, oldin_rasm, keyin_rasm) VALUES (?, ?, ?)", ("Ofis va xonadon tozalash", "7.jpg", "5.jpg"))
        c.execute("INSERT INTO natijalar (sarlavha, oldin_rasm, keyin_rasm) VALUES (?, ?, ?)", ("Mebel va gilam yuvish", "3.jpg", "1.jpg"))
    conn.commit()
    conn.close()

init_ba()

@app.get("/natijalar")
def get_natijalar():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, sarlavha, oldin_rasm, keyin_rasm FROM natijalar ORDER BY id DESC")
    res = [{"id": r[0], "sarlavha": r[1], "oldin": r[2], "keyin": r[3]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/admin/natija-qoshish")
def add_natija(data: dict):
    sarlavha = data.get("sarlavha", "Tozalash natijasi").strip()
    oldin_b64 = data.get("oldin_b64", "")
    keyin_b64 = data.get("keyin_b64", "")
    if not oldin_b64 or not keyin_b64:
        raise HTTPException(status_code=400, detail="Ikkala rasmni (OLDIN va KEYIN) ham tanlang!")

    def saqla_fayl(b64, pref):
        if "," in b64:
            b64 = b64.split(",")[1]
        nom = f"ba_{pref}_{random.randint(1000,9999)}.jpg"
        with open(nom, "wb") as f:
            f.write(base64.b64decode(b64))
        return nom

    f_oldin = saqla_fayl(oldin_b64, "oldin")
    f_keyin = saqla_fayl(keyin_b64, "keyin")

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO natijalar (sarlavha, oldin_rasm, keyin_rasm) VALUES (?, ?, ?)", (sarlavha, f_oldin, f_keyin))
    conn.commit()
    conn.close()
    return {"xabar": "Yangi 'Oldin va Keyin' slayderi saytga qo'shildi!"}

@app.delete("/admin/natija/{id}")
def del_natija(id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM natijalar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "O'chirildi!"}
# --- XIZMATLARGA RASM QO'SHISH VA YANGI XIZMAT YARATISH ---
def init_xizmat_rasm():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("ALTER TABLE xizmatlar ADD COLUMN rasm TEXT DEFAULT '1.jpg'")
        for i in range(1, 9):
            c.execute("UPDATE xizmatlar SET rasm = ? WHERE id = ?", (f"{i}.jpg", i))
        conn.commit()
    except Exception:
        pass
    conn.close()

init_xizmat_rasm()

@app.get("/xizmatlar-toliq")
def get_xizmatlar_toliq():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, nomi, tarif, COALESCE(rasm, '1.jpg') FROM xizmatlar")
    res = [{"id": r[0], "nomi": r[1], "tarif": r[2], "rasm": r[3]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/admin/xizmat-qoshish")
def add_xizmat(data: dict):
    nomi = data.get("nomi", "").strip()
    tarif = float(data.get("tarif", 15000))
    rasm_b64 = data.get("rasm_b64", "")
    fayl_nomi = "1.jpg"
    if rasm_b64:
        if "," in rasm_b64:
            rasm_b64 = rasm_b64.split(",")[1]
        fayl_nomi = f"srv_{random.randint(1000,9999)}.jpg"
        with open(fayl_nomi, "wb") as f:
            f.write(base64.b64decode(rasm_b64))
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO xizmatlar (nomi, tarif, rasm) VALUES (?, ?, ?)", (nomi, tarif, fayl_nomi))
    conn.commit()
    conn.close()
    return {"xabar": "Yangi xizmat rasm bilan birga qo'shildi!"}

@app.post("/admin/xizmat-rasm/{id}")
def update_xizmat_rasm(id: int, data: dict):
    rasm_b64 = data.get("rasm_b64", "")
    if "," in rasm_b64:
        rasm_b64 = rasm_b64.split(",")[1]
    fayl_nomi = f"srv_{id}_{random.randint(100,999)}.jpg"
    with open(fayl_nomi, "wb") as f:
        f.write(base64.b64decode(rasm_b64))
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE xizmatlar SET rasm = ? WHERE id = ?", (fayl_nomi, id))
    conn.commit()
    conn.close()
    return {"fayl": fayl_nomi, "xabar": "Xizmat rasmi yangilandi!"}

@app.delete("/admin/xizmat/{id}")
def del_xizmat(id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM xizmatlar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "Xizmat o'chirildi!"}
from fastapi.responses import FileResponse
import os

@app.get("/")
def home_page():
    return FileResponse("index.html")

@app.get("/{fayl_nomi}")
def static_files(fayl_nomi: str):
    if os.path.exists(fayl_nomi) and not fayl_nomi.endswith(".py") and not fayl_nomi.endswith(".db"):
        return FileResponse(fayl_nomi)
    raise HTTPException(status_code=404, detail="Fayl topilmadi")
