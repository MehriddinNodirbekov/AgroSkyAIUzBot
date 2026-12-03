"""Kanalga avtomatik postlar: kunlik maslahat (rasm kartochkasi bilan) va jadval."""
import io
import json
import logging
import os
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .tips import CATS, TIPS
from .tgapi import kb

log = logging.getLogger("agrosky.channel")
ASSETS = Path(__file__).resolve().parent.parent / "assets"
EPOCH = date(2026, 1, 1)
WINDOW = timedelta(minutes=40)       # belgilangan vaqtdan keyin shu oraliqda hali post chiqmagan bo'lsa chiqaradi
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def tz():
    """O'zbekiston UTC+5, yozgi vaqt yo'q. Boshqa mintaqa: TZ_OFFSET=3 kabi."""
    return timezone(timedelta(hours=float(os.environ.get("TZ_OFFSET", "5"))))


def now_local():
    return datetime.now(tz())


def parse_times(s):
    out = []
    for part in (s or "09:00").replace(" ", "").split(","):
        try:
            h, m = part.split(":")
            out.append(dtime(int(h), int(m)))
        except ValueError:
            log.warning("POST_TIMES da noto'g'ri vaqt: %r", part)
    return sorted(out) or [dtime(9, 0)]


def parse_days(s):
    s = (s or "daily").strip().lower()
    if s in ("daily", "har kuni", "all", ""):
        return set(range(7))
    got = {DAYS.index(d[:3]) for d in s.replace(" ", "").split(",") if d[:3] in DAYS}
    return got or set(range(7))


def slot_number(d: date, idx: int, n_times: int, days: set):
    """Shu kungacha nechta post bo'lgan (maslahat tartib raqami). Holat saqlash shart emas."""
    n = 0
    cur = EPOCH
    while cur < d:
        if cur.weekday() in days:
            n += n_times
        cur += timedelta(days=1)
    return n + idx


def tip_at(d: date, idx=0, n_times=1, days=None):
    days = days if days is not None else set(range(7))
    return TIPS[slot_number(d, idx, n_times, days) % len(TIPS)]


# ---------------- kartochka rasmi ----------------
def _font(bold, size):
    p = ASSETS / "fonts" / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    try:
        return ImageFont.truetype(str(p), size)
    except Exception:
        return ImageFont.load_default(size)


def _wrap(draw, text, font, width):
    lines, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            line = t
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def render_card(tip, bot_username="AgroSkyAi_Bot", size=1080) -> bytes:
    emoji, label, _tag, top, bottom = CATS[tip["cat"]]
    S = size
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    for y in range(S):
        t = y / S
        d.line([(0, y), (S, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    over = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    # pastda yumshoq tepaliklar
    od.polygon([(0, S * 0.86), (S * 0.35, S * 0.80), (S * 0.7, S * 0.85), (S, S * 0.81), (S, S), (0, S)], fill=(0, 0, 0, 55))
    od.ellipse([S * 0.62, -S * 0.25, S * 1.25, S * 0.38], fill=(255, 255, 255, 28))
    img = Image.alpha_composite(img.convert("RGBA"), over)
    d = ImageDraw.Draw(img)
    M = 84
    # yorliq
    f_lab = _font(True, 32)
    tw = d.textlength(label, font=f_lab)
    pill = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([M, M, M + tw + 56, M + 64], radius=32, fill=(255, 255, 255, 70))
    img = Image.alpha_composite(img, pill)
    d = ImageDraw.Draw(img)
    d.text((M + 28, M + 11), label, font=f_lab, fill=(255, 255, 255, 255))
    # sarlavha: sig'adigan eng katta o'lcham
    maxw, maxh = S - 2 * M, int(S * 0.46)
    for sz in range(104, 50, -4):
        f = _font(True, sz)
        lines = _wrap(d, tip["title"], f, maxw)
        if len(lines) * sz * 1.22 <= maxh:
            break
    y = int(S * 0.24)
    for ln in lines:
        d.text((M, y), ln, font=f, fill=(255, 255, 255, 255))
        y += int(sz * 1.22)
    d.rounded_rectangle([M, y + 22, M + 140, y + 32], radius=5, fill=(255, 255, 255, 230))
    # pastki qism
    d.text((M, S - 190), "AgroSky AI", font=_font(True, 50), fill=(255, 255, 255, 255))
    d.text((M, S - 120), f"@{bot_username}", font=_font(False, 36), fill=(255, 255, 255, 215))
    try:
        logo = Image.open(ASSETS / "bot_logo.png").convert("RGBA").resize((170, 170), Image.LANCZOS)
        m = Image.new("L", (170, 170), 0)
        ImageDraw.Draw(m).ellipse([0, 0, 169, 169], fill=255)
        img.paste(logo, (S - M - 170, S - 215), m)
    except Exception:
        pass
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90)
    return buf.getvalue()


def caption(tip, bot_username):
    emoji, _label, tag, _a, _b = CATS[tip["cat"]]
    from html import escape
    return (f"{emoji} <b>{escape(tip['title'])}</b>\n\n{escape(tip['body'])}\n\n"
            f"#{tag} #AgroSkyAI\n🤖 @{bot_username}")


def post_kb(bot_username, label="🤖 Botda sinab ko'rish"):
    return kb([[(label, f"https://t.me/{bot_username}")]])


# ---------------- jadval ----------------
class ChannelScheduler:
    def __init__(self, tg, channel, bot_username, times, days, state_path=None, on_error=None, extra_tick=None):
        self.tg, self.channel, self.bot = tg, channel, bot_username
        self.times, self.days = times, days
        self.state_path = Path(state_path) if state_path else None
        self.on_error, self.extra_tick = on_error, extra_tick
        self.done = set()
        if self.state_path:
            try:
                self.done = set(json.loads(self.state_path.read_text(encoding="utf-8")))
            except Exception:
                pass

    def _remember(self, key):
        self.done.add(key)
        self.done = set(sorted(self.done)[-60:])
        if self.state_path:
            try:
                self.state_path.write_text(json.dumps(sorted(self.done)), encoding="utf-8")
            except Exception:
                pass

    def next_slot(self, now=None):
        now = now or now_local()
        for add in range(0, 8):
            d = now.date() + timedelta(days=add)
            if d.weekday() not in self.days:
                continue
            for i, t in enumerate(self.times):
                slot = datetime.combine(d, t, tzinfo=now.tzinfo)
                if slot > now:
                    return slot, tip_at(d, i, len(self.times), self.days)
        return None, None

    def publish(self, tip):
        self.tg.photo(self.channel, render_card(tip, self.bot), caption(tip, self.bot), post_kb(self.bot))

    def tick(self, now=None):
        """Vaqti kelgan postlarni chiqaradi. Qaytaradi: chiqarilgan slotlar soni."""
        now = now or now_local()
        sent = 0
        if now.date().weekday() in self.days:
            for i, t in enumerate(self.times):
                slot = datetime.combine(now.date(), t, tzinfo=now.tzinfo)
                key = slot.strftime("%Y-%m-%d %H:%M")
                if slot <= now < slot + WINDOW and key not in self.done:
                    self._remember(key)   # avval belgilaymiz: xato bo'lsa ham takror-takror urinmasin
                    try:
                        self.publish(tip_at(now.date(), i, len(self.times), self.days))
                        sent += 1
                        log.info("Kanalga maslahat chiqdi: %s", key)
                    except Exception as e:
                        log.warning("Kanalga post chiqmadi: %s", e)
                        if self.on_error:
                            self.on_error(f"Kanalga avtomatik post chiqmadi ({key}): {e}")
        if self.extra_tick:
            try:
                self.extra_tick(now)
            except Exception:
                log.exception("rejalashtirilgan postlarda xato")
        return sent

    def run(self, stop):
        log.info("Kanal jadvali yoqildi: %s, vaqtlar %s", self.channel, [t.strftime("%H:%M") for t in self.times])
        while not stop.is_set():
            try:
                self.tick()
            except Exception:
                log.exception("jadval xatosi")
            stop.wait(30)
