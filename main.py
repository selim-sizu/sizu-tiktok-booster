#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIZU TIKTOK BOOSTER v1.1
Owner channel: https://www.youtube.com/@salim_x_editx
Fix: warm-up play, X-Khronos, X-SS-STUB, host rotate, JSON status, short-link
"""

import os
import re
import sys
import json
import time
import uuid
import random
import hashlib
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
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
BANNER      = os.path.join(BASE_DIR, "banner.txt")
COOKIE_FILE = os.path.join(BASE_DIR, "cookies.txt")
MARKER      = os.path.expanduser("~/.ashura_booster_first_run")
YT_CHANNEL  = "https://www.youtube.com/@salim_x_editx"

VIEW_HOSTS = [
    "https://api16-normal-c-useast1a.tiktokv.com",
    "https://api19-normal-c-useast1a.tiktokv.com",
    "https://api16-normal-useast5.tiktokv.com",
    "https://api-h2.tiktokv.com",
]
DETAIL   = "/aweme/v1/aweme/detail/"
VIEW     = "/aweme/v1/aweme/stats/"
LIKE     = "/aweme/v1/commit/item/digg/"
FOLLOW   = "/aweme/v1/commit/follow/user/"
USERINFO = "https://tikwm.com/api/user/info"

UA_APP = ("com.zhiliaoapp.musically/2023009040 (Linux; U; Android 13; in_ID; "
          "Pixel 7; Build/TQ3A.230901.001; Cronet/TTNetVersion:b4d74d15 "
          "2023-06-13 QuicVersion:0144d38a 2022-11-28)")
UA_WEB = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36")

G = "\033[1;32m"; C = "\033[1;36m"; Y = "\033[1;33m"
R = "\033[1;31m"; W = "\033[1;37m"; N = "\033[0m"

lock  = threading.Lock()
stats = {"ok": 0, "fail": 0, "done": 0}

# ---------------------------------------------------------------- base
def clear():
    os.system("clear" if os.name != "nt" else "cls")


def banner():
    clear()
    try:
        with open(BANNER, "r", encoding="utf-8") as f:
            print(C + f.read() + N)
    except FileNotFoundError:
        print(C + "ASHURA TIKTOK BOOSTER" + N)


def rnd_device_id(): return str(random.randint(10**18, 10**19 - 1))
def rnd_iid():       return str(random.randint(7 * 10**18, 8 * 10**18 - 1))
def rnd_hex(n=16):   return "".join(random.choices("0123456789abcdef", k=n))


def load_cookies():
    if not os.path.exists(COOKIE_FILE):
        return None
    raw = open(COOKIE_FILE, "r", encoding="utf-8").read().strip()
    if not raw:
        return None
    return raw if "sessionid=" in raw else "sessionid=" + raw


def make_identity():
    return {
        "device_id": rnd_device_id(), "iid": rnd_iid(),
        "openudid": rnd_hex(16), "uuid": str(uuid.uuid4()),
        "cdid": str(uuid.uuid4()),
    }


def build_params(ident, extra=None):
    p = {
        "device_platform": "android", "os": "android", "ssmix": "a",
        "_rticket": str(int(time.time() * 1000)),
        "channel": "googleplay", "aid": "1233",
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
        "device_id": ident["device_id"], "iid": ident["iid"],
        "openudid": ident["openudid"], "uuid": ident["uuid"],
        "cdid": ident["cdid"], "device_id_type": "android_id",
    }
    if extra:
        p.update(extra)
    return p


def signed_headers(body=""):
    h = {
        "User-Agent": UA_APP,
        "Accept-Encoding": "gzip, deflate",
        "X-Khronos": str(int(time.time())),
        "X-SS-STUB": hashlib.md5(body.encode()).hexdigest(),
        "X-Requested-With": "com.zhiliaoapp.musically",
        "Referer": "https://www.tiktok.com/",
        "Connection": "keep-alive",
    }
    ck = load_cookies()
    if ck:
        h["Cookie"] = ck
    return h


def api_ok(r):
    if r is None or r.status_code != 200:
        return False
    try:
        return r.json().get("status_code") == 0
    except Exception:
        return False


def open_url(url):
    for cmd in (["termux-open-url", url],
                ["am", "start", "-a", "android.intent.action.VIEW", "-d", url]):
        try:
            subprocess.run(cmd, check=True, timeout=30,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            continue
    try:
        webbrowser.open(url)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- url
def resolve_url(url):
    """vt.tiktok.com / vm.tiktok.com short link thik kore. GET use kori, HEAD na."""
    url = url.strip()
    if "vm.tiktok.com" in url or "vt.tiktok.com" in url or "/t/" in url:
        try:
            r = requests.get(url, allow_redirects=True, timeout=20,
                             headers={"User-Agent": UA_WEB})
            return r.url
        except Exception:
            return url
    return url


def extract_video_id(url):
    url = resolve_url(url)
    m = (re.search(r"/video/(\d{15,})", url)
         or re.search(r"/v/(\d{15,})", url))
    return m.group(1) if m else None


def extract_username(url):
    m = re.search(r"@([A-Za-z0-9._]{2,30})", resolve_url(url))
    return m.group(1) if m else None


def resolve_user_id(username):
    try:
        j = requests.get(USERINFO, params={"unique_id": username}, timeout=20).json()
        d = j.get("data") or {}
        return d.get("user_id") or d.get("id"), d.get("sec_uid")
    except Exception:
        return None, None


def current_views(vid):
    """Read-back jonno only."""
    try:
        j = requests.get(USERINFO, params={"aweme_id": vid}, timeout=15).json()
        return (j.get("data") or {}).get("play_count", "?")
    except Exception:
        return "?"


# ---------------------------------------------------------------- progress
def progress(total):
    with lock:
        d, ok, f = stats["done"], stats["ok"], stats["fail"]
    pct = (d / total * 100) if total else 100
    filled = int(pct // 3)
    bar = "█" * filled + "░" * (33 - filled)
    sys.stdout.write(f"\r{C}[{bar}]{N} {pct:5.1f}%   {G}OK:{ok}{N}   {R}FAIL:{f}{N}   ")
    sys.stdout.flush()


def run_engine(task_fn, total, workers):
    stats.update({"ok": 0, "fail": 0, "done": 0})
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(task_fn) for _ in range(total)]
        for fu in futs:
            try:
                res = fu.result()
            except Exception:
                res = False
            with lock:
                stats["done"] += 1
                stats["ok" if res else "fail"] += 1
            progress(total)
    print("\n")


# ---------------------------------------------------------------- engines
def view_task(vid):
    """Play dekhe → stats pathai. Eta actual view register kore."""
    ident = make_identity()
    for _ in range(2):
        host = random.choice(VIEW_HOSTS)
        s = requests.Session()
        try:
            # 1) warm-up: video ta "dekhlam"
            s.get(host + DETAIL,
                  params=build_params(ident, {"aweme_id": vid}),
                  headers=signed_headers(), timeout=15)
            time.sleep(random.uniform(0.25, 0.9))
            # 2) play beacon
            p = build_params(ident, {
                "item_id": vid, "item_ids": json.dumps([vid]),
                "play_delta": "1", "aweme_type": "0",
            })
            r = s.post(host + VIEW, params=p, headers=signed_headers(), timeout=15)
            if api_ok(r):
                return True
        except Exception:
            pass
        finally:
            try:
                s.close()
            except Exception:
                pass
    return False


def like_task(vid):
    ident = make_identity()
    for _ in range(2):
        host = random.choice(VIEW_HOSTS)
        s = requests.Session()
        try:
            s.get(host + DETAIL,
                  params=build_params(ident, {"aweme_id": vid}),
                  headers=signed_headers(), timeout=15)
            time.sleep(random.uniform(0.2, 0.7))
            p = build_params(ident, {"aweme_id": vid, "type": "1"})
            r = s.post(host + LIKE, params=p, headers=signed_headers(), timeout=15)
            if api_ok(r):
                return True
        except Exception:
            pass
        finally:
            try:
                s.close()
            except Exception:
                pass
    return False


def follow_task(uid, sec):
    ident = make_identity()
    for _ in range(2):
        host = random.choice(VIEW_HOSTS)
        s = requests.Session()
        try:
            p = build_params(ident, {"user_id": uid, "sec_user_id": sec or "",
                                     "type": "1", "channel_id": "0"})
            r = s.post(host + FOLLOW, params=p, headers=signed_headers(), timeout=15)
            if api_ok(r):
                return True
        except Exception:
            pass
        finally:
            try:
                s.close()
            except Exception:
                pass
    return False


# ---------------------------------------------------------------- flows
def ask_amount(default=1000, hard_max=200000):
    raw = input(f"{Y}[?] Koto amount? (default {default}, max {hard_max}): {N}").strip()
    if not raw:
        return default
    try:
        n = int(raw)
    except ValueError:
        return default
    return max(1, min(n, hard_max))


def ask_workers(default=12):
    raw = input(f"{Y}[?] Threads? (default {default}, max 40): {N}").strip()
    try:
        return max(1, min(int(raw or default), 40))
    except ValueError:
        return default


def flow_view():
    banner()
    url = input(f"{W}[>] TikTok video URL paste koro (short link o cholbe):{N} ").strip()
    vid = extract_video_id(url)
    if not vid:
        print(f"{R}[!] Video ID ber korte parlam na. Full URL (/video/123...) dao.{N}")
        return
    before = current_views(vid)
    amount = ask_amount(1000)
    workers = ask_workers(12)
    print(f"\n{C}[*] Video ID : {vid}{N}")
    print(f"{C}[*] Age view  : {before}{N}")
    print(f"{C}[*] {amount} request (warm-up soho) pathacchi...{N}\n")
    run_engine(lambda: view_task(vid), amount, workers)
    print(f"{G}[✓] Done — O:{stats['ok']}  F:{stats['fail']}{N}")
    print(f"{Y}[i] 3-10 min por check kor. TikTok count cache kore.{N}")
    print(f"{Y}[i] Refresh korle play count dekhbi.{N}")
    input(f"\n{W}Enter chapo menu...{N}")


def flow_like():
    banner()
    url = input(f"{W}[>] TikTok video URL paste koro:{N} ").strip()
    vid = extract_video_id(url)
    if not vid:
        print(f"{R}[!] Video ID paoa gelo na.{N}")
        return
    amount = ask_amount(300)
    workers = ask_workers(10)
    if not load_cookies():
        print(f"{Y}[i] cookies.txt nai — like stick nao korte pare.{N}")
    print(f"\n{C}[*] {amount} like request...{N}\n")
    run_engine(lambda: like_task(vid), amount, workers)
    print(f"{G}[✓] Done — O:{stats['ok']}  F:{stats['fail']}{N}")
    input(f"\n{W}Enter chapo menu...{N}")


def flow_follow():
    banner()
    url = input(f"{W}[>] TikTok profile URL (@username):{N} ").strip()
    uname = extract_username(url)
    if not uname:
        print(f"{R}[!] Username paoa gelo na.{N}")
        return
    print(f"{C}[*] @{uname} resolve korchi...{N}")
    uid, sec = resolve_user_id(uname)
    if not uid:
        print(f"{R}[!] User ID resolve holo na (private / API limit).{N}")
        return
    print(f"{G}[+] User ID: {uid}{N}")
    amount = ask_amount(200)
    workers = ask_workers(8)
    print(f"\n{C}[*] {amount} follow request...{N}\n")
    run_engine(lambda: follow_task(uid, sec), amount, workers)
    print(f"{G}[✓] Done — O:{stats['ok']}  F:{stats['fail']}{N}")
    input(f"\n{W}Enter chapo menu...{N}")


def flow_debug():
    """Ek request er raw response dekhao — diagnose er jonno."""
    banner()
    print(f"{Y}━ DEBUG (1 ta request only) ━{N}\n")
    url = input(f"{W}[>] TikTok video URL:{N} ").strip()
    vid = extract_video_id(url)
    if not vid:
        print(f"{R}[!] ID paoa gelo na.{N}")
        return
    host = random.choice(VIEW_HOSTS)
    ident = make_identity()
    s = requests.Session()
    print(f"{C}[*] host: {host}{N}")
    print(f"{C}[*] id  : {vid}{N}\n")
    try:
        w = s.get(host + DETAIL, params=build_params(ident, {"aweme_id": vid}),
                  headers=signed_headers(), timeout=20)
        print(f"{Y}[warm] {w.status_code} len={len(w.text)}{N}")
    except Exception as e:
        print(f"{R}[warm err] {e}{N}")
    time.sleep(0.5)
    try:
        p = build_params(ident, {"item_id": vid, "item_ids": json.dumps([vid]),
                                 "play_delta": "1", "aweme_type": "0"})
        r = s.post(host + VIEW, params=p, headers=signed_headers(), timeout=20)
        print(f"{Y}[stat] {r.status_code}{N}")
        print(f"{W}{r.text[:400]}{N}")
    except Exception as e:
        print(f"{R}[stat err] {e}{N}")
    finally:
        s.close()
    input(f"\n{W}Enter chapo menu...{N}")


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
    print(f"{C}[4]{N} Debug            (1 request raw output)")
    print(f"{C}[5]{N} Exit")
    print(f"\n{W}YT:{N} {C}{YT_CHANNEL}{N}")
    print(f"{G if load_cookies() else Y}"
          f"{'[+] cookies.txt loaded' if load_cookies() else '[-] cookies.txt nai (optional)'}{N}")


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
        elif ch == "4":
            flow_debug()
        elif ch in ("5", "q", "exit"):
            print(f"{G}Bye — {YT_CHANNEL}{N}")
            return
        else:
            print(f"{R}[!] 1-5 ekta dao.{N}")
            time.sleep(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{G}Stopped.{N}")
