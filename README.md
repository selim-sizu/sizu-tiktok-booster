# SIZU TIKTOK BOOSTER v1

Termux-only TikTok view / like / follower request bot.
Owner channel → https://www.youtube.com/@salim_x_editx

## Install (Termux)

```bash
pkg update -y && pkg upgrade -y
pkg install -y python git termux-api
pip install requests
git clone https://github.com/<USER>/sizu-tiktok-booster.git
cd ashura-tiktok-booster
python main.py
```

> `termux-open-url` works only if the **Termux:API** app (F-Droid) is installed.
> Without it, `am` / `webbrowser` fallback is used automatically.

## Optional — make likes/follows stick

Create `cookies.txt` and paste your raw `sessionid` value (from a browser
devtools → cookies → tiktok.com). One line, nothing else.

## Limit notes

- Views: TikTok rate-limits per device ID, expect partial fails on big runs.
- Likes/Followers: without `cookies.txt` the API call succeeds but TikTok may
  not persist it (no signature / no session).
- Big amounts → lower threads (25) to avoid 429.
