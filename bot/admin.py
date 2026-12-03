"""Admin panel (faqat ADMIN_IDS dagilar uchun): kanalga post, rejalashtirish, statistika, xabar tarqatish."""
import logging
import random
import time
import uuid
from datetime import datetime, timedelta
from html import escape

from . import ui
from .channel import now_local, post_kb, render_card, caption
from .tips import TIPS
from .tgapi import TgError, kb

log = logging.getLogger("agrosky.admin")
TIMES = ("09:00", "13:00", "18:00", "21:00")


def next_at(hhmm, now):
    h, m = (int(x) for x in hhmm.split(":"))
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > now + timedelta(minutes=1) else t + timedelta(days=1)


class AdminMixin:
    def is_admin(self, uid):
        return uid in self.admins

    # ---------- panel ----------
    def panel_text(self):
        today = now_local().date().isoformat()
        users = len(self.users)
        active = sum(1 for u in self.users.values() if u.get("seen") == today)
        lines = ["🛠 <b>Admin panel</b>", ""]
        if self.channel:
            subs = ""
            try:
                subs = f" · obunachilar: <b>{self.tg.member_count(self.channel)}</b>"
            except Exception:
                pass
            lines.append(f"📢 Kanal: <code>{escape(self.channel)}</code>{subs}")
            sched = getattr(self, "sched", None)
            slot, tip = sched.next_slot() if sched else (None, None)
            if slot:
                lines.append(f"🕒 Keyingi avto-post: <b>{slot:%d.%m %H:%M}</b>\n    «{escape(tip['title'])}»")
        else:
            lines.append("📢 Kanal sozlanmagan: Render → Environment → <code>CHANNEL_ID</code>")
        lines.append(f"👥 Foydalanuvchilar: <b>{users}</b> · bugun faol: <b>{active}</b>")
        lines.append(f"🗓 Rejalashtirilgan postlar: <b>{len(self.queue)}</b>")
        return "\n".join(lines)

    def panel_kb(self):
        return kb([[("📝 Post tayyorlash", "a:post"), ("🎲 Maslahat (hozir)", "a:tipnow")],
                   [("🗓 Rejalashtirilgan", "a:queue"), ("📊 Statistika", "a:stats")],
                   [("📣 Hammaga xabar", "a:bc")]])

    def admin_panel(self, cid, mid=None):
        self.show(cid, mid, self.panel_text(), self.panel_kb())

    def notify_admins(self, text):
        for a in self.admins:
            try:
                self.tg.send(a, "⚠️ " + escape(text))
            except Exception:
                pass

    # ---------- xabar qabul qilish (post / tarqatish rejimi) ----------
    def admin_capture(self, cid, m, s):
        mode = s["mode"]
        mid = m["message_id"]
        self.tg.copy(cid, cid, mid)  # ko'rinishini ko'rsatamiz
        if mode == "adm_post":
            if not self.channel:
                s["mode"] = None
                return self.tg.send(cid, "Avval <code>CHANNEL_ID</code> ni sozlang.")
            s["pend"] = {"mid": mid, "btn": True}
            return self.tg.send(cid, "👆 Kanalga shunday chiqadi. Qachon yuboramiz?", self.confirm_kb(s["pend"]))
        s["pend"] = {"mid": mid}
        n = len(self.users)
        return self.tg.send(cid, f"👆 Shu xabar <b>{n} ta</b> foydalanuvchiga yuboriladi. Davom etamizmi?",
                            kb([[(f"📣 Yuborish ({n})", "a:bcgo")], [("✖️ Bekor", "a:menu")]]))

    def confirm_kb(self, pend):
        now = now_local()
        rows = [[("✅ Hozir yuborish", "a:go")]]
        row = []
        for t in TIMES:
            when = next_at(t, now)
            row.append((f"🕒 {t} ({'bugun' if when.date() == now.date() else 'ertaga'})", f"a:at:{t}"))
            if len(row) == 2:
                rows.append(row)
                row = []
        if row:
            rows.append(row)
        has = "✅ bor" if pend.get("btn") else "❌ yo'q"
        rows.append([(f"🤖 Bot tugmasi: {has}", "a:btn")])
        rows.append([("✖️ Bekor", "a:menu")])
        return kb(rows)

    def publish_copy(self, from_chat, mid, btn):
        return self.tg.copy(self.channel, from_chat, mid, post_kb(self.username) if btn and self.username else None)

    # ---------- callbacklar ----------
    def admin_callback(self, cid, mid, key, s):
        arg = key.split(":", 1)[1]
        if arg == "menu":
            s["mode"], s["pend"] = None, None
            return self.admin_panel(cid, mid)
        if arg == "post":
            s["mode"] = "adm_post"
            return self.show(cid, mid, "📝 <b>Post tayyorlash</b>\nPostni shu yerga yuboring: matn, rasm, video, hujjat. "
                                       "Men uni avval ko'rsataman, keyin tasdiqlaysiz.", kb([[("✖️ Bekor", "a:menu")]]))
        if arg == "bc":
            s["mode"] = "adm_bc"
            return self.show(cid, mid, "📣 <b>Hammaga xabar</b>\nBot foydalanuvchilariga yuboriladigan xabarni shu yerga yuboring.",
                             kb([[("✖️ Bekor", "a:menu")]]))
        if arg == "tipnow":
            return self.admin_tip_now(cid, mid)
        if arg == "stats":
            return self.show(cid, mid, self.stats_text(), kb([[("⬅️ Orqaga", "a:menu")]]))
        if arg == "queue":
            return self.show_queue(cid, mid)
        if arg.startswith("qd:"):
            self.queue = [q for q in self.queue if q["id"] != arg[3:]]
            self._save()
            return self.show_queue(cid, mid)
        pend = s.get("pend")
        if arg == "btn" and pend:
            pend["btn"] = not pend.get("btn")
            return self.show(cid, mid, "👆 Kanalga shunday chiqadi. Qachon yuboramiz?", self.confirm_kb(pend))
        if arg == "go" and pend:
            try:
                self.publish_copy(cid, pend["mid"], pend.get("btn"))
                self.stats["posts"] = self.stats.get("posts", 0) + 1
                self._save()
                text = "✅ Kanalga yuborildi."
            except Exception as e:
                text = f"❌ Yuborib bo'lmadi: {escape(str(e))}\nBot kanalda administrator ekanini tekshiring."
            s["mode"], s["pend"] = None, None
            return self.show(cid, mid, text, kb([[("🛠 Panel", "a:menu")]]))
        if arg.startswith("at:") and pend:
            when = next_at(arg[3:], now_local())
            self.queue.append({"id": uuid.uuid4().hex[:6], "when": when.timestamp(), "from": cid,
                               "mid": pend["mid"], "btn": bool(pend.get("btn"))})
            self._save()
            s["mode"], s["pend"] = None, None
            return self.show(cid, mid, f"🕒 Rejalashtirildi: <b>{when:%d.%m.%Y %H:%M}</b>\n"
                                       "Muhim: bu xabarni o'chirib yubormang va bot qayta ishga tushsa ham u yo'qolishi mumkin (bepul serverda).",
                             kb([[("🗓 Ro'yxat", "a:queue"), ("🛠 Panel", "a:menu")]]))
        if arg == "bcgo" and pend:
            s["mode"], s["pend"] = None, None
            self.show(cid, mid, "📣 Yuborish boshlandi…")
            return self.submit(self._broadcast, cid, pend["mid"])
        self.show(cid, mid, "Bu amal eskirgan. /admin ni qayta oching.")

    def admin_tip_now(self, cid, mid):
        if not (self.channel and self.username):
            return self.show(cid, mid, "Kanal yoki bot nomi sozlanmagan.", kb([[("🛠 Panel", "a:menu")]]))
        tip = random.choice(TIPS)
        try:
            self.tg.photo(self.channel, render_card(tip, self.username), caption(tip, self.username), post_kb(self.username))
            text = f"✅ Maslahat kanalga chiqdi:\n«{escape(tip['title'])}»"
        except Exception as e:
            text = f"❌ Yuborib bo'lmadi: {escape(str(e))}\nBot kanalda administrator ekanini tekshiring."
        self.show(cid, mid, text, kb([[("🛠 Panel", "a:menu")]]))

    def show_queue(self, cid, mid):
        if not self.queue:
            return self.show(cid, mid, "🗓 Rejalashtirilgan post yo'q.", kb([[("⬅️ Orqaga", "a:menu")]]))
        tz = now_local().tzinfo
        rows, lines = [], ["🗓 <b>Rejalashtirilgan postlar</b>"]
        for i, q in enumerate(sorted(self.queue, key=lambda x: x["when"]), 1):
            when = datetime.fromtimestamp(q["when"], tz)
            lines.append(f"{i}. {when:%d.%m %H:%M}")
            rows.append([(f"🗑 {i}. {when:%d.%m %H:%M} ni bekor qilish", f"a:qd:{q['id']}")])
        rows.append([("⬅️ Orqaga", "a:menu")])
        self.show(cid, mid, "\n".join(lines), kb(rows))

    def process_queue(self, now):
        due = [q for q in self.queue if q["when"] <= now.timestamp()]
        for q in due:
            self.queue.remove(q)
            try:
                self.publish_copy(q["from"], q["mid"], q.get("btn"))
                self.stats["posts"] = self.stats.get("posts", 0) + 1
                self.tg.send(q["from"], "✅ Rejalashtirilgan post kanalga chiqdi.")
            except Exception as e:
                self.notify_admins(f"Rejalashtirilgan post chiqmadi: {e}")
        if due:
            self._save()

    def stats_text(self):
        today = now_local().date().isoformat()
        st = self.stats
        active = sum(1 for u in self.users.values() if u.get("seen") == today)
        langs = {}
        for u in self.users.values():
            langs[u["lang"]] = langs.get(u["lang"], 0) + 1
        return ("📊 <b>Statistika</b>\n\n"
                f"👥 Foydalanuvchilar: <b>{len(self.users)}</b>  (bugun faol: {active})\n"
                f"🌐 Tillar: " + ", ".join(f"{k} {v}" for k, v in sorted(langs.items())) + "\n\n"
                f"▶️ /start: <b>{st.get('start', 0)}</b>\n"
                f"📷 Rasm tahlillari: <b>{st.get('photo', 0)}</b>\n"
                f"🎥 Video tahlillari: <b>{st.get('video', 0)}</b>\n"
                f"🔁 Solishtirishlar: <b>{st.get('compare', 0)}</b>\n"
                f"📢 Kanalga postlar: <b>{st.get('posts', 0)}</b>\n\n"
                "<i>Hisoblagichlar bepul serverda qayta ishga tushganda nolga tushishi mumkin.</i>")

    def _broadcast(self, admin_cid, mid):
        ok = fail = 0
        for uid in list(self.users):
            if uid == admin_cid:
                continue
            try:
                self.tg.copy(uid, admin_cid, mid)
                ok += 1
            except TgError as e:
                fail += 1
                if e.code in (400, 403):      # bot bloklangan yoki chat yo'q
                    self.users.pop(uid, None)
            except Exception:
                fail += 1
            time.sleep(0.05)                   # Telegram chegarasi: soniyasiga ~30 xabar
        self._save()
        self.tg.send(admin_cid, f"📣 Tugadi: yuborildi <b>{ok}</b>, yetmadi <b>{fail}</b>.", kb([[("🛠 Panel", "a:menu")]]))
