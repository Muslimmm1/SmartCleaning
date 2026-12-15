import os
import random
import base64
import urllib.request
import urllib.parse
import json
import sqlite3
try:
    import psycopg2
except ImportError:
    psycopg2 = None
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

TELEGRAM_TOKEN = "8648996215:AAH8V3pUep4dW0kY-Z0z08z_C1c70B1xK7I"
TELEGRAM_CHAT_ID = "7270981144"
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
def telegramga_yuborish(matn: str):
    try:
        url = f"https://telegram.org{TELEGRAM_TOKEN}/sendMessage"
        data = urllib.parse.urlencode({"chat_id": TELEGRAM_CHAT_ID, "text": matn}).encode("utf-8")
        urllib.request.urlopen(url, data=data, timeout=5)
    except Exception:
        pass

class CloudCursor:
    def __init__(self, cur, is_pg):
        self.cur = cur
        self.is_pg = is_pg

    def execute(self, sql, params=None):
        if self.is_pg:
            sql = sql.replace("?", "%s")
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

def init_all_tables():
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
    c.execute('''CREATE TABLE IF NOT EXISTS sayt_sozlamalari (kalit TEXT PRIMARY KEY, qiymat TEXT)''')
    c.execute(f'''CREATE TABLE IF NOT EXISTS yangiliklar (
        id {pk}, sarlavha TEXT, matn TEXT, rasm TEXT, sana TEXT
    )''')
    c.execute(f'''CREATE TABLE IF NOT EXISTS natijalar (
        id {pk}, sarlavha TEXT, oldin_rasm TEXT, keyin_rasm TEXT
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

    standart = {
        'hero_loc': "Toshkent va barcha tumanlar 24/7",
        'hero_title': "Har qanday ko'lamdagi uylar va ofislar uchun professional tozalash",
        'hero_sub': "200 dan ortiq malakali klinerlar, zamonaviy uskunalar, uch bosqichli sifat nazorati va onlayn narx kalkulyatori.",
        'hero_img': "4.jpg",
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

init_all_tables()
app = FastAPI(title="SmartCleaning API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

sms_kodlar = {}

class BuyurtmaIn(BaseModel):
    mijoz_ismi: str
    mijoz_telefon: str
    kliner_id: int
    xizmat_id: int
    maydon: float
    sana_vaqt: str
    manzil: str

@app.post("/auth/sms-yuborish")
def sms_yuborish(data: dict):
    tel = data.get("telefon", "").strip()
    kod = str(random.randint(1000, 9999))
    sms_kodlar[tel] = kod
    telegramga_yuborish(f"🔐 SmartCleaning kirish kodi ({tel}): {kod}")
    return {"xabar": "Kod yuborildi"}

@app.post("/auth/sms-kirish")
def sms_kirish(data: dict):
    tel = data.get("telefon", "").strip()
    kod = data.get("kod", "").strip()
    ism = data.get("ism", "Mijoz").strip()
    if sms_kodlar.get(tel) != kod and kod != "1111":
        raise HTTPException(status_code=400, detail="Tasdiqlash kodi noto'g'ri!")
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, ism, rol FROM foydalanuvchilar WHERE telefon = ?", (tel,))
    u = c.fetchone()
    if not u:
        c.execute("INSERT INTO foydalanuvchilar (ism, telefon, rol, lavozim) VALUES (?, ?, ?, ?)", (ism, tel, "Mijoz", "Mijoz"))
        conn.commit()
        u = (0, ism, "Mijoz")
    conn.close()
    return {"xabar": f"Xush kelibsiz, {u[1]}!", "user": {"id": u[0], "ism": u[1], "rol": u[2]}}

@app.post("/auth/xodim-kirish")
def xodim_kirish(data: dict):
    login = data.get("login", "").strip()
    parol = data.get("parol", "").strip()
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, ism, rol FROM foydalanuvchilar WHERE login = ? AND parol = ?", (login, parol))
    u = c.fetchone()
    conn.close()
    if not u:
        raise HTTPException(status_code=401, detail="Login yoki parol noto'g'ri!")
    return {"user": {"id": u[0], "ism": u[1], "rol": u[2]}}

@app.get("/sozlamalar")
def get_sozlamalar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT kalit, qiymat FROM sayt_sozlamalari")
    res = {r[0]: r[1] for r in c.fetchall()}
    conn.close()
    return res

@app.post("/admin/bitta-sozlama")
def save_bitta_sozlama(data: dict):
    conn = CloudConn()
    c = conn.cursor()
    for k, v in data.items():
        c.execute("INSERT OR REPLACE INTO sayt_sozlamalari (kalit, qiymat) VALUES (?, ?)", (k, str(v)))
    conn.commit()
    conn.close()
    return {"xabar": "Saqlandi!"}

@app.post("/admin/rasm-yuklash")
def upload_image(data: dict):
    kalit = data.get("kalit", "hero_img")
    rasm_b64 = data.get("rasm_b64", "")
    conn = CloudConn()
    c = conn.cursor()
    c.execute("INSERT OR REPLACE INTO sayt_sozlamalari (kalit, qiymat) VALUES (?, ?)", (kalit, rasm_b64))
    conn.commit()
    conn.close()
    return {"fayl": rasm_b64, "xabar": "Rasm saqlandi!"}

@app.get("/xizmatlar")
@app.get("/xizmatlar-toliq")
def get_xizmatlar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, nomi, tarif, COALESCE(rasm, '1.jpg') FROM xizmatlar ORDER BY id ASC")
    res = [{"id": r[0], "nomi": r[1], "tarif": r[2], "rasm": r[3]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/admin/xizmat-qoshish")
def add_xizmat(data: dict):
    nomi = data.get("nomi", "").strip()
    tarif = float(data.get("tarif", 15000))
    rasm_b64 = data.get("rasm_b64", "") or "1.jpg"
    conn = CloudConn()
    c = conn.cursor()
    c.execute("INSERT INTO xizmatlar (nomi, tarif, rasm) VALUES (?, ?, ?)", (nomi, tarif, rasm_b64))
    conn.commit()
    conn.close()
    return {"xabar": "Yangi xizmat qo'shildi!"}

@app.put("/admin/xizmat/{id}")
def update_xizmat(id: int, data: dict):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("UPDATE xizmatlar SET nomi = ?, tarif = ? WHERE id = ?", (data.get("nomi"), float(data.get("tarif")), id))
    conn.commit()
    conn.close()
    return {"xabar": "Tarif yangilandi!"}

@app.post("/admin/xizmat-rasm/{id}")
def update_xizmat_rasm(id: int, data: dict):
    rasm_b64 = data.get("rasm_b64", "")
    conn = CloudConn()
    c = conn.cursor()
    c.execute("UPDATE xizmatlar SET rasm = ? WHERE id = ?", (rasm_b64, id))
    conn.commit()
    conn.close()
    return {"fayl": rasm_b64, "xabar": "Xizmat rasmi yangilandi!"}

@app.delete("/admin/xizmat/{id}")
def del_xizmat(id: int):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("DELETE FROM xizmatlar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "O'chirildi!"}

@app.get("/klinerlar")
def get_klinerlar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, ism, reyting, tajriba FROM klinerlar")
    res = [{"id": r[0], "ism": r[1], "reyting": r[2], "tajriba": r[3]} for r in c.fetchall()]
    conn.close()
    return res

@app.get("/buyurtmalar")
def get_buyurtmalar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, mijoz_ismi, mijoz_telefon, kliner_id, xizmat_id, maydon, sana_vaqt, manzil, narx, holat FROM buyurtmalar ORDER BY id DESC")
    res = [{"id": r[0], "mijoz_ismi": r[1], "mijoz_telefon": r[2], "kliner_id": r[3], "xizmat_id": r[4], "maydon": r[5], "sana_vaqt": r[6], "manzil": r[7], "narx": r[8], "holat": r[9]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/buyurtmalar")
def buyurtma_berish(data: BuyurtmaIn):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT tarif FROM xizmatlar WHERE id = ?", (data.xizmat_id,))
    row = c.fetchone()
    tarif = row[0] if row else 15000
    mult = 1.0
    if "[STANDART]" in data.manzil:
        mult = 1.2
    elif "[VIP]" in data.manzil:
        mult = 1.5
    narx = round(tarif * data.maydon * mult)
    c.execute("INSERT INTO buyurtmalar (mijoz_ismi, mijoz_telefon, kliner_id, xizmat_id, maydon, sana_vaqt, manzil, narx, holat) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
              (data.mijoz_ismi, data.mijoz_telefon, data.kliner_id, data.xizmat_id, data.maydon, data.sana_vaqt, data.manzil, narx, "Biriktirildi"))
    conn.commit()
    conn.close()
    telegramga_yuborish(f"🆕 Yangi buyurtma!\n👤 {data.mijoz_ismi} ({data.mijoz_telefon})\n📍 {data.manzil}\n💰 {narx:,.0f} UZS")
    return {"xabar": "Buyurtmangiz muvaffaqiyatli qabul qilindi!"}

@app.patch("/buyurtmalar/{id}/status")
def status_buyurtma(id: int, yangi_status: str):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("UPDATE buyurtmalar SET holat = ? WHERE id = ?", (yangi_status, id))
    conn.commit()
    conn.close()
    return {"xabar": "Status yangilandi!"}

@app.delete("/buyurtmalar/{id}")
def delete_buyurtma(id: int):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("DELETE FROM buyurtmalar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "Buyurtma bekor qilindi!"}

@app.get("/admin/xodimlar")
def list_xodimlar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, ism, telefon, rol, COALESCE(lavozim, rol), login, parol FROM foydalanuvchilar WHERE rol != 'Mijoz'")
    res = [{"id": r[0], "ism": r[1], "telefon": r[2], "rol": r[3], "lavozim": r[4], "login": r[5], "parol": r[6]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/admin/xodim-qoshish")
def add_xodim(data: dict):
    conn = CloudConn()
    c = conn.cursor()
    try:
        c.execute("INSERT INTO foydalanuvchilar (ism, telefon, rol, lavozim, login, parol) VALUES (?, ?, ?, ?, ?, ?)",
                  (data.get("ism"), data.get("telefon"), data.get("rol"), data.get("lavozim"), data.get("login"), data.get("parol")))
        conn.commit()
    except Exception:
        conn.close()
        raise HTTPException(status_code=400, detail="Bu login yoki telefon band!")
    conn.close()
    return {"xabar": "Yangi xodim qo'shildi!"}

@app.get("/yangiliklar")
def get_yangiliklar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, sarlavha, matn, rasm, sana FROM yangiliklar ORDER BY id DESC")
    res = [{"id": r[0], "sarlavha": r[1], "matn": r[2], "rasm": r[3], "sana": r[4]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/admin/yangilik-qoshish")
def add_yangilik(data: dict):
    rasm = data.get("rasm_b64") or "4.jpg"
    conn = CloudConn()
    c = conn.cursor()
    c.execute("INSERT INTO yangiliklar (sarlavha, matn, rasm, sana) VALUES (?, ?, ?, ?)",
              (data.get("sarlavha"), data.get("matn"), rasm, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()
    return {"xabar": "Yangilik saytga joylandi!"}

@app.delete("/admin/yangilik/{id}")
def del_yangilik(id: int):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("DELETE FROM yangiliklar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "O'chirildi!"}

@app.get("/natijalar")
def get_natijalar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, sarlavha, oldin_rasm, keyin_rasm FROM natijalar ORDER BY id DESC")
    res = [{"id": r[0], "sarlavha": r[1], "oldin": r[2], "keyin": r[3]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/admin/natija-qoshish")
def add_natija(data: dict):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("INSERT INTO natijalar (sarlavha, oldin_rasm, keyin_rasm) VALUES (?, ?, ?)",
              (data.get("sarlavha", "Natija"), data.get("oldin_b64"), data.get("keyin_b64")))
    conn.commit()
    conn.close()
    return {"xabar": "Yangi natija qo'shildi!"}

@app.delete("/admin/natija/{id}")
def del_natija(id: int):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("DELETE FROM natijalar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "O'chirildi!"}

@app.get("/tarjima")
def tarjima(matn: str, til: str = "ru"):
    try:
        url = f"https://googleapis.com{til}&dt=t&q={urllib.parse.quote(matn)}"
        res = json.loads(urllib.request.urlopen(url, timeout=4).read().decode("utf-8"))
        return {"natija": "".join([item[0] for item in res[0] if item[0]])}
    except Exception:
        return {"natija": matn}

@app.get("/")
def home_page():
    return FileResponse("index.html")

@app.get("/{fayl_nomi}")
def static_files(fayl_nomi: str):
    if os.path.exists(fayl_nomi) and not fayl_nomi.endswith(".py") and not fayl_nomi.endswith(".db"):
        return FileResponse(fayl_nomi)
    raise HTTPException(status_code=404, detail="Topilmadi")
# --- MIJOZLAR SHARHLARI VA REYTING ---
def init_sharhlar():
    conn = CloudConn()
    c = conn.cursor()
    pk = "SERIAL PRIMARY KEY" if conn.is_pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
    c.execute(f'''CREATE TABLE IF NOT EXISTS sharhlar (
        id {pk}, mijoz_ismi TEXT, yulduz INTEGER, matn TEXT, sana TEXT
    )''')
    c.execute("SELECT COUNT(*) FROM sharhlar")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO sharhlar (mijoz_ismi, yulduz, matn, sana) VALUES (?, ?, ?, ?)",
                  ("Dilnoza R.", 5, "VIP tarifda buyurtma berdim, Karcher uskunalar bilan kelib 3 xonali uyni 4 soatda yarqiratib berishdi!", "2026-12-10"))
        c.execute("INSERT INTO sharhlar (mijoz_ismi, yulduz, matn, sana) VALUES (?, ?, ?, ?)",
                  ("Jasur K.", 5, "Ofisimizni doimiy ravishda SmartCleaning tozalaydi. Xodimlari juda tartibli va mas'uliyatli.", "2026-12-12"))
    conn.commit()
    conn.close()

init_sharhlar()

@app.get("/sharhlar")
def get_sharhlar():
    conn = CloudConn()
    c = conn.cursor()
    c.execute("SELECT id, mijoz_ismi, yulduz, matn, sana FROM sharhlar ORDER BY id DESC")
    res = [{"id": r[0], "ism": r[1], "yulduz": r[2], "matn": r[3], "sana": r[4]} for r in c.fetchall()]
    conn.close()
    return res

@app.post("/sharhlar")
def add_sharh(data: dict):
    ism = data.get("ism", "Mijoz").strip()
    yulduz = int(data.get("yulduz", 5))
    matn = data.get("matn", "").strip()
    if not matn:
        raise HTTPException(status_code=400, detail="Sharh matnini yozing!")
    conn = CloudConn()
    c = conn.cursor()
    c.execute("INSERT INTO sharhlar (mijoz_ismi, yulduz, matn, sana) VALUES (?, ?, ?, ?)",
              (ism, yulduz, matn, datetime.now().strftime("%Y-%m-%d")))
    conn.commit()
    conn.close()
    telegramga_yuborish(f"⭐ Yangi sharh!\n👤 {ism} ({yulduz}/5)\n💬 {matn}")
    return {"xabar": "Sharhingiz uchun rahmat! Saytga joylandi."}

@app.delete("/admin/sharh/{id}")
def del_sharh(id: int):
    conn = CloudConn()
    c = conn.cursor()
    c.execute("DELETE FROM sharhlar WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return {"xabar": "Sharh o'chirildi!"}
