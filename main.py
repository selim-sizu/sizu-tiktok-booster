#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIZU TIKTOK BOOSTER v1
Owner channel: https://www.youtube.com/@salim_x_editx
Views / Likes / Followers request engine (TikTok mobile stats API)
"""

import os
import re
import sys
import time
import uuid
import random
import string
import threading
import subprocess
import webbrowser
from concurrent.futures import ThreadPoolExecutor

try:
    import requests
except ImportError:
    print("[-] 'requests' missing. Run:  pip install requests")
    sys.exit(1)

# ---------------------------------------------------------------- config
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
BANNER     = os.path.join(BASE_DIR, "banner.txt")
COOKIE_FILE= os.path.join(BASE_DIR, "cookies.txt")
MARKER     = os.path.expanduser("~/.ashura_booster_first_run")
YT_CHANNEL = "https://www.youtube.com/@salim_x_editx"

API        = "https://api16-normal-c-useast1a.tiktokv.com"
VIEW_URL   = API + "/aweme/v1/aweme/stats/"
LIKE_URL   = API + "/aweme/v1/commit/item/digg/"
FOLLOW_URL = API + "/aweme/v1/commit/follow/user/"
USERINFO   = "https://tikwm.com/api/user/info"

UA = ("com.zhiliaoapp.musically/2023009040 (Linux; U; Android 13; in_ID; "
      "Pixel 7; Build/TQ3A.230901.001; Cronet/TTNetVersion:b4d74d15 "
      "2023-06-13 QuicVersion:0144d38a 2022-11-28)")

G = "\033[1;32m"; C = "\033[1;36m"; Y = "\033[1;33m"
R = "\033[1;31m"; W = "\033[1;37m"; N = "\033[0m"

lock  = threading.Lock()
stats = {"ok": 0, "fail": 0, "done": 0}

# ---------------------------------------------------------------- helpers
def clear():
    os.system("clear" if os.name != "nt" else "cls")


def banner():
    clear()
    try:
        with open(BANNER, "r", encoding="utf-8") as f:
            print(C + f.read() + N)
    except FileNotFoundError:
        print(C + "ASHURA TIKTOK BOOSTER" + N)


def rnd_device_id():   return str(random.randint(10**18, 10**19 - 1))
def rnd_iid():         return str(random.randint(7*10**18, 8*10**18 - 1))
def rnd_hex(n=16):     return "".join(random.choices("0123456789abcdef", k=n))
def rnd_uuid():        return str(uuid.uuid4())


def load_cookies():
    """Optional: put raw sessionid in cookies.txt to make likes/follows stick."""
    if not os.path.exists(COOKIE_FILE):
        return None
    raw = open(COOKIE_FILE, "r", encoding="utf-8").read().strip()
    if not raw:
        return None
    if "sessionid=" in raw:
        return raw
    return "sessionid=" + raw


def base_params():
    return {
        "device_platform": "android", "os": "android", "ssmix": "a",
        "_rticket": str(int(time.time() * 1000)),
        "cdid": rnd_uuid(), "channel": "googleplay", "aid": "1233",
        "app_name": "musical_ly", "version_code": "300904",
        "version_name": "30.9.4", "manifest_version_code": "2023009040",
        "update_version_code": "2023009040", "ab_version": "30.9.4",
        "resolution": "1080*2400", "dpi": "420", "device_type": "Pixel 7",
        "device_brand": "google", "language": "in", "os_api": "33",
        "os_version": "13", "ac": "wifi", "is_pad": "0", "app_type": "normal",
        "sys_region": "ID", "timezone_name": "Asia/Jakarta",
        "timezone_offset": "25200", "host_abi": "arm64-v8a",
        "locale": "in_ID", "region": "ID", "app": "trill",
        "tz_name": "Asia/Jakarta", "tz_offset": "25200",
        "device_id": rnd_device_id(), "iid": rnd_iid(),
        "openudid": rnd_hex(16), "uuid": rnd_uuid(),
        "device_id_type": "android_id",
    }


def headers():
    h = {
        "User-Agent": UA,
        "Accept-Encoding": "gzip",
        "Connection": "keep-alive",
    }
    ck = load_cookies()
    if ck:
        h["Cookie"] = ck
    return h


def open_url(url):
    for cmd in (["termux-open-url", url],
                ["am", "start", "-a", "android.intent.action.VIEW", "-d", url]):
        try:
            subprocess.run(cmd, check=True, timeout=30,
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
            return True
        except Exception:
            continue
    try:
        webbrowser.open(url)
        return True
    except Exception:
        return False


def extract_video_id(url):
    url = url.strip()
    if not url:
        return None
    if "vm.tiktok.com" in url or "vt.tiktok.com" in url or "/t/" in url:
        try:
            url = requests.head(url, allow_redirects=True, timeout=15,
                                headers={"User-Agent": "Mozilla/5.0"}).url
        except Exception:
            pass
    m = re.search(r"/video/(\d{15,})", url) or re.search(r"\b(\d{17,25})\b", url)
    return m.group(1) if m else None


def extract_username(url):
    m = re.search(r"@([A-Za-z0-9._]{2,30})", url)
    return m.group(1) if m else None


def resolve_user_id(username):
    try:
        r = requests.get(USERINFO, params={"unique_id": username}, timeout=20)
        j = r.json()
        data = j.get("data") or {}
        uid = data.get("user_id") or data.get("id")
        sec = data.get("sec_uid")
        return uid, sec
    except Exception:
        return None, None


# ---------------------------------------------------------------- progress
def progress(total):
    with lock:
        d, ok, f = stats["done"], stats["ok"], stats["fail"]
    pct = (d / total * 100) if total else 100
    filled = int(pct // 3)
    bar = "█" * filled + "░" * (33 - filled)
    sys.stdout.write(
        f"\r{C}[{bar}]{N} {pct:5.1f}%   {G}OK:{ok}{N}   {R}FAIL:{f}{N}   "
    )
    sys.stdout.flush()


def run_engine(task_fn, total, workers):
    stats.update({"ok": 0, "fail": 0, "done": 0})
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(task_fn) for _ in range(total)]
        for fu in futures:
            try:
                res = fu.result()
            except Exception:
                res = False
            with lock:
                stats["done"] += 1
                stats["ok" if res else "fail"] += 1
            progress(total)
    print("\n")


def ok(resp):
    return resp is not None and resp.status_code == 200 and '"status_code":0' in resp.text


# ---------------------------------------------------------------- engines
def send_view(item_id):
    p = base_params()
    p.update({
        "item_id": item_id, "item_ids": "[" + item_id + "]",
        "play_delta": "1", "aweme_type": "0", "is_play": "1",
    })
    try:
        return ok(requests.post(VIEW_URL, params=p, headers=headers(), timeout=20))
    except Exception:
        return False


def send_like(item_id):
    p = base_params()
    p.update({"aweme_id": item_id, "type": "1"})
    try:
        return ok(requests.post(LIKE_URL, params=p, headers=headers(), timeout=20))
    except Exception:
        return False


def send_follow(uid, sec_uid):
    p = base_params()
    p.update({"user_id": uid, "sec_user_id": sec_uid or "", "type": "1",
              "channel_id": "0"})
    try:
        return ok(requests.post(FOLLOW_URL, params=p, headers=headers(), timeout=20))
    except Exception:
        return False


# ---------------------------------------------------------------- flows
def ask_amount(default=1000, hard_max=200000):
    raw = input(f"{Y}[?] Koto amount? (default {default}, max {hard_max}): {N}").strip()
    if not raw:
        return default
    try:
        n = int(raw)
    except ValueError:
        print(f"{R}[!] Number na, default {default} use hocche.{N}")
        return default
    return max(1, min(n, hard_max))


def ask_workers():
    raw = input(f"{Y}[?] Threads? (default 25, max 60): {N}").strip()
    try:
        return max(1, min(int(raw or 25), 60))
    except ValueError:
        return 25


def flow_view():
    banner()
    url = input(f"{W}[>] TikTok video URL paste koro:{N} ").strip()
    vid = extract_video_id(url)
    if not vid:
        print(f"{R}[!] Valid TikTok video URL paoa gelo na.{N}")
        return
    amount = ask_amount(1000)
    workers = ask_workers()
    print(f"\n{C}[*] Video ID: {vid}{N}")
    print(f"{C}[*] {amount} view request pathacchi...{N}\n")
    run_engine(lambda: send_view(vid), amount, workers)
    print(f"{G}[✓] Done — O:{stats['ok']}  F:{stats['fail']}{N}")
    print(f"{Y}[i] TikTok count refresh hote 1-5 min lagte pare.{N}")
    input(f"\n{W}Enter chapo menu te firte...{N}")


def flow_like():
    banner()
    url = input(f"{W}[>] TikTok video URL paste koro:{N} ").strip()
    vid = extract_video_id(url)
    if not vid:
        print(f"{R}[!] Valid video URL na.{N}")
        return
    amount = ask_amount(500)
    workers = ask_workers()
    if not load_cookies():
        print(f"{Y}[i] cookies.txt nai — like request pathabe but TikTok sob stick nao korte pare.{N}")
    print(f"\n{C}[*] {amount} like request pathacchi...{N}\n")
    run_engine(lambda: send_like(vid), amount, workers)
    print(f"{G}[✓] Done — O:{stats['ok']}  F:{stats['fail']}{N}")
    input(f"\n{W}Enter chapo menu te firte...{N}")


def flow_follow():
    banner()
    url = input(f"{W}[>] TikTok profile URL paste koro (@username):{N} ").strip()
    uname = extract_username(url)
    if not uname:
        print(f"{R}[!] Username paoa gelo na.{N}")
        return
    print(f"{C}[*] @{uname} resolve korchi...{N}")
    uid, sec = resolve_user_id(uname)
    if not uid:
        print(f"{R}[!] User ID resolve holo na (API limit / private account).{N}")
        return
    print(f"{G}[+] User ID: {uid}{N}")
    amount = ask_amount(300)
    workers = ask_workers()
    print(f"\n{C}[*] {amount} follow request pathacchi...{N}\n")
    run_engine(lambda: send_follow(uid, sec), amount, workers)
    print(f"{G}[✓] Done — O:{stats['ok']}  F:{stats['fail']}{N}")
    input(f"\n{W}Enter chapo menu te firte...{N}")


# ---------------------------------------------------------------- main
def first_run():
    if os.path.exists(MARKER):
        return
    banner()
    print(f"{Y}━━━━━━━━━━ FIRST RUN ━━━━━━━━━━{N}")
    print(f"{W}Channel support korte hobe — YouTube khulche...{N}")
    print(f"{C}{YT_CHANNEL}{N}\n")
    open_url(YT_CHANNEL)
    input(f"{Y}[?] Channel dekho, back koro, tarpor Enter chapo:{N} ")
    try:
        open(MARKER, "w").write("1")
    except Exception:
        pass


def menu():
    banner()
    print(f"{C}[1]{N} Fake Views      (video URL)")
    print(f"{C}[2]{N} Fake Followers  (profile URL)")
    print(f"{C}[3]{N} Fake Likes      (video URL)")
    print(f"{C}[4]{N} Exit")
    print(f"\n{W}YT:{N} {C}{YT_CHANNEL}{N}")
    if load_cookies():
        print(f"{G}[+] cookies.txt loaded (better success rate){N}")
    else:
        print(f"{Y}[-] cookies.txt nai (optional){N}")


def main():
    first_run()
    while True:
        menu()
        try:
            ch = input(f"\n{W}choose> {N}").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye 👋")
            return
        if ch == "1":
            flow_view()
        elif ch == "2":
            flow_follow()
        elif ch == "3":
            flow_like()
        elif ch in ("4", "q", "exit"):
            print(f"{G}Bye — {YT_CHANNEL}{N}")
            return
        else:
            print(f"{R}[!] 1/2/3/4 ekta dao.{N}")
            time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{G}Stopped.{N}")
