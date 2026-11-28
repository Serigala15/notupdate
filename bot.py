#!/usr/bin/env python3
"""
███╗   ██╗███████╗██╗  ██╗ ██████╗ ██████╗ 
████╗  ██║██╔════╝╚██╗██╔╝██╔═══██╗██╔══██╗
██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║██████╔╝
██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║██╔══██╗
██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝██║  ██║
╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝
NEXOR NOTX MINER ULTRA MASTER EDITION (CLEAN UI & SILENT ENGINE)
Features: Full Reward Sync | Mining-Msg Filter | Adsgram 2-Step Handler
Version: v1.8.4 | Developer: @c4nexor | Channel: t.me/c4coins
"""

import asyncio
import html
import json
import logging
import os
import re
import sys
import time
import urllib.parse
import requests

# ==================== [ LOGGING & SILENCER ] ====================
logging.getLogger("telethon").setLevel(logging.CRITICAL)
logging.getLogger("asyncio").setLevel(logging.CRITICAL)

from telethon import functions
from telethon.sync import TelegramClient

# ==================== [ TELEGRAM CONFIGURATION ] ====================
API_ID = 31810886
API_HASH = "8cfcea6500abce782ec0596b3fbc89b2"
BOT_USERNAME = "NOTX_MINER_BOT"

SESSIONS_DIR = "sessions"
ACCOUNTS_FILE = "notx_accounts.json"

if not os.path.exists(SESSIONS_DIR):
    os.makedirs(SESSIONS_DIR)

# ==================== [ NEXOR THEME COLORS ] ====================
G1 = "\033[38;5;45m"
CYAN = "\033[1;36m"
GREEN = "\033[1;32m"
YELLOW = "\033[1;33m"
PURPLE = "\033[1;35m"
RED = "\033[1;31m"
BLUE = "\033[1;34m"
WHITE = "\033[1;37m"
GRAY = "\033[1;30m"
RESET = "\033[0m"
BOLD = "\033[1m"


# ==================== [ UI HELPERS & TIMERS ] ====================
def clear_screen():
    os.system("clear" if os.name == "posix" else "cls")


def format_duration(seconds):
    seconds = max(0.0, float(seconds))
    if seconds < 60:
        return f"{seconds:.1f}s"
    mins, secs = divmod(int(round(seconds)), 60)
    hrs, mins = divmod(mins, 60)
    if hrs > 0:
        return f"{hrs}h {mins}m {secs}s ({seconds:.1f}s)"
    return f"{mins}m {secs}s ({seconds:.1f}s)"


async def animated_timer(seconds, label="Processing"):
    if seconds <= 0:
        return
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    steps = max(1, int(seconds * 10))
    for i in range(steps):
        f = frames[i % len(frames)]
        rem = max(0.0, seconds - (i * 0.1))
        bar_len = 10
        filled = int((1 - (rem / seconds)) * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        sys.stdout.write(
            f"\r {CYAN}{f}{RESET} {label} {YELLOW}{rem:.1f}s{RESET}"
            f" [{GREEN}{bar}{RESET}]  "
        )
        sys.stdout.flush()
        await asyncio.sleep(0.1)
    sys.stdout.write("\r" + " " * 78 + "\r")
    sys.stdout.flush()


# ==================== [ STORAGE HELPERS ] ====================
def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        return []
    try:
        with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_accounts(accounts):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, indent=4, ensure_ascii=False)


# ==================== [ AD NETWORK ENGINE ] ====================
def visit_ad_url(ad_url, retries=2):
    """Session cookies + HTTP/Meta/JS/Href redirects ke sath ad URL open karta hai"""
    if not ad_url or not (ad_url.startswith("http://") or ad_url.startswith("https://")):
        return False

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 15; SM-S928B) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/146.0.7680.153 Mobile Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
        ),
        "x-requested-with": "org.telegram.messenger",
        "accept-language": "en,en-US;q=0.9",
    }

    for attempt in range(retries):
        try:
            sess = requests.Session()
            res = sess.get(ad_url, headers=headers, timeout=15, allow_redirects=True)
            current_url = res.url or ad_url
            body = res.text or ""

            for _ in range(2):
                next_url = None
                meta_m = re.search(
                    r'<meta[^>]+http-equiv=["\']refresh["\'][^>]+url=([^"\'>\s]+)',
                    body,
                    re.IGNORECASE,
                )
                js_m = re.search(
                    r'(?:window\.location(?:\.href)?|location\.replace)\s*(?:=|\()\s*["\'](https?://[^"\']+)["\']',
                    body,
                    re.IGNORECASE,
                )
                href_m = re.search(r'<a[^>]+href=["\']([^"\']+)["\']', body, re.IGNORECASE)

                if meta_m:
                    next_url = html.unescape(meta_m.group(1))
                elif js_m:
                    next_url = html.unescape(js_m.group(1))
                elif href_m:
                    candidate = html.unescape(href_m.group(1))
                    if not candidate.startswith("#") and not candidate.startswith("javascript:"):
                        next_url = candidate

                if not next_url:
                    break

                full_target = urllib.parse.urljoin(current_url, next_url)
                if full_target == current_url:
                    break

                headers["Referer"] = current_url
                res2 = sess.get(full_target, headers=headers, timeout=15, allow_redirects=True)
                current_url = res2.url or full_target
                body = res2.text or ""

            return True
        except Exception:
            if attempt < retries - 1:
                time.sleep(1.5)
    return False


async def visit_ad_url_async(ad_url, retries=2):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, visit_ad_url, ad_url, retries)


# ==================== [ WORKER ENGINE ] ====================
class NexorNotxWorker:

    def __init__(self, account_data):
        self.name = account_data.get("name", "Miner")
        self.session_file = os.path.join(
            SESSIONS_DIR, account_data.get("session", "")
        )
        self.client = TelegramClient(self.session_file, API_ID, API_HASH)
        self.joined_channels = set()
        self.server1_label = "Server 1"
        self.server2_label = "WATCH ADS 2"

    async def connect(self):
        await self.client.connect()
        if not await self.client.is_user_authorized():
            return False
        me = await self.client.get_me()
        self.name = me.first_name or self.name
        return True

    async def close(self):
        if self.client.is_connected():
            await self.client.disconnect()

    def _snapshot_buttons(self, msg):
        if not msg or not msg.buttons:
            return []
        return [
            [(b.text, getattr(b, "url", None)) for b in row]
            for row in msg.buttons
        ]

    async def get_latest_msg_id(self):
        msgs = await self.client.get_messages(BOT_USERNAME, limit=1)
        return msgs[0].id if msgs else 0

    def is_mining_message(self, text):
        """Cloud Mining notifications (Profit credited / Mined / Time left 3h 59m) ko pehchane"""
        if not text:
            return False
        low = text.lower()
        if "profit credited" in low:
            return True
        if "mined" in low and "watch ads" not in low and "reward claimed" not in low:
            return True
        if "time left" in low and "next ad" not in low and "reward claimed" not in low:
            return True
        return False

    def _should_ignore_msg(self, msg, ignore_pattern=None):
        if not msg or msg.out:
            return True
        txt = msg.text or ""
        if self.is_mining_message(txt):
            return True
        if ignore_pattern and txt and re.search(ignore_pattern, txt, re.IGNORECASE):
            return True
        return False

    async def safe_click(self, msg, r_idx, c_idx):
        """Inline ya reply button click kare aur callback popup/url return kare"""
        try:
            res = await msg.click(r_idx, c_idx)
            cb_text = getattr(res, "message", None) or ""
            cb_url = getattr(res, "url", None) or ""
            return True, cb_text.strip(), cb_url.strip()
        except Exception:
            return False, "", ""

    async def wait_for_bot_response(
        self, after_msg_id, tracked_msg=None, timeout=18.0, ignore_pattern=None
    ):
        """
        Slow network safe waiter:
        Mining notifications aur stray messages ko ignore karke
        exact bot response ka wait karta hai.
        """
        orig_text = (tracked_msg.text or "").strip() if tracked_msg else None
        orig_btns = self._snapshot_buttons(tracked_msg) if tracked_msg else None

        deadline = time.time() + timeout
        while time.time() < deadline:
            msgs = await self.client.get_messages(BOT_USERNAME, limit=6)

            new_incoming = [
                m for m in msgs
                if m.id > after_msg_id and not self._should_ignore_msg(m, ignore_pattern)
            ]

            if new_incoming:
                await asyncio.sleep(0.5)
                msgs2 = await self.client.get_messages(BOT_USERNAME, limit=6)
                new_incoming2 = [
                    m for m in msgs2
                    if m.id > after_msg_id and not self._should_ignore_msg(m, ignore_pattern)
                ]
                if new_incoming2:
                    new_incoming2.sort(key=lambda x: x.id, reverse=True)
                    return new_incoming2[0]

            if tracked_msg:
                for m in msgs:
                    if m.id == tracked_msg.id and not self._should_ignore_msg(m, ignore_pattern):
                        cur_text = (m.text or "").strip()
                        cur_btns = self._snapshot_buttons(m)
                        if cur_text != orig_text or cur_btns != orig_btns:
                            return m

            await asyncio.sleep(0.6)

        return None

    async def click_direct_button(self, pattern, limit=6, wait_response=True):
        """Telegram keyboard buttons par direct click + callback & response capture"""
        messages = await self.client.get_messages(BOT_USERNAME, limit=limit)
        for msg in messages:
            if msg.out or not msg.buttons:
                continue
            for r_idx, row in enumerate(msg.buttons):
                for c_idx, btn in enumerate(row):
                    if re.search(pattern, btn.text, re.IGNORECASE):
                        btn_label = btn.text.strip()
                        before_id = await self.get_latest_msg_id()
                        ok, cb_text, cb_url = await self.safe_click(msg, r_idx, c_idx)
                        if not ok:
                            continue
                        if wait_response:
                            resp = await self.wait_for_bot_response(
                                before_id, tracked_msg=msg, timeout=14.0
                            )
                            return True, resp, btn_label, cb_text, cb_url
                        return True, msg, btn_label, cb_text, cb_url
        return False, None, "", "", ""

    async def join_channel_from_link(self, link_url):
        """Channel URL se automatically channel join karta hai (Silent)"""
        try:
            clean = link_url.strip()
            clean = re.sub(r"^https?://(t\.me|telegram\.me)/", "", clean)
            clean = clean.split("?")[0].strip("/")

            if clean.startswith("+") or clean.startswith("joinchat/"):
                inv_hash = clean.replace("+", "").replace("joinchat/", "")
                try:
                    await self.client(functions.messages.ImportChatInviteRequest(hash=inv_hash))
                except Exception:
                    pass
            else:
                username = clean.lstrip("@")
                if username:
                    try:
                        ch = await self.client.get_entity(username)
                        await self.client(functions.channels.JoinChannelRequest(channel=ch))
                    except Exception:
                        pass
            return True
        except Exception:
            return False

    async def handle_force_channel_verification_silent(self):
        """100% SILENT BACKGROUND VERIFIER"""
        try:
            messages = await self.client.get_messages(BOT_USERNAME, limit=4)
            for msg in messages:
                if msg.out or not msg.buttons:
                    continue

                has_verify_btn = False
                for row in msg.buttons:
                    for btn in row:
                        if "verify" in btn.text.lower() or "joined" in btn.text.lower():
                            has_verify_btn = True
                            break

                if has_verify_btn:
                    for row in msg.buttons:
                        for btn in row:
                            if btn.url and ("t.me" in btn.url or "telegram.me" in btn.url):
                                if btn.url not in self.joined_channels:
                                    await self.join_channel_from_link(btn.url)
                                    self.joined_channels.add(btn.url)
                                    await asyncio.sleep(1.0)

                    await asyncio.sleep(1.2)

                    for r_idx, row in enumerate(msg.buttons):
                        for c_idx, btn in enumerate(row):
                            if "verify" in btn.text.lower() or "joined" in btn.text.lower():
                                before_id = await self.get_latest_msg_id()
                                await self.safe_click(msg, r_idx, c_idx)
                                await self.wait_for_bot_response(
                                    before_id, tracked_msg=msg, timeout=12.0
                                )
                                return True
        except Exception:
            pass
        return False

    async def trigger_start_mining_if_present(self):
        try:
            messages = await self.client.get_messages(BOT_USERNAME, limit=4)
            for msg in messages:
                if msg.out or not msg.buttons:
                    continue
                for r_idx, row in enumerate(msg.buttons):
                    for c_idx, btn in enumerate(row):
                        if "start mining" in btn.text.lower() and not btn.url:
                            before_id = await self.get_latest_msg_id()
                            await self.safe_click(msg, r_idx, c_idx)
                            await self.wait_for_bot_response(
                                before_id, tracked_msg=msg, timeout=10.0
                            )
                            print(f"\n {GREEN}★ Cloud Mining Activated! ★{RESET}\n")
                            return True
        except Exception:
            pass
        return False

    def parse_cooldown_seconds(self, text):
        """
        Har tarah ke AD cooldown format ko parse karta hai:
        - '0.001389h' (5s), '0.08333h' (300s), 'Next ad in 1m 12s', 'wait 45 seconds', '⏳ 02:15'
        """
        if not text or self.is_mining_message(text):
            return 0.0

        total_seconds = 0.0
        found_unit = False

        for val in re.findall(r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\b", text, re.IGNORECASE):
            total_seconds += float(val) * 3600
            found_unit = True

        for val in re.findall(r"(\d+(?:\.\d+)?)\s*(?:minutes?|mins?|m)\b", text, re.IGNORECASE):
            total_seconds += float(val) * 60
            found_unit = True

        for val in re.findall(r"(\d+(?:\.\d+)?)\s*(?:seconds?|secs?|s)\b", text, re.IGNORECASE):
            total_seconds += float(val)
            found_unit = True

        if found_unit:
            if total_seconds > 3600 and "next ad" not in text.lower():
                return 0.0
            return total_seconds

        hms = re.search(r"\b(\d{1,2}):(\d{2}):(\d{2})\b", text)
        if hms:
            return int(hms.group(1)) * 3600 + int(hms.group(2)) * 60 + int(hms.group(3))

        ms = re.search(
            r"(?:in|wait|cooldown|remaining|try|after|⏳)\s*[:\-]?\s*(\d{1,2}):(\d{2})\b",
            text,
            re.IGNORECASE,
        )
        if ms:
            return int(ms.group(1)) * 60 + int(ms.group(2))

        return 0.0

    def parse_menu_server_status(self, menu_text, server_key):
        """
        'Watch Ads and Earn' menu se Server 1 aur WATCH ADS 2 ka exact status padhta hai.
        """
        if not menu_text:
            return "UNKNOWN", 0.0, ""

        lines = menu_text.splitlines()
        pattern = r"watch\s*ads?\s*2" if server_key == "S2" else r"server\s*1"

        section_lines = []
        capturing = False
        for line in lines:
            stripped = line.strip()
            if not capturing:
                if re.search(pattern, stripped, re.IGNORECASE):
                    capturing = True
                    section_lines.append(stripped)
            else:
                if (
                    stripped.startswith("🔥")
                    or stripped.startswith("💎")
                    or stripped.startswith("ℹ️")
                    or stripped == ""
                ):
                    break
                section_lines.append(stripped)

        if not section_lines:
            return "UNKNOWN", 0.0, ""

        block = "\n".join(section_lines)
        low = block.lower()

        rew_m = re.search(r"([+\-]?\d+(?:\.\d+)?\s*NOT)\b", block, re.IGNORECASE)
        if rew_m:
            base = "WATCH ADS 2" if server_key == "S2" else "Server 1"
            label = f"{base} ({rew_m.group(1)})"
            if server_key == "S2":
                self.server2_label = label
            else:
                self.server1_label = label

        quota_m = re.search(r"today\s*[:\-]?\s*(\d+)\s*/\s*(\d+)", low)
        if quota_m:
            done_cnt = int(quota_m.group(1))
            max_cnt = int(quota_m.group(2))
            if max_cnt > 0 and done_cnt >= max_cnt:
                return "LIMIT", 0.0, block

        if any(k in low for k in ("limit reached", "daily limit", "no more ads", "exhausted", "finished")):
            return "LIMIT", 0.0, block

        cd = self.parse_cooldown_seconds(block)
        if cd > 0 and "ready" not in low:
            return "COOLDOWN", cd, block

        if "ready" in low or "✅" in block:
            return "READY", 0.0, block

        return "UNKNOWN", 0.0, block

    async def open_watch_ads_menu(self):
        """Fresh /start -> Silent Verify -> Click Watch Ad -> Return Menu Msg"""
        before_id = await self.get_latest_msg_id()
        await self.client.send_message(BOT_USERNAME, "/start")
        await self.wait_for_bot_response(before_id, timeout=16.0)

        await self.handle_force_channel_verification_silent()

        clicked_watch, menu_msg, _, _, _ = await self.click_direct_button(r"watch\s*ad")
        if not clicked_watch:
            if await self.handle_force_channel_verification_silent():
                clicked_watch, menu_msg, _, _, _ = await self.click_direct_button(r"watch\s*ad")

        if not clicked_watch:
            return False, None, "Could not click 'Watch Ad' button"

        return True, menu_msg, "OK"

    def extract_categorized_urls(self, msg):
        """
        Message ke inline buttons + Markdown [anchor](url) + plain text URLs ko
        task_urls aur claim_urls me separate karta hai.
        """
        task_urls = []
        claim_urls = []
        if not msg:
            return task_urls, claim_urls

        claim_hints = ("claim", "reward", "collect", "verify", "after completing")

        if msg.buttons:
            for row in msg.buttons:
                for btn in row:
                    if btn.url and ("http://" in btn.url or "https://" in btn.url):
                        btxt = (btn.text or "").lower()
                        if any(h in btxt for h in claim_hints):
                            claim_urls.append(btn.url)
                        else:
                            task_urls.append(btn.url)

        txt = msg.text or ""
        for anchor, url in re.findall(r"\[([^\]]*)\]\((https?://[^\s\)]+)\)", txt):
            if "t.me/" in url or "telegram.me/" in url:
                continue
            alow = anchor.lower()
            if any(h in alow for h in claim_hints):
                claim_urls.append(url)
            else:
                task_urls.append(url)

        for url in re.findall(r"https?://[^\s\)\]>\"']+", txt):
            if "t.me/" in url or "telegram.me/" in url:
                continue
            if url not in task_urls and url not in claim_urls:
                task_urls.append(url)

        def _dedup(seq):
            seen = set()
            out = []
            for x in seq:
                if x not in seen:
                    seen.add(x)
                    out.append(x)
            return out

        return _dedup(task_urls), _dedup(claim_urls)

    def extract_buttons_from_msg(self, msg):
        """Task/Go/Watch buttons aur Claim/Verify buttons separate karta hai"""
        task_buttons = []
        claim_buttons = []
        if not msg or not msg.buttons:
            return task_buttons, claim_buttons

        skip_words = ("back", "menu", "cancel", "close", "home", "support")
        claim_words = ("claim", "reward", "collect", "verify", "done", "check", "get reward")

        for r_idx, row in enumerate(msg.buttons):
            for c_idx, btn in enumerate(row):
                btext = (btn.text or "").strip().lower()
                if any(sw == btext or sw in btext for sw in skip_words):
                    continue
                if any(cw in btext for cw in claim_words):
                    claim_buttons.append((r_idx, c_idx, btn))
                else:
                    task_buttons.append((r_idx, c_idx, btn))
        return task_buttons, claim_buttons

    def is_reward_message(self, text):
        """Strictly sirf asli AD Reward Claimed messages ko hi match kare"""
        if not text or self.is_mining_message(text):
            return False
        low = text.lower()

        if "choose a server below" in low:
            return False
        if "click here to claim the reward after completing task" in low:
            return False
        if "adsgram.ai" in low or "ad. 18+" in low:
            return False

        reward_signals = (
            "reward claimed",
            "claimed!",
            "credited",
            "added to your balance",
            "you received",
            "you got",
            "ad completed",
            "next ad from this server in",
        )
        if any(sig in low for sig in reward_signals):
            return True

        if ("✅" in text or "🎉" in text) and ("reward" in low or "balance" in low or "not" in low):
            return True

        return False

    def is_limit_message(self, text):
        if not text:
            return False
        low = text.lower()
        return any(
            k in low
            for k in (
                "limit reached",
                "daily limit",
                "no more ads",
                "exhausted",
                "finished for today",
                "come back tomorrow",
            )
        )

    def is_no_ad_available(self, text):
        if not text:
            return False
        low = text.lower()
        return "ads not available" in low or "no ad available" in low

    async def wait_for_postback_or_claim(
        self, start_msg_id, target_msg, claim_btns, claim_urls, max_wait=55.0
    ):
        """
        Strictly start_msg_id (Ad message ke ID) ke BAAD aane wale
        asli 'Reward claimed!' message ka wait karta hai.
        """
        frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        start_time = time.time()
        orig_text = (target_msg.text or "").strip() if target_msg else ""
        last_claim_try = 0.0
        last_claim_url_try = 0.0
        step = 0

        while True:
            elapsed = time.time() - start_time
            if elapsed >= max_wait:
                break

            f = frames[step % len(frames)]
            sys.stdout.write(
                f"\r {CYAN}{f}{RESET} Waiting for Bot Reward Confirmation [{self.server2_label}] "
                f"{YELLOW}{elapsed:.1f}s{RESET} / {int(max_wait)}s  "
            )
            sys.stdout.flush()
            step += 1

            msgs = await self.client.get_messages(BOT_USERNAME, limit=5)
            new_incoming = [
                m for m in msgs
                if not m.out and m.id > start_msg_id and not self.is_mining_message(m.text or "")
            ]
            new_incoming.sort(key=lambda x: x.id, reverse=True)

            for m in new_incoming:
                txt = (m.text or "").strip()
                if self.is_reward_message(txt) or self.is_limit_message(txt):
                    sys.stdout.write("\r" + " " * 85 + "\r")
                    sys.stdout.flush()
                    return m

            if target_msg:
                for m in msgs:
                    if m.id == target_msg.id and not m.out and not self.is_mining_message(m.text or ""):
                        cur_txt = (m.text or "").strip()
                        if cur_txt != orig_text and (
                            self.is_reward_message(cur_txt) or self.is_limit_message(cur_txt)
                        ):
                            sys.stdout.write("\r" + " " * 85 + "\r")
                            sys.stdout.flush()
                            return m

            if claim_urls and elapsed >= 12.0 and (elapsed - last_claim_url_try) >= 14.0:
                last_claim_url_try = elapsed
                for cu in claim_urls:
                    await visit_ad_url_async(cu)

            if claim_btns and elapsed >= 4.0 and (elapsed - last_claim_try) >= 6.0:
                last_claim_try = elapsed
                r_idx, c_idx, btn = claim_btns[0]
                if btn.url:
                    await visit_ad_url_async(btn.url)
                else:
                    ok, cb_text, cb_url = await self.safe_click(target_msg, r_idx, c_idx)
                    if cb_url:
                        await visit_ad_url_async(cb_url)
                    if cb_text and self.is_reward_message(cb_text):
                        sys.stdout.write("\r" + " " * 85 + "\r")
                        sys.stdout.flush()
                        return cb_text

            await asyncio.sleep(1.0)

        sys.stdout.write("\r" + " " * 85 + "\r")
        sys.stdout.flush()
        return None

    # ==================== [ PROCESS: WATCH ADS 2 ] ====================
    async def process_watch_ads_2(self):
        ok, menu_msg, err = await self.open_watch_ads_menu()
        if not ok:
            return False, "FAIL", err

        menu_text = (menu_msg.text or "").strip() if menu_msg else ""
        m_status, m_cd, m_block = self.parse_menu_server_status(menu_text, "S2")

        if m_status == "LIMIT":
            return False, "LIMIT", m_block
        if m_status == "COOLDOWN" and m_cd > 0:
            return False, "COOLDOWN", m_block

        clicked, server_resp, btn_label, cb_text, cb_url = await self.click_direct_button(
            r"watch\s*ads?\s*2", wait_response=True
        )
        if not clicked:
            return False, "RETRY", "Could not click WATCH ADS 2 button"

        if cb_text:
            if self.is_limit_message(cb_text):
                return False, "LIMIT", cb_text
            if self.parse_cooldown_seconds(cb_text) > 0 and "go" not in cb_text.lower():
                return False, "COOLDOWN", cb_text

        target_msg = server_resp
        current_text = (target_msg.text or "").strip() if target_msg else ""

        if self.is_no_ad_available(current_text):
            return False, "NO_AD", current_text

        if self.is_limit_message(current_text) and not (target_msg and target_msg.buttons):
            return False, "LIMIT", current_text

        task_urls, claim_urls = self.extract_categorized_urls(target_msg)
        task_btns, claim_btns = self.extract_buttons_from_msg(target_msg)

        if cb_url:
            task_urls.insert(0, cb_url)

        if not task_urls and not claim_urls and task_btns:
            r_idx, c_idx, btn = task_btns[0]
            if not btn.url:
                go_before_id = await self.get_latest_msg_id()
                ok_go, go_cb_text, go_cb_url = await self.safe_click(target_msg, r_idx, c_idx)
                if ok_go:
                    if go_cb_url:
                        task_urls.append(go_cb_url)
                    go_resp = await self.wait_for_bot_response(
                        go_before_id, tracked_msg=target_msg, timeout=12.0
                    )
                    if go_resp:
                        target_msg = go_resp
                        current_text = (go_resp.text or "").strip()
                        if self.is_no_ad_available(current_text):
                            return False, "NO_AD", current_text
                        t2, c2 = self.extract_categorized_urls(go_resp)
                        task_urls.extend(t2)
                        claim_urls.extend(c2)
                        _, claim_btns = self.extract_buttons_from_msg(go_resp)

        if not task_urls and not claim_urls and not claim_btns:
            if self.is_no_ad_available(current_text):
                return False, "NO_AD", current_text
            if self.parse_cooldown_seconds(current_text) > 0:
                return False, "COOLDOWN", current_text
            return False, "RETRY", current_text or "No ad or claim link found in WATCH ADS 2"

        for tu in task_urls:
            await visit_ad_url_async(tu)
            await asyncio.sleep(0.5)

        if claim_urls:
            await animated_timer(10.0, label=f"Watching Ad Task [{self.server2_label}]")
            for cu in claim_urls:
                await visit_ad_url_async(cu)
                await asyncio.sleep(0.5)
        elif task_urls:
            await animated_timer(10.0, label=f"Watching Ad [{self.server2_label}]")

        ad_msg_id = target_msg.id if target_msg else await self.get_latest_msg_id()
        result = await self.wait_for_postback_or_claim(
            start_msg_id=ad_msg_id,
            target_msg=target_msg,
            claim_btns=claim_btns,
            claim_urls=claim_urls,
            max_wait=50.0,
        )

        if result is None:
            ok_chk, chk_menu, _ = await self.open_watch_ads_menu()
            if ok_chk and chk_menu:
                st2, cd2, blk2 = self.parse_menu_server_status(chk_menu.text or "", "S2")
                if st2 == "LIMIT":
                    return False, "LIMIT", blk2
                if st2 == "COOLDOWN" and cd2 > 0:
                    return True, "SUCCESS", f"Ad Claimed (Synced from Menu)\n{blk2}"
            return False, "RETRY", "Reward confirmation timeout (Bot did not send reward message)"

        real_reply = result if isinstance(result, str) else (result.text or "").strip()
        if self.is_limit_message(real_reply) and "+" not in real_reply and "reward" not in real_reply.lower():
            return False, "LIMIT", real_reply

        return True, "SUCCESS", real_reply

    # ==================== [ PROCESS: SERVER 1 ] ====================
    async def process_server_1(self):
        ok, menu_msg, err = await self.open_watch_ads_menu()
        if not ok:
            return False, "FAIL", err

        menu_text = (menu_msg.text or "").strip() if menu_msg else ""
        m_status, m_cd, m_block = self.parse_menu_server_status(menu_text, "S1")

        if m_status == "LIMIT":
            return False, "LIMIT", m_block
        if m_status == "COOLDOWN" and m_cd > 0:
            return False, "COOLDOWN", m_block

        clicked, server_resp, _, cb_text, cb_url = await self.click_direct_button(
            r"server\s*1", wait_response=True
        )
        if not clicked:
            return False, "RETRY", "Could not click Server 1 button"

        if cb_text and self.parse_cooldown_seconds(cb_text) > 0:
            return False, "COOLDOWN", cb_text

        latest_msgs = await self.client.get_messages(BOT_USERNAME, limit=5)
        incoming_msgs = [
            m for m in latest_msgs
            if not m.out and not self.is_mining_message(m.text or "")
        ]
        target_msg = (
            server_resp
            if (server_resp and not self._should_ignore_msg(server_resp))
            else (incoming_msgs[0] if incoming_msgs else None)
        )
        current_text = (target_msg.text or "").strip() if target_msg else ""

        if self.is_no_ad_available(current_text):
            return False, "NO_AD", current_text

        if self.is_limit_message(current_text):
            return False, "LIMIT", current_text

        ad_url = cb_url or None
        ad_msg = target_msg
        if not ad_url:
            for msg in ([target_msg] + incoming_msgs):
                t_urls, c_urls = self.extract_categorized_urls(msg)
                all_u = t_urls + c_urls
                if all_u:
                    ad_url = all_u[0]
                    ad_msg = msg
                    break

        if not ad_url:
            if self.parse_cooldown_seconds(current_text) > 0:
                return False, "COOLDOWN", current_text
            return False, "RETRY", current_text or "Server 1 ad not available"

        before_id = ad_msg.id if ad_msg else await self.get_latest_msg_id()
        orig_ad_text = (ad_msg.text or "").strip() if ad_msg else ""

        await visit_ad_url_async(ad_url)
        await animated_timer(7.0, label=f"Bypassing [{self.server1_label}]")

        # Full "Reward claimed!" message (with balance & 0.001389h timer) ka wait karein
        deadline = time.time() + 18.0
        edited_fallback = ""
        edited_seen_at = 0.0
        ignore_pat = r"watch\s*ads?\s*2|choose\s*a\s*server\s*below"

        while time.time() < deadline:
            msgs = await self.client.get_messages(BOT_USERNAME, limit=6)
            new_incoming = [
                m for m in msgs
                if m.id > before_id and not self._should_ignore_msg(m, ignore_pat)
            ]
            new_incoming.sort(key=lambda x: x.id, reverse=True)

            for m in new_incoming:
                txt = (m.text or "").strip()
                if (
                    "reward claimed" in txt.lower()
                    or "balance" in txt.lower()
                    or "next ad" in txt.lower()
                ):
                    return True, "SUCCESS", txt

            if ad_msg and not edited_fallback:
                for m in msgs:
                    if m.id == ad_msg.id and not m.out:
                        cur_txt = (m.text or "").strip()
                        if cur_txt and cur_txt != orig_ad_text:
                            edited_fallback = cur_txt
                            edited_seen_at = time.time()
                            break

            if edited_fallback and (time.time() - edited_seen_at) >= 5.0:
                return True, "SUCCESS", edited_fallback

            await asyncio.sleep(0.6)

        if edited_fallback:
            return True, "SUCCESS", edited_fallback

        return True, "SUCCESS", "Server 1 Ad Completed Successfully"

    # ==================== [ 1-BY-1 ALTERNATING FARMING ] ====================
    async def execute_account_farming(self):
        print(f"\n{CYAN}╭─ [ ACTIVE ACCOUNT ] ────────────────────────────────╮{RESET}")
        print(f"{CYAN}│{RESET}  {WHITE}● User Account{RESET} : {YELLOW}{self.name}{RESET}")
        print(f"{CYAN}│{RESET}  {WHITE}● Session File{RESET} : {CYAN}{os.path.basename(self.session_file)}{RESET}")
        print(f"{CYAN}╰──────────────────────────────────────────────────────╯{RESET}\n")

        before_id = await self.get_latest_msg_id()
        await self.client.send_message(BOT_USERNAME, "/start")
        await self.wait_for_bot_response(before_id, timeout=15.0)
        await self.handle_force_channel_verification_silent()
        await self.trigger_start_mining_if_present()

        s2_active = True
        s1_active = True
        s2_cooldown_until = 0.0
        s1_cooldown_until = 0.0
        s2_fail_streak = 0
        s1_fail_streak = 0
        last_s2_cd_log = 0.0
        last_s1_cd_log = 0.0

        turn = "SERVER2"
        total_claimed = 0

        while s2_active or s1_active:
            now = time.time()

            # --- TURN: WATCH ADS 2 ---
            if turn == "SERVER2":
                turn = "SERVER1"
                if not s2_active:
                    continue

                if now < s2_cooldown_until:
                    if now - last_s2_cd_log >= 25.0:
                        rem_cd = s2_cooldown_until - now
                        print(f" {YELLOW}⏳ [{self.server2_label}] Cooldown: {format_duration(rem_cd)} (Running {self.server1_label}){RESET}")
                        last_s2_cd_log = now
                    continue

                total_claimed += 1
                print(f" {PURPLE}⚡ [Cycle #{total_claimed}]{RESET} Running {YELLOW}{self.server2_label}{RESET}...")
                success, status_type, bot_msg = await self.process_watch_ads_2()

                if success:
                    s2_fail_streak = 0
                    print(f"\n {GREEN}╭─ [ ★ BOT RESPONSE ({self.server2_label}) ★ ] ─────────╮{RESET}")
                    for line in bot_msg.split("\n"):
                        print(f" {GREEN}│{RESET}  {line}")
                    print(f" {GREEN}╰──────────────────────────────────────────────────────╯{RESET}\n")
                    cd = self.parse_cooldown_seconds(bot_msg)
                    if cd > 0:
                        s2_cooldown_until = time.time() + cd + 1.5
                        last_s2_cd_log = time.time()
                        print(f" {CYAN}⏱ Exact Bot Timer Detected:{RESET} {YELLOW}{format_duration(cd)}{RESET} for {WHITE}{self.server2_label}{RESET}\n")
                    else:
                        s2_cooldown_until = 0.0
                else:
                    total_claimed -= 1
                    if status_type == "LIMIT":
                        print(f" {RED}✖ {self.server2_label} Daily Limit Reached! Stopping Server 2.{RESET}\n")
                        s2_active = False
                    elif status_type == "NO_AD":
                        s2_fail_streak = 0
                        s2_cooldown_until = time.time() + 20.0
                        last_s2_cd_log = time.time()
                        print(f" {YELLOW}ℹ {self.server2_label}: Ads not available right now -> retrying in 20s.{RESET}")
                    elif status_type == "COOLDOWN":
                        s2_fail_streak = 0
                        cd = self.parse_cooldown_seconds(bot_msg)
                        wait_s = cd + 1.5 if cd > 0 else 60.0
                        s2_cooldown_until = time.time() + wait_s
                        last_s2_cd_log = time.time()
                        print(f" {YELLOW}⏳ {self.server2_label} Cooldown: {format_duration(wait_s)}{RESET}")
                    else:
                        s2_fail_streak += 1
                        print(f" {YELLOW}ℹ Notice ({self.server2_label}):{RESET} {bot_msg}")
                        if s2_fail_streak >= 5:
                            print(f" {RED}✖ Too many consecutive errors on {self.server2_label}. Pausing it.{RESET}\n")
                            s2_active = False
                        else:
                            await asyncio.sleep(3)

            # --- TURN: SERVER 1 ---
            else:
                turn = "SERVER2"
                if not s1_active:
                    continue

                if now < s1_cooldown_until:
                    if now - last_s1_cd_log >= 25.0:
                        rem_cd = s1_cooldown_until - now
                        print(f" {YELLOW}⏳ [{self.server1_label}] Cooldown: {format_duration(rem_cd)} (Running {self.server2_label}){RESET}")
                        last_s1_cd_log = now
                    continue

                total_claimed += 1
                print(f" {PURPLE}⚡ [Cycle #{total_claimed}]{RESET} Running {YELLOW}{self.server1_label}{RESET}...")
                success, status_type, bot_msg = await self.process_server_1()

                if success:
                    s1_fail_streak = 0
                    print(f"\n {GREEN}╭─ [ ★ BOT RESPONSE ({self.server1_label}) ★ ] ─────────╮{RESET}")
                    for line in bot_msg.split("\n"):
                        print(f" {GREEN}│{RESET}  {line}")
                    print(f" {GREEN}╰──────────────────────────────────────────────────────╯{RESET}\n")
                    cd = self.parse_cooldown_seconds(bot_msg)
                    if cd > 0:
                        s1_cooldown_until = time.time() + cd + 1.5
                        last_s1_cd_log = time.time()
                        print(f" {CYAN}⏱ Exact Bot Timer Detected:{RESET} {YELLOW}{format_duration(cd)}{RESET} for {WHITE}{self.server1_label}{RESET}\n")
                    elif "ad watched" in bot_msg.lower():
                        # Fallback safety 5s agar full message delayed raha ho
                        s1_cooldown_until = time.time() + 5.0
                        last_s1_cd_log = time.time()
                    else:
                        s1_cooldown_until = 0.0
                else:
                    total_claimed -= 1
                    if status_type == "LIMIT":
                        print(f" {RED}✖ {self.server1_label} Daily Limit Reached! Stopping Server 1.{RESET}\n")
                        s1_active = False
                    elif status_type == "NO_AD":
                        s1_fail_streak = 0
                        s1_cooldown_until = time.time() + 20.0
                        last_s1_cd_log = time.time()
                        print(f" {YELLOW}ℹ {self.server1_label}: Ads not available right now -> retrying in 20s.{RESET}")
                    elif status_type == "COOLDOWN":
                        s1_fail_streak = 0
                        cd = self.parse_cooldown_seconds(bot_msg)
                        wait_s = cd + 1.5 if cd > 0 else 60.0
                        s1_cooldown_until = time.time() + wait_s
                        last_s1_cd_log = time.time()
                        print(f" {YELLOW}⏳ {self.server1_label} Cooldown: {format_duration(wait_s)}{RESET}")
                    else:
                        s1_fail_streak += 1
                        print(f" {YELLOW}ℹ Notice ({self.server1_label}):{RESET} {bot_msg}")
                        if s1_fail_streak >= 5:
                            print(f" {RED}✖ Too many consecutive errors on {self.server1_label}. Pausing it.{RESET}\n")
                            s1_active = False
                        else:
                            await asyncio.sleep(3)

            # Wait exact remaining cooldown only when NO active server is ready right now
            now = time.time()
            active_waits = []
            if s2_active and now < s2_cooldown_until:
                active_waits.append(s2_cooldown_until - now)
            if s1_active and now < s1_cooldown_until:
                active_waits.append(s1_cooldown_until - now)

            both_waiting = (s2_active and s1_active and now < s2_cooldown_until and now < s1_cooldown_until)
            only_s2_waiting = (s2_active and not s1_active and now < s2_cooldown_until)
            only_s1_waiting = (s1_active and not s2_active and now < s1_cooldown_until)

            if (both_waiting or only_s2_waiting or only_s1_waiting) and active_waits:
                wait_for = min(active_waits)
                if wait_for > 0:
                    await animated_timer(wait_for, label="Waiting Exact Bot Cooldown")

            await asyncio.sleep(1.5)

        print(f"\n {GREEN}✔ All available ad quotas finished for {self.name}!{RESET}\n")
        await self.trigger_start_mining_if_present()


# ==================== [ AUTO SESSION RUNNER ] ====================
def run_all_sessions():
    accounts = load_accounts()

    if not accounts:
        print(f"\n {RED}[✗] No accounts found! Add an account first.{RESET}\n")
        return

    print(f"\n {GREEN}✔ Processing {len(accounts)} Account(s)... Starting Automation!{RESET}\n")

    for acc in accounts:
        worker = NexorNotxWorker(acc)

        async def _run():
            if await worker.connect():
                await worker.execute_account_farming()
                await worker.close()
            else:
                print(f" {RED}[✗] Session expired for {acc['name']}!{RESET}")

        asyncio.run(_run())
        time.sleep(2)

    print(f"\n {GREEN}╔═════════════════════════════════════════════════════╗{RESET}")
    print(f" {GREEN}║     ALL ADS & MINING COMPLETED FOR ALL ACCOUNTS!    ║{RESET}")
    print(f" {GREEN}╚═════════════════════════════════════════════════════╝{RESET}\n")


# ==================== [ TELETHON LOGIN ] ====================
def add_account_telethon():
    print(f"\n{CYAN}┌────────────────────────────────────────────────────────┐{RESET}")
    print(f"│{YELLOW}     NEXOR - LOGIN TELEGRAM (SYNC NATIVE ENGINE)        {CYAN}│{RESET}")
    print(f"{CYAN}└────────────────────────────────────────────────────────┘{RESET}\n")

    name = input(f" {YELLOW}●{RESET} Enter Account Label (e.g. Acc1): ").strip()
    if not name:
        name = f"Account_{int(time.time())}"

    phone = input(f" {YELLOW}●{RESET} Enter Phone Number with Country Code (+91...): ").strip()
    if not phone:
        print(f"\n {RED}[✗]{RESET} Phone number cannot be empty!")
        return

    session_filename = f"{name}.session"
    session_filepath = os.path.join(SESSIONS_DIR, session_filename)

    client = TelegramClient(session_filepath, API_ID, API_HASH)

    try:
        client.connect()
        if not client.is_user_authorized():
            client.send_code_request(phone)
            code = input(f" {CYAN}●{RESET} Enter Telegram Login Code (OTP): ").strip()
            try:
                client.sign_in(phone, code)
            except Exception as e:
                if "password" in str(e).lower() or "two-step" in str(e).lower():
                    pwd = input(f" {YELLOW}●{RESET} 2FA Password required: ").strip()
                    client.sign_in(password=pwd)
                else:
                    raise e

        me = client.get_me()
        client.disconnect()

        accounts = load_accounts()
        accounts = [a for a in accounts if a.get("phone") != phone]
        accounts.append(
            {
                "name": name,
                "phone": phone,
                "session": session_filename,
                "tg_id": me.id,
                "username": me.username or "",
            }
        )
        save_accounts(accounts)

        print(f"\n {GREEN}[✓]{RESET} {BOLD}Login Successful & Session Saved!{RESET}")
        print(f" {GREEN}[✓]{RESET} Name: {WHITE}{me.first_name}{RESET} | ID: {WHITE}{me.id}{RESET}")

    except Exception as e:
        print(f"\n {RED}[✗]{RESET} Login Error: {e}")
        try:
            client.disconnect()
        except Exception:
            pass


def delete_account():
    accounts = load_accounts()
    if not accounts:
        print(f"\n {RED}[✗]{RESET} No accounts found!")
        return

    print(f"\n{BOLD}Select account to delete:{RESET}")
    for i, a in enumerate(accounts, 1):
        print(f"  {RED}{i}.{RESET} {WHITE}{a.get('name')}{RESET} ({a.get('phone')})")

    try:
        idx = int(input(f"\n {CYAN}➜{RESET} Enter Account number: ").strip()) - 1
        if 0 <= idx < len(accounts):
            confirm = input(f" {YELLOW}⚠️ Delete '{accounts[idx].get('name')}'? (y/N): {RESET}").strip().lower()
            if confirm == "y":
                deleted = accounts.pop(idx)
                save_accounts(accounts)
                session_path = os.path.join(SESSIONS_DIR, deleted.get("session", ""))
                if os.path.exists(session_path):
                    os.remove(session_path)
                print(f" {GREEN}[✓]{RESET} Deleted {deleted.get('name')}")
            else:
                print(f" {GRAY}Cancelled.{RESET}")
        else:
            print(f" {RED}[✗]{RESET} Invalid number")
    except ValueError:
        print(f" {RED}[✗]{RESET} Input error")


# ==================== [ NEXOR BANNER & UI ] ====================
def show_nexor_banner():
    print(
        f"""{G1}
 ███╗   ██╗███████╗██╗  ██╗ ██████╗ ██████╗ 
 ████╗  ██║██╔════╝╚██╗██╔╝██╔═══██╗██╔══██╗
 ██╔██╗ ██║█████╗   ╚███╔╝ ██║   ██║██████╔╝
 ██║╚██╗██║██╔══╝   ██╔██╗ ██║   ██║██╔══██╗
 ██║ ╚████║███████╗██╔╝ ██╗╚██████╔╝██║  ██║
 ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝{RESET}
{CYAN}┌────────────────────────────────────────────────────────┐
│ {YELLOW}●{RESET} {BOLD}Tool Name{RESET}  {CYAN}➔{RESET} {WHITE}NOTX MINER AUTO-FARM                    {CYAN}│
│ {GREEN}●{RESET} {BOLD}Developer{RESET}  {CYAN}➔{RESET} {WHITE}@c4nexor                                {CYAN}│
│ {PURPLE}●{RESET} {BOLD}Version{RESET}    {CYAN}➔{RESET} {GREEN}v1.8.4                                  {CYAN}│
│ {BLUE}●{RESET} {BOLD}Channel{RESET}    {CYAN}➔{RESET} {CYAN}t.me/c4coins                            {CYAN}│
└────────────────────────────────────────────────────────┘{RESET}"""
    )


# ==================== [ MAIN CONTROL PANEL ] ====================
def main():
    while True:
        clear_screen()
        show_nexor_banner()
        accounts = load_accounts()

        print(
            f"""
 {WHITE}● Loaded Accounts   :{RESET} {GREEN}{len(accounts)} Account(s) Ready{RESET}

 {YELLOW}[1]{RESET} Add Telegram Account (Phone + OTP Login)
 {YELLOW}[2]{RESET} Start NOTX Auto-Miner {GREEN}[RECOMMENDED]{RESET}
 {YELLOW}[3]{RESET} Delete Account
 {YELLOW}[4]{RESET} Exit
"""
        )

        choice = input(f" {CYAN}nexor@termux{RESET}:{RED}~$ {RESET}").strip()

        if choice == "1":
            add_account_telethon()
        elif choice == "2":
            run_all_sessions()
        elif choice == "3":
            delete_account()
        elif choice == "4":
            print(f"\n {GREEN}Goodbye! 👋{RESET}\n")
            sys.exit(0)

        input(f"\n {GRAY}Press [Enter] to return to panel...{RESET}")


if __name__ == "__main__":
    main()