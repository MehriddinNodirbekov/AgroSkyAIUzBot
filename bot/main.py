"""AgroSky AI Telegram boti (long polling).

Ishga tushirish:   TELEGRAM_BOT_TOKEN=123:ABC python -m bot.main
Server bilan birga: python server.py  (token bo'lsa bot o'zi ishga tushadi)

Muhit o'zgaruvchilari:
  TELEGRAM_BOT_TOKEN   BotFather bergan token (majburiy)
  ALLOWED_USERS        ixtiyoriy: ruxsat berilgan Telegram ID lar, vergul bilan (bo'sh = hamma)
  BOT_MAX_FRAMES       video uchun eng ko'p kadr (standart 60)
  BOT_FRAME_INTERVAL   kadrlar oralig'i, soniya (standart 2)
  BOT_WORKERS          bir vaqtda ishlov beriladigan xabarlar (standart 4)
"""
import json
import logging
import os
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import service, ui
from .admin import AdminMixin
from .channel import ChannelScheduler, now_local, parse_days, parse_times
from .tgapi import Telegram, TgError

log = logging.getLogger("agrosky.bot")

MAX_DL = 20 * 1024 * 1024  # Bot API yuklab olish chegarasi
COMMANDS_UZ = [("start", "Bosh menyu"), ("photo", "Rasm tahlili"), ("video", "Video tahlili"),
               ("compare", "Ikki sanani solishtirish"), ("settings", "Sezgirlik"), ("web", "Veb-ilova"), ("lang", "Tilni tanlash"),
               ("help", "Yordam")]
COMMANDS_RU = [("start", "Главное меню"), ("photo", "Анализ фото"), ("video", "Анализ видео"),
               ("compare", "Сравнить две даты"), ("settings", "Чувствительность"), ("web", "Веб-приложение"), ("lang", "Язык"),
               ("help", "Помощь")]
COMMANDS_EN = [("start", "Main menu"), ("photo", "Photo analysis"), ("video", "Video analysis"),
               ("compare", "Compare two dates"), ("settings", "Sensitivity"), ("web", "Web app"), ("lang", "Language"),
               ("help", "Help")]
IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp")
VID_EXT = (".mp4", ".mov", ".avi", ".mkv", ".m4v", ".webm")


def guess_lang(code):
    code = (code or "").lower()
    return "ru" if code.startswith("ru") else "en" if code.startswith("en") else "uz"


class Bot(AdminMixin):
    def __init__(self, token=None, tg=None, allowed=None, data_dir=None, sync=False):
        self.tg = tg or Telegram(token)
        env_allowed = os.environ.get("ALLOWED_USERS", "")
        self.allowed = set(allowed) if allowed is not None else {
            int(x) for x in env_allowed.replace(" ", "").split(",") if x.strip().lstrip("-").isdigit()}
        self.max_frames = int(os.environ.get("BOT_MAX_FRAMES", "60"))
        self.interval = float(os.environ.get("BOT_FRAME_INTERVAL", "2"))
        self.sync = sync
        self.pool = None if sync else ThreadPoolExecutor(max_workers=int(os.environ.get("BOT_WORKERS", "4")))
        self.photo_sem = threading.Semaphore(2)
        self.video_sem = threading.Semaphore(1)   # video xotirani ko'p oladi: bittadan
        self.lock = threading.Lock()
        self.users = {}
        self.stop = threading.Event()
        home = Path(data_dir or os.environ.get("CROP_MONITOR_HOME") or Path(__file__).resolve().parent.parent)
        self.store = home / "bot_users.json"
        ids = lambda v: {int(x) for x in v.replace(" ", "").split(",") if x.strip().lstrip("-").isdigit()}
        self.admins = ids(os.environ.get("ADMIN_IDS", ""))
        self.channel = os.environ.get("CHANNEL_ID", "").strip()
        uname = os.environ.get("CHANNEL_USERNAME", "").strip().lstrip("@") or (self.channel[1:] if self.channel.startswith("@") else "")
        ui.CFG["channel"] = uname
        self.require_sub = os.environ.get("REQUIRE_SUB", "").lower() in ("1", "true", "yes") and bool(self.channel)
        self.username = os.environ.get("BOT_USERNAME", "").strip().lstrip("@")
        ui.CFG["bot"] = self.username
        self.stats, self.queue, self.sub_cache, self.sched = {}, [], {}, None
        self._load()

    # ---------- foydalanuvchi holati ----------
    def _load(self):
        try:
            data = json.loads(self.store.read_text(encoding="utf-8"))
            users = data.get("users", data if "stats" not in data else {})
            for k, v in users.items():
                self.users[int(k)] = {"lang": v.get("lang", "uz"), "preset": v.get("preset", "std"), "seen": v.get("seen", ""),
                                      "mode": None, "first": None, "busy": False}
            self.stats = data.get("stats", {}) if isinstance(data.get("stats"), dict) else {}
            self.queue = data.get("queue", []) if isinstance(data.get("queue"), list) else []
        except Exception:
            pass

    def _save(self):
        try:
            self.store.parent.mkdir(parents=True, exist_ok=True)
            users = {str(k): {"lang": v["lang"], "preset": v["preset"], "seen": v.get("seen", "")} for k, v in self.users.items()}
            self.store.write_text(json.dumps({"users": users, "stats": self.stats, "queue": self.queue}), encoding="utf-8")
        except Exception as e:
            log.debug("holat saqlanmadi: %s", e)

    def bump(self, key):
        with self.lock:
            self.stats[key] = self.stats.get(key, 0) + 1
        self._save()

    def st(self, cid, code=None):
        with self.lock:
            new = cid not in self.users
            if new:
                self.users[cid] = {"lang": guess_lang(code), "preset": "std", "mode": None, "first": None, "busy": False}
            self.users[cid]["seen"] = now_local().date().isoformat()
        if new:
            self._save()
        return self.users[cid]

    # ---------- yordamchilar ----------
    def submit(self, fn, *a):
        if self.sync:
            return fn(*a)
        return self.pool.submit(self._guard, fn, *a)

    def _guard(self, fn, *a):
        try:
            fn(*a)
        except Exception:
            log.exception("ishlov berishda xato")

    def show(self, cid, mid, text, kb=None):
        """Mavjud xabarni tahrirlaydi, bo'lmasa yangisini yuboradi."""
        if mid:
            try:
                self.tg.edit(cid, mid, text, kb)
                return mid
            except Exception:
                pass
        return self.tg.send(cid, text, kb)["message_id"]

    def send_result(self, cid, jpg, text, kb=None):
        """Rasm + karta. Karta 1024 belgiga sig'sa sarlavha sifatida, aks holda alohida xabar."""
        if len(text) <= 1000:
            self.tg.photo(cid, jpg, text, kb)
        else:
            self.tg.photo(cid, jpg)
            self.tg.send(cid, text, kb)

    def fetch(self, file_id, size=None):
        if size and size > MAX_DL:
            raise TgError(413, "too big")
        try:
            info = self.tg.get_file_info(file_id)
        except TgError as e:
            if "too big" in e.desc.lower():
                raise TgError(413, "too big")
            raise
        return self.tg.download(info["file_path"], MAX_DL)

    # ---------- yangilanishlarni qayta ishlash ----------
    def handle(self, u):
        if "callback_query" in u:
            return self.on_callback(u["callback_query"])
        if "message" in u:
            return self.on_message(u["message"])

    def subscribed(self, uid):
        if not self.require_sub or uid in self.admins:
            return True
        if time.time() - self.sub_cache.get(uid, 0) < 600:
            return True
        try:
            ok = self.tg.get_chat_member(self.channel, uid).get("status") in ("creator", "administrator", "member", "restricted")
        except Exception as e:      # bot kanalda admin emas va hokazo: foydalanuvchini to'smaymiz
            log.warning("obuna tekshirib bo'lmadi (%s): ochiq qoldirildi", e)
            return True
        if ok:
            self.sub_cache[uid] = time.time()
        return ok

    def gate(self, cid, uid, lang):
        if self.subscribed(uid):
            return True
        self.tg.send(cid, ui.t(lang, "sub_gate"), ui.sub_kb(lang))
        return False

    def allowed_ok(self, uid):
        return not self.allowed or uid in self.allowed

    def on_message(self, m):
        cid = m["chat"]["id"]
        uid = (m.get("from") or {}).get("id", cid)
        s = self.st(cid, (m.get("from") or {}).get("language_code"))
        lang = s["lang"]
        text = (m.get("text") or "").strip()
        cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""

        if cmd == "/id":
            return self.tg.send(cid, f"🆔 <code>{uid}</code>")
        if not self.allowed_ok(uid):
            return self.tg.send(cid, ui.t(lang, "denied", id=uid))

        if cmd in ("/admin", "/panel") and self.is_admin(uid):
            s["mode"] = None
            return self.admin_panel(cid)
        if self.is_admin(uid) and s["mode"] in ("adm_post", "adm_bc") and not cmd:
            return self.admin_capture(cid, m, s)

        if cmd in ("/start", "/menu"):
            if cmd == "/start":
                self.bump("start")
            s["mode"], s["first"] = None, None
            return self.tg.send(cid, ui.t(lang, "welcome"), ui.menu_kb(lang))
        if cmd == "/help":
            return self.tg.send(cid, ui.t(lang, "help"), ui.after_kb(lang))
        if cmd == "/photo":
            s["mode"] = "photo"
            return self.tg.send(cid, ui.t(lang, "ask_photo"), ui.cancel_kb(lang))
        if cmd == "/video":
            s["mode"] = "video"
            return self.tg.send(cid, ui.t(lang, "ask_video", n=f"{self.interval:g}", m=self.max_frames), ui.cancel_kb(lang))
        if cmd == "/compare":
            s["mode"], s["first"] = "cmp1", None
            return self.tg.send(cid, ui.t(lang, "cmp_1"), ui.cancel_kb(lang))
        if cmd == "/web":
            u = ui.web_url()
            if not u:
                return self.tg.send(cid, ui.t(lang, "web_none"))
            return self.tg.send(cid, ui.t(lang, "web_msg"), ui.kb([[(ui.t(lang, "btn_web"), u)], [(ui.t(lang, "btn_menu"), "m:menu")]]))
        if cmd == "/settings":
            return self.tg.send(cid, ui.t(lang, "set_title"), ui.settings_kb(lang, s["preset"]))
        if cmd == "/lang":
            return self.tg.send(cid, ui.t(lang, "lang_title"), ui.lang_kb(lang))
        if cmd == "/cancel":
            s["mode"], s["first"] = None, None
            return self.tg.send(cid, ui.t(lang, "welcome"), ui.menu_kb(lang))

        kind, fid, size = self.media_of(m)
        if kind and not self.gate(cid, uid, lang):
            return
        if kind == "image":
            return self.on_image(cid, s, fid, size)
        if kind == "video":
            return self.on_video(cid, s, fid, size)
        return self.tg.send(cid, ui.t(lang, "unknown"), ui.menu_kb(lang))

    @staticmethod
    def media_of(m):
        if m.get("photo"):
            p = m["photo"][-1]
            return "image", p["file_id"], p.get("file_size")
        for key in ("video", "video_note", "animation"):
            if m.get(key):
                v = m[key]
                return "video", v["file_id"], v.get("file_size")
        d = m.get("document")
        if d:
            mime, name = (d.get("mime_type") or "").lower(), (d.get("file_name") or "").lower()
            if mime.startswith("image/") or name.endswith(IMG_EXT):
                return "image", d["file_id"], d.get("file_size")
            if mime.startswith("video/") or name.endswith(VID_EXT):
                return "video", d["file_id"], d.get("file_size")
        return None, None, None

    def on_callback(self, q):
        cid = q["message"]["chat"]["id"]
        mid = q["message"]["message_id"]
        uid = q["from"]["id"]
        s = self.st(cid, q["from"].get("language_code"))
        lang = s["lang"]
        self.tg.answer(q["id"])
        if not self.allowed_ok(uid):
            return self.tg.send(cid, ui.t(lang, "denied", id=uid))
        act, _, arg = q["data"].partition(":")
        key = q["data"]
        if act == "a":
            if self.is_admin(uid):
                s.setdefault("pend", None)
                return self.admin_callback(cid, mid, key, s)
            return
        if key == "sub:check":
            self.sub_cache.pop(uid, None)
            if self.subscribed(uid):
                return self.show(cid, mid, ui.t(lang, "sub_ok"), ui.menu_kb(lang))
            return self.tg.answer(q["id"], ui.t(lang, "sub_no"), alert=True)
        if key == "m:menu":
            s["mode"], s["first"] = None, None
            self.show(cid, mid, ui.t(lang, "welcome"), ui.menu_kb(lang))
        elif key == "m:photo":
            s["mode"] = "photo"
            self.show(cid, mid, ui.t(lang, "ask_photo"), ui.cancel_kb(lang))
        elif key == "m:video":
            s["mode"] = "video"
            self.show(cid, mid, ui.t(lang, "ask_video", n=f"{self.interval:g}", m=self.max_frames), ui.cancel_kb(lang))
        elif key == "m:cmp":
            s["mode"], s["first"] = "cmp1", None
            self.show(cid, mid, ui.t(lang, "cmp_1"), ui.cancel_kb(lang))
        elif key == "m:set":
            self.show(cid, mid, ui.t(lang, "set_title"), ui.settings_kb(lang, s["preset"]))
        elif key == "m:lang":
            self.show(cid, mid, ui.t(lang, "lang_title"), ui.lang_kb(lang))
        elif key == "m:help":
            self.show(cid, mid, ui.t(lang, "help"), ui.after_kb(lang))
        elif act == "s" and arg in service.PRESETS:
            s["preset"] = arg
            self._save()
            self.show(cid, mid, ui.t(lang, "set_title"), ui.settings_kb(lang, arg))
        elif act == "l" and arg in ui.LANGS:
            s["lang"] = arg
            self._save()
            self.show(cid, mid, ui.t(arg, "welcome"), ui.menu_kb(arg))

    # ---------- rasm ----------
    def claim(self, cid, s):
        with self.lock:
            if s["busy"]:
                self.tg.send(cid, ui.t(s["lang"], "busy"))
                return False
            s["busy"] = True
            return True

    def release(self, s):
        with self.lock:
            s["busy"] = False

    def on_image(self, cid, s, fid, size):
        if s["mode"] in ("cmp1", "cmp2"):
            return self.submit(self._compare, cid, s, fid, size)
        return self.submit(self._photo, cid, s, fid, size)

    def _photo(self, cid, s, fid, size):
        lang = s["lang"]
        if not self.claim(cid, s):
            return
        wait = None
        try:
            wait = self.tg.send(cid, ui.t(lang, "working"))["message_id"]
            data = self.fetch(fid, size)
            if not self.photo_sem.acquire(timeout=120):
                return self.tg.send(cid, ui.t(lang, "queue_full"))
            try:
                out = service.analyze_photo(data, s["preset"], lang)
            finally:
                self.photo_sem.release()
            self.send_result(cid, out.image, ui.photo_card(lang, out), ui.after_kb(lang))
            self.bump("photo")
        except TgError as e:
            self.tg.send(cid, ui.t(lang, "too_big") if e.code == 413 else ui.t(lang, "fail", e=ui.escape(e.desc)))
        except ValueError:
            self.tg.send(cid, ui.t(lang, "bad_image"))
        except Exception as e:
            log.exception("rasm tahlili")
            self.tg.send(cid, ui.t(lang, "fail", e=ui.escape(str(e)[:200])))
        finally:
            if wait:
                self.tg.delete(cid, wait)
            self.release(s)

    # ---------- solishtirish ----------
    def _compare(self, cid, s, fid, size):
        lang = s["lang"]
        if not self.claim(cid, s):
            return
        wait = None
        try:
            data = self.fetch(fid, size)
            service.decode(data)  # o'qib bo'ladimi, tekshirib olamiz
            if s["mode"] == "cmp1" or not s["first"]:
                s["first"], s["mode"] = data, "cmp2"
                return self.tg.send(cid, ui.t(lang, "cmp_2"), ui.cancel_kb(lang))
            first, s["first"], s["mode"] = s["first"], None, None
            wait = self.tg.send(cid, ui.t(lang, "working"))["message_id"]
            if not self.photo_sem.acquire(timeout=120):
                return self.tg.send(cid, ui.t(lang, "queue_full"))
            try:
                out = service.analyze_two(first, data, s["preset"])
            finally:
                self.photo_sem.release()
            self.send_result(cid, out.panel, ui.pair_card(lang, out), ui.after_kb(lang, "m:cmp", "btn_cmp"))
            self.bump("compare")
        except TgError as e:
            self.tg.send(cid, ui.t(lang, "too_big") if e.code == 413 else ui.t(lang, "fail", e=ui.escape(e.desc)))
        except ValueError:
            self.tg.send(cid, ui.t(lang, "bad_image"))
        except Exception as e:
            log.exception("solishtirish")
            self.tg.send(cid, ui.t(lang, "fail", e=ui.escape(str(e)[:200])))
        finally:
            if wait:
                self.tg.delete(cid, wait)
            self.release(s)

    # ---------- video ----------
    def on_video(self, cid, s, fid, size):
        return self.submit(self._video, cid, s, fid, size)

    def _video(self, cid, s, fid, size):
        lang = s["lang"]
        if not self.claim(cid, s):
            return
        mid = None
        tmp = None
        try:
            mid = self.tg.send(cid, ui.progress_text(lang, 0, "downloading"))["message_id"]
            data = self.fetch(fid, size)
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
                f.write(data)
                tmp = f.name
            del data
            last = [0.0]

            def progress(frac):
                now = time.time()
                if now - last[0] >= 2.5:
                    last[0] = now
                    try:
                        self.tg.edit(cid, mid, ui.progress_text(lang, frac))
                    except Exception:
                        pass

            self.tg.edit(cid, mid, ui.progress_text(lang, 0))
            if not self.video_sem.acquire(timeout=300):
                return self.tg.send(cid, ui.t(lang, "queue_full"))
            try:
                out = service.analyze_video(tmp, s["preset"], lang, self.interval, self.max_frames, progress)
            finally:
                self.video_sem.release()
            card = ui.video_card(lang, out)
            files = [("report.csv", out.csv_bytes), ("problems.kml", out.kml_bytes), ("report.txt", out.txt_bytes)]
            files = [(n, b) for n, b in files if b]
            kb_end = ui.after_kb(lang, "m:video", "btn_video")
            self.tg.edit(cid, mid, card, None if files else kb_end)
            if len(out.worst) >= 2:
                self.tg.album(cid, [(img, f"{ui.ICON[k]} {p:.0f}%") for k, p, img in out.worst])
            elif out.worst:
                k, p, img = out.worst[0]
                self.tg.photo(cid, img, f"{ui.ICON[k]} {p:.0f}%")
            for i, (name, b) in enumerate(files):
                self.tg.document(cid, name, b, kb=kb_end if i == len(files) - 1 else None)
            self.bump("video")
        except TgError as e:
            self.show(cid, mid, ui.t(lang, "too_big") if e.code == 413 else ui.t(lang, "fail", e=ui.escape(e.desc)))
        except Exception as e:
            log.exception("video tahlili")
            self.show(cid, mid, ui.t(lang, "fail", e=ui.escape(str(e)[:200])))
        finally:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
            self.release(s)

    # ---------- asosiy sikl ----------
    def start_background(self):
        """Bot nomini aniqlaydi va kanal jadvalini ishga tushiradi."""
        try:
            self.username = self.tg.get_me().get("username") or self.username
            ui.CFG["bot"] = self.username
            log.info("Bot: @%s", self.username)
        except Exception as e:
            log.warning("getMe: %s", e)
        if self.channel and self.username:
            self.sched = ChannelScheduler(self.tg, self.channel, self.username,
                                          parse_times(os.environ.get("POST_TIMES")), parse_days(os.environ.get("POST_DAYS")),
                                          state_path=self.store.with_name("channel_state.json"),
                                          on_error=self.notify_admins, extra_tick=self.process_queue)
            threading.Thread(target=self.sched.run, args=(self.stop,), daemon=True, name="channel").start()
        elif self.channel:
            log.warning("CHANNEL_ID berilgan, lekin bot nomi noma'lum: kanal jadvali yoqilmadi")
        if self.admins:
            log.info("Adminlar: %d ta", len(self.admins))

    def run_forever(self):
        self.start_background()
        self.tg.setup({None: COMMANDS_UZ, "ru": COMMANDS_RU, "en": COMMANDS_EN})
        log.info("Bot ishga tushdi (long polling)")
        offset, delay = None, 1
        while not self.stop.is_set():
            try:
                ups = self.tg.updates(offset)
                delay = 1
            except TgError as e:
                if e.code == 401:
                    log.error("Token noto'g'ri (401). Bot to'xtatildi.")
                    return
                if e.code == 409:
                    log.warning("409: shu token bilan boshqa nusxa ishlayapti, 15 s kutaman")
                    self.stop.wait(15)
                else:
                    log.warning("getUpdates: %s", e)
                    self.stop.wait(delay)
                    delay = min(delay * 2, 60)
                continue
            except Exception as e:
                log.warning("tarmoq xatosi: %s", e)
                self.stop.wait(delay)
                delay = min(delay * 2, 60)
                continue
            for u in ups:
                offset = u["update_id"] + 1
                self.submit(self.handle, u)


def run_with_restart(token):
    """server.py uchun: bot kutilmaganda yiqilsa, qayta ishga tushiradi."""
    while True:
        try:
            Bot(token).run_forever()
            return
        except Exception:
            log.exception("bot yiqildi, 10 s dan keyin qayta ishga tushadi")
            time.sleep(10)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    tok = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not tok:
        raise SystemExit("TELEGRAM_BOT_TOKEN o'rnatilmagan.")
    run_with_restart(tok)
