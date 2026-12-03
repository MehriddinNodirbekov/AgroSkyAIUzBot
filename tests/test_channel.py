"""Kanal, jadval va admin panel sinovlari (soxta Telegram bilan)."""
import sys
import tempfile
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot import ui  # noqa: E402
from bot.channel import (ChannelScheduler, caption, parse_days, parse_times, render_card,  # noqa: E402
                         slot_number, tip_at, tz)
from bot.main import Bot  # noqa: E402
from bot.tgapi import TgError  # noqa: E402
from bot.tips import TIPS  # noqa: E402
from tests.test_bot import FakeTG, msg  # noqa: E402


class TG2(FakeTG):
    def __init__(self):
        super().__init__()
        self.copies, self.members, self.fail_copy = [], {}, set()

    def copy(self, chat_id, from_chat_id, message_id, reply_markup=None):
        if chat_id in self.fail_copy:
            raise TgError(403, "Forbidden: bot was blocked by the user")
        self.copies.append((chat_id, from_chat_id, message_id, reply_markup))
        return {"message_id": 1}

    def get_me(self): return {"username": "TestBot"}
    def member_count(self, c): return 7
    def get_chat_member(self, c, uid):
        if uid not in self.members:
            return {"status": "left"}
        return {"status": "member"}


def cb(data, uid=1, mid=9):
    return {"callback_query": {"id": "c", "data": data, "from": {"id": uid, "language_code": "uz"},
                               "message": {"chat": {"id": uid}, "message_id": mid}}}


def mkbot(tmp, **env):
    import os
    for k in ("ADMIN_IDS", "CHANNEL_ID", "REQUIRE_SUB", "BOT_USERNAME"):
        os.environ.pop(k, None)
    os.environ.update({"ADMIN_IDS": "1", "CHANNEL_ID": "@agro", "BOT_USERNAME": "TestBot", **env})
    tg = TG2()
    return Bot(tg=tg, allowed=[], data_dir=tmp, sync=True), tg


def test_tips_and_cards():
    assert len(TIPS) >= 36
    for t in TIPS:
        assert len(caption(t, "TestBot")) <= 1024, t["title"]
    jpg = render_card(TIPS[0])
    assert jpg[:2] == b"\xff\xd8" and len(jpg) > 20000


def test_slots_and_schedule():
    days = parse_days("daily")
    assert slot_number(date(2026, 1, 1), 0, 1, days) == 0
    assert slot_number(date(2026, 1, 11), 0, 1, days) == 10
    assert tip_at(date(2026, 1, 1)) != tip_at(date(2026, 1, 2))
    assert parse_days("mon,thu") == {0, 3}
    assert [t.strftime("%H:%M") for t in parse_times("18:00, 09:00")] == ["09:00", "18:00"]
    with tempfile.TemporaryDirectory() as tmp:
        tg = TG2()
        s = ChannelScheduler(tg, "@agro", "TestBot", [dtime(9, 0)], {0, 1, 2, 3, 4, 5, 6}, Path(tmp) / "st.json")
        d = datetime(2026, 12, 3, tzinfo=tz())
        assert s.tick(d.replace(hour=8, minute=59)) == 0          # hali erta
        assert s.tick(d.replace(hour=9, minute=1)) == 1           # vaqti keldi
        assert s.tick(d.replace(hour=9, minute=5)) == 0           # takrorlanmaydi
        assert s.tick(d.replace(hour=11, minute=0)) == 0          # oyna o'tdi
        assert len([k for k in tg.log if k[0] == "photo"]) == 1
        # qayta ishga tushsa ham (holat fayldan) takror chiqmaydi
        s2 = ChannelScheduler(tg, "@agro", "TestBot", [dtime(9, 0)], {0, 1, 2, 3, 4, 5, 6}, Path(tmp) / "st.json")
        assert s2.tick(d.replace(hour=9, minute=10)) == 0
        slot, tip = s.next_slot(d.replace(hour=10))
        assert slot.day == 4 and slot.hour == 9 and tip
        # faqat dushanba/payshanba
        s3 = ChannelScheduler(tg, "@agro", "TestBot", [dtime(9, 0)], {0, 3})
        assert s3.tick(datetime(2026, 12, 2, 9, 1, tzinfo=tz())) == 0   # chorshanba
        assert s3.tick(datetime(2026, 12, 3, 9, 1, tzinfo=tz())) == 1   # payshanba


def test_growth_buttons():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mkbot(tmp)
        bot.handle(msg(text="/start"))
        urls = [b["url"] for r in tg.last("send")["kb"]["inline_keyboard"] for b in r if "url" in b]
        assert "https://t.me/agro" in urls
        assert any(u.startswith("https://t.me/share/url?url=https%3A%2F%2Ft.me%2FTestBot") for u in urls)


def test_admin_post_now_and_schedule():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mkbot(tmp)
        bot.handle(msg(text="/admin"))
        assert "Admin panel" in tg.last("send")["text"]
        bot.handle(cb("a:post"))
        bot.handle(msg(text="Salom kanal", message_id=55))          # post matni
        assert tg.copies[-1][:3] == (1, 1, 55)                       # avval ko'rsatadi
        bot.handle(cb("a:go"))
        assert tg.copies[-1][0] == "@agro" and tg.copies[-1][3]      # kanalga, tugma bilan
        # rejalashtirish
        bot.handle(cb("a:post")); bot.handle(msg(text="Ertaga", message_id=56))
        bot.handle(cb("a:btn"))
        bot.handle(cb("a:at:09:00"))
        assert len(bot.queue) == 1 and bot.queue[0]["btn"] is False
        before = len(tg.copies)
        bot.process_queue(datetime.fromtimestamp(bot.queue[0]["when"] + 5, tz()))
        assert not bot.queue and tg.copies[before][0] == "@agro" and tg.copies[before][3] is None
        # bekor qilish
        bot.handle(cb("a:post")); bot.handle(msg(text="x", message_id=57)); bot.handle(cb("a:at:18:00"))
        qid = bot.queue[0]["id"]
        bot.handle(cb(f"a:qd:{qid}"))
        assert not bot.queue


def test_admin_only():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mkbot(tmp)
        n = len(tg.log)
        bot.handle({"message": {"chat": {"id": 5}, "from": {"id": 5}, "text": "/admin"}})
        assert "Admin panel" not in str(tg.log[n:])
        bot.handle(cb("a:tipnow", uid=5))
        assert not [k for k in tg.log[n:] if k[0] == "photo"]


def test_tip_now_and_stats():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mkbot(tmp)
        bot.handle(cb("a:tipnow"))
        assert tg.last("photo")["caption"].count("@TestBot") == 1
        bot.handle(cb("a:stats"))
        assert "Statistika" in tg.last("edit")["text"]


def test_broadcast():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mkbot(tmp)
        for u in (10, 11, 12):
            bot.st(u)
        tg.fail_copy.add(12)
        import bot.admin as adm
        adm.time.sleep = lambda *_: None
        bot.handle(msg(text="/admin")); bot.handle(cb("a:bc"))
        bot.handle(msg(text="Yangilik!", message_id=70))
        bot.handle(cb("a:bcgo"))
        got = {c[0] for c in tg.copies if c[2] == 70}
        assert {10, 11} <= got and 12 not in bot.users
        assert "yuborildi <b>2</b>" in tg.last("send")["text"]


def test_force_subscribe():
    with tempfile.TemporaryDirectory() as tmp:
        bot, tg = mkbot(tmp, REQUIRE_SUB="1")
        tg.files["p"] = b"x"
        bot.handle({"message": {"chat": {"id": 8}, "from": {"id": 8}, "photo": [{"file_id": "p"}]}})
        assert "obuna bo'ling" in tg.last("send")["text"]
        bot.handle(cb("sub:check", uid=8))                         # hali obuna emas
        assert "obuna" not in tg.last("edit")["text"] if tg.kinds().count("edit") else True
        tg.members[8] = 1
        bot.handle(cb("sub:check", uid=8))
        assert "Rahmat" in tg.last("edit")["text"]
        # admin hech qachon to'silmaydi
        assert bot.subscribed(1) is True


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
    print("OK: kanal sinovlari o'tdi")
