import asyncio
import random
import json
import time
import io
import gc
import datetime
import logging
import sys
import os
import re
import aiohttp

from flask import Flask
from threading import Thread

from telegram import ChatPermissions
from telegram.ext import Application, MessageHandler, filters
from telegram.error import RetryAfter, TimedOut, NetworkError, BadRequest

try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

BRAND_NAME = "#𝘼𝘽𝙐𝙎𝙄𝙑𝙀"

app = Flask(__name__)
START_TIME = time.time()
BOT_USERNAMES = []
ACTIVE_BOT_APPS = {}
BOT_ORDER = []

logging.basicConfig(level=logging.WARNING)
for logger_name in ("httpx", "httpcore", "telegram", "telegram.ext"):
    logging.getLogger(logger_name).setLevel(logging.WARNING)

clock_emojis = ["🕛", "🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗", "🕘", "🕙", "🕚", "🕜", "🕝", "🕞", "🕟", "🕠", "🕡", "🕢", "🕣", "🕤", "🕥", "🕦", "🕧"]
flower_emojis = ["🌸", "🌺", "🌻", "🌹", "🌷", "🌼", "💮", "🪷", "💐"]
animal_emojis = ["🐶", "🐱", "🐭", "🐹", "🐰", "🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐮", "🐷", "🐸", "🐵"]
heart_emojis = ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "🩷", "🩵", "🩶", "💖", "💗", "💓", "💞", "💕", "💘", "💝", "❤️‍🔥", "❤️‍🩹"]
fruit_emojis = ["🍎", "🍌", "🍉", "🍇", "🍓", "🍈", "🍒", "🍑", "🥭", "🍍", "🥥", "🥝", "🍅", "🥑", "🍏", "🍐"]
ncspam_emojis = ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "🩷", "🩵", "🩶", "💖", "💗", "💓", "💞", "💕", "💘", "💝", "❤️‍🔥", "❤️‍🩹", "💔", "🫀", "💟", "🔥", "🌙", "⭐", "🌟", "💫", "✨", "🎀", "🦋"]

BOT_TOKENS = []
for k, v in os.environ.items():
    if k.startswith("BOT_"):
        try:
            num = int(k.split("_")[1])
            BOT_TOKENS.append((num, v))
        except Exception:
            pass
BOT_TOKENS = [token.strip() for _, token in sorted(BOT_TOKENS) if token.strip()]

OWNER_ID = int(os.getenv("OWNER_ID", "0"))
SELF_URL = os.getenv("SELF_URL", "")
SELF_PING_INTERVAL = int(os.getenv("SELF_PING_INTERVAL", "300"))

DELAY         = 0.8
NC_DELAY      = 0.5
SPAM_DELAY    = 0.3
GCSPM_DELAY   = 0.3
RSPM_DELAY    = 0.3
NCSPAM_DELAY  = 0.3
PFP_DELAY     = 8.0
TIME_DELAY    = 1.0
FLOWER_DELAY  = 0.8
ANIMAL_DELAY  = 0.8
HEART_DELAY   = 0.8
FRUIT_DELAY   = 0.8
PREFIX        = "→"
DEL_DELAY     = 0.0

nc_titles = [
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🧡𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒💪𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🌍𝆓",
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒💛𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒👏𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🌎𝆓",
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🩵𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒👍𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🌏𝆓",
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🩵𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🙌𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒☄️𝆓",
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒💙𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒👐𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🌑𝆓",
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒💜𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🤜𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🌓𝆓",
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🤎𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🤛𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🌔𝆓",
    "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🖤𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒✊𝆓", "𝘈𝘈𝘑 𝘛𝘌𝘙𝘐 𝘔𝘈 𝘒 𝘉𝘏𝘖𝘚𝘋𝘌 𝘗𝘙 𝘏𝘈𝘔𝘓𝘈 𝆒🌕𝆓",
]

abhi_titles = [
    "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍓༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍈༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍒༽",
    "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍐༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🥥༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍎༽",
    "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍉༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍏༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍑༽",
    "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🥝༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍊༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🥭༽",
    "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍍༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍌༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍋༽",
    "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍇༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🫐༽", "𝐾𝐵𝐴𝐷𝐼 𝑊𝐴𝐿𝐸 ⇝ ༼ 🍓༽",
]

brand_nc_styles = [
    f"{BRAND_NAME} ✘ {{t}} 🖤",
    f"⚡ {BRAND_NAME} ⇝ {{t}} 🩸",
    f"☠️ {{t}} × {BRAND_NAME} ☠️",
    f"🖤 {BRAND_NAME} 𝆒 {{t}} 𝆓 🔥",
]

keng_styles = [
    "👑 𝐾𝐸𝑁𝐺 ✘ {t} ⚔️",
    "🔥 {t} ⇝ 𝐾𝐸𝑁𝐺 👑",
    "⚔️ 𝐾𝐸𝑁𝐺 × {t} 🖤",
]

emoji_list = [
    "✩‧₊˚😂˖ ᡣ𐭩 ⊹", "✩‧₊˚😭˖ ᡣ𐭩 ⊹", "✩‧₊˚🤣˖ ᡣ𐭩 ⊹", "✩‧₊˚🤪˖ ᡣ𐭩 ⊹",
    "✩‧₊˚🤗˖ ᡣ𐭩 ⊹", "✩‧₊˚🤬˖ ᡣ𐭩 ⊹", "✩‧₊˚😤˖ ᡣ𐭩 ⊹", "✩‧₊˚😒˖ ᡣ𐭩 ⊹",
    "✩‧₊˚🙄˖ ᡣ𐭩 ⊹", "✩‧₊˚😰˖ ᡣ𐭩 ⊹", "✩‧₊˚😓˖ ᡣ𐭩 ⊹", "✩‧₊˚😲˖ ᡣ𐭩 ⊹",
    "✩‧₊˚😈˖ ᡣ𐭩 ⊹", "✩‧₊˚👻˖ ᡣ𐭩 ⊹", "✩‧₊˚😎˖ ᡣ𐭩 ⊹", "✩‧₊˚❤️˖ ᡣ𐭩 ⊹",
    "✩‧₊˚💘˖ ᡣ𐭩 ⊹", "✩‧₊˚💞˖ ᡣ𐭩 ⊹", "✩‧₊˚💕˖ ᡣ𐭩 ⊹", "✩‧₊˚💖˖ ᡣ𐭩 ⊹",
    "✩‧₊˚🖤 ᡣ𐭩 ⊹", "✩‧₊˚🔥˖ ᡣ𐭩 ⊹", "✩‧₊˚🎀˖ ᡣ𐭩 ⊹", "✩‧₊˚💀˖ ᡣ𐭩 ⊹",
    "✩‧₊˚🌙˖ ᡣ𐭩 ⊹", "✩‧₊˚💔˖ ᡣ𐭩 ⊹", "✩‧₊˚💫˖ ᡣ𐭩 ⊹", "✩‧₊˚🌹˖ ᡣ𐭩 ⊹",
]

reply_list = [
    "पिल्ले Lᴜɴᴅ pe उछल ?🧡",
    f"{BRAND_NAME} baap hai rndyke",
    "_✍🏻 𝐘ᴇ 𝐃ᴇᴋʜ ˢᶜʳⁱᵖᵗ ˡⁱᵏʰ ʳᵃʰᵃ ʰᵘ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐁ʜᴏsᴅᴇ 𝐌ᴇɪɴ 😂😂😂",
    "Sᴜᴀʀ Tᴇʀɪ Mᴀᴀ Kɪ Cʜᴜᴛ 😌😌💤💤",
    f"𝐓ᴜ 𝐈ᴅ𝐑 𝐂ᴏᴍᴇʙᴀᴄ𝐊 𝐃ᴇᴛ𝐀 𝐑ᴇ𝐇 𝐆ʏ𝐀 𝐔ᴅʜ𝐑 𝘼𝘽𝙐𝙎𝙄𝙑𝙀 𝐓ᴇʀ𝐈 𝐌ᴀ𝐀 𝐂ʜᴏᴅ 𝐆ʏ𝐀 🩷🩶🩵",
    "Choding ho rhi hai teri maa ki 😬👨🏻‍💻🔥",
    "Teri Maa Ki Chut Mein Loda Daluga Beta 🥵💯",
    "🧐 Teri maa ka bh🤪sda dikh rha hai 😎",
    "Oye Madarchod Uth 😤😡🥵 Teri Maa Ka Choding Tem 😈👻🦶🏻",
    "Teri Maa Ko Football ⚽ bnake uske 𝗕𝗛😈𝗦𝗗𝗘 pe laat 🦶🏻 marunga 🤩🔥",
    "इस मंगलवार को ᴛᴇʀɪ ᴍᴀᴀ ᴋɪ ᴄʜᴜᴛ ᴋᴀ ʙʜᴀɴᴅᴀʀᴀ ʜᴏɢᴀ 😈😘👌🏻",
    "TᗴᖇI ᗰᗩᗩ Kᗩ ᗷOOᖇ ᗷᗴTᗩ 🤣🤮🔥😏🔥😂💞🌧️",
    "𝙈𝘼𝘼 𝙆𝙀 𝙇𝙊𝘿𝙀 🤮",
    "𝗣ᴇʜʟ𝗘 𝗧ᴇʀ𝗜 𝗕ᴇʜᴇ𝗡 𝗖ʜᴏᴅᴜɢ𝗔 𝗙ɪ𝗥 𝗧ᴇʀ𝗜 𝗠ᴀ𝗔 😆😂😆🔥🤢😂🤍😤",
    "𝘚𝘱𝘢𝘮𝘮𝘦𝘳 𝘣𝘢𝘯𝘦𝘨𝘢 𝘳𝘢𝘯𝘥𝘪𝘬𝘦 🤢🔥",
    "𝐀ᴊ𝐀 𝐌ᴄ 𝐁ᴀɴᴀ𝐔 𝐓ᴜᴊʜ𝐄 𝐒ᴘᴀᴍᴍᴇ𝐑 👻💥🤍😹👑",
    f"𝘣𝘰𝘭 {BRAND_NAME} 𝘉𝘢𝘢𝘱 👑",
    "😍 Teri 😡 Randi 🤪 Maa 😤 Ko 😎 Pel 😭 Dunga 😍",
    "Idhar Aa Beta 🤪💔 Teri Maa Chodu 😂😘",
    "Sᴄʀɪᴩᴛꜱ Kᴇɴɢ <> ?𝘼𝘽𝙐𝙎𝙄𝙑𝙀 🌸👑 !!",
    "Teri Maa Bio Mein #Proudrandi 💔🥀 likhti hai 🤩🔥🩷",
    "Rndyk lund se utr 😩👏🏻",
    "Tu hasta reh gya yaaro mein 😁💯💔 Teri maa chudgyi baazaro mein 😂🌹",
    "Teri Maa Chudwa denge re 🪖🔥⛏️🥴🤪💔🩷💯😁😩💞",
    "🩷 Gud ❤️ nyt 🧡 rndyk 💛 kal 🩵 Aaunga 💙 Teri 🖤 Maa 🩶 Chodne 🤍",
    "🥶 Are 😱 Mc 😩 Ye 🤔 Kaise 🤪 Kiya 😏 Teri 😎 Maa 😬 Randi 🙄 Hai 🤮 100% 😂",
    "🩷🩵🤍🩶🖤❤️💚 Ye sare dill teri maa k naam beta 😂😜🔥",
    f"𝘼𝘽𝙐𝙎𝙄𝙑𝙀 𝐁ᴀᴀᴘ 𝐊ᴏ 𝐃ʙᴀ ɴʜɪ 𝐏ᴀʀᴇ ᴄʏᴀ?? 🥶🥱😂",
    "🔮 𝐘ᴇ 𝐃ᴇᴋʜ 𝐉ᴀᴅᴜ 𝐒ᴇ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐂ʜᴏᴅ 𝐃ɪyᴀ 😂🪄😂🪄",
    f"Tumhare Pitashree abhi 💯🔥🗿🌙",
]

swipe_list = [
    "{name} swipe ho gya 💨",
    "🔥 {name} udta hua gaya 🌪️",
    "⚡ {name} ko swipe kar diya 🖤",
    "💀 {name} khatam tata bye bye 👋",
]


async def self_ping_loop():
    while True:
        try:
            if SELF_URL:
                async with aiohttp.ClientSession() as session:
                    await session.get(SELF_URL, timeout=30)
        except Exception:
            pass
        await asyncio.sleep(SELF_PING_INTERVAL)


@app.route("/")
def home():
    return f"""
    <html>
    <head>
        <title>{𝘼𝘽𝙐𝙎𝙄𝙑𝙀} BOT</title>
        <style>
            body{{
                background:#0f0f0f;
                color:white;
                text-align:center;
                font-family:Arial;
                padding-top:120px;
            }}
            h1{{
                font-size:64px;
                color:#00ff88;
                text-shadow:0 0 20px #00ff88;
            }}
            h2{{
                font-size:32px;
                color:#ffffff;
            }}
        </style>
    </head>
    <body>
        <h1>⚡ {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} ⚡</h1>
        <h2>🟢 RUNNING</h2>
    </body>
    </html>
    """


@app.route("/dashboard")
def dashboard():
    rows = ""
    for username in BOT_USERNAMES:
        rows += f"""
        <tr>
            <td>@{username}</td>
            <td style='color:#00ff88;'>🟢 ACTIVE</td>
        </tr>
        """
    return f"""
    <html>
    <head>
        <title>{𝘼𝘽𝙐𝙎𝙄𝙑𝙀} BOTS</title>
        <style>
            body {{
                background:#0f0f0f;
                color:white;
                font-family:Arial;
                text-align:center;
            }}
            h1 {{
                color:#00ff88;
                font-size:56px;
                margin-top:40px;
            }}
            table {{
                margin:auto;
                width:80%;
                border-collapse:collapse;
                margin-top:30px;
            }}
            th,td {{
                border:1px solid #333;
                padding:15px;
                font-size:22px;
            }}
            th {{
                background:#111;
            }}
        </style>
    </head>
    <body>
        <h1>⚡ {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} BOTS ⚡</h1>
        <table>
            <tr>
                <th>BOT USERNAME</th>
                <th>STATUS</th>
            </tr>
            {rows}
        </table>
    </body>
    </html>
    """


SUDO_USERS = [
    int(x.strip())
    for x in os.getenv("SUDO_USERS", "").split(",")
    if x.strip().isdigit()
]


def load_sudo():
    return SUDO_USERS


def save_sudo(_):
    pass


def is_sudo(user_id):
    return user_id == OWNER_ID or user_id in SUDO_USERS


def only_sudo(func):
    async def wrapper(update, context):
        if not update.effective_user or not is_sudo(update.effective_user.id):
            return await update.message.reply_text("You are not sudo ❌")
        return await func(update, context)
    return wrapper


def only_owner(func):
    async def wrapper(update, context):
        if not update.effective_user or update.effective_user.id != OWNER_ID:
            return await update.message.reply_text(f"Only {BRAND_NAME} Can Do This 🧃")
        return await func(update, context)
    return wrapper


nc_tasks          = {}
daksh_tasks       = {}
emo_tasks         = {}
seqnc_tasks       = {}
namednc_tasks     = {}
kengnc_tasks      = {}
brandnc_tasks     = {}
spmnc_tasks       = {}

spam_tasks        = {}
gcspm_tasks       = {}
rspm_tasks        = {}
slidespam_tasks   = {}
targetslide_tasks = {}
forwardspm_tasks  = {}
swipe_tasks       = {}
react_tasks       = {}

reply_tasks       = {}
replybrand_tasks  = {}
pfp_tasks         = {}
timenc_tasks      = {}
flower_tasks      = {}
animal_tasks      = {}
heart_tasks       = {}
fruit_tasks       = {}
ncspam_tasks      = {}

stickerspm_tasks  = {}
gifspm_tasks      = {}
mediaspm_tasks    = {}
voicespm_tasks    = {}

autodel_chats     = set()
saved_media       = {}
muted_users       = {}


def key(context, chat_id):
    return (context.bot.id, chat_id)


def cancel_task_dict(d, k):
    if k in d:
        d[k].cancel()
        del d[k]
        return True
    return False


# ---------------- NC LOOPS ----------------

async def nc_loop(k, prefix, context):
    while k in nc_tasks:
        try:
            await context.bot.set_chat_title(k[1], f"{prefix} {random.choice(nc_titles)}")
            await asyncio.sleep(DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except (TimedOut, NetworkError):
            await asyncio.sleep(3)
        except Exception:
            await asyncio.sleep(2)


async def daksh_loop(k, prefix, context):
    while k in daksh_tasks:
        try:
            await context.bot.set_chat_title(k[1], f"{prefix} {random.choice(daksh_titles)}")
            await asyncio.sleep(DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except (TimedOut, NetworkError):
            await asyncio.sleep(3)
        except Exception:
            await asyncio.sleep(2)


async def emo_loop(k, prefix, context):
    while k in emo_tasks:
        try:
            emo1 = random.choice(emoji_list)
            emo2 = random.choice(emoji_list)
            await context.bot.set_chat_title(k[1], f"{emo1} {prefix} {emo2}")
            await asyncio.sleep(DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except (TimedOut, NetworkError):
            await asyncio.sleep(3)
        except Exception:
            await asyncio.sleep(2)


async def seqnc_loop(k, text, context):
    chars = list(text) if len(text) > 1 else [text]
    idx = 0
    while k in seqnc_tasks:
        try:
            part = text[:idx + 1] if len(text) > 1 else chars[idx % len(chars)]
            await context.bot.set_chat_title(k[1], f"{part} {random.choice(emoji_list)}")
            idx = (idx + 1) % max(len(text), 1)
            await asyncio.sleep(NC_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1.5)


async def namednc_loop(k, name, context):
    while k in namednc_tasks:
        try:
            emo = random.choice(ncspam_emojis)
            await context.bot.set_chat_title(k[1], f"{name} {emo} {random.choice(daksh_titles)}")
            await asyncio.sleep(NC_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1.5)


async def kengnc_loop(k, name, context):
    while k in kengnc_tasks:
        try:
            title = random.choice(keng_styles).format(t=name)
            await context.bot.set_chat_title(k[1], title)
            await asyncio.sleep(NC_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1.5)


async def brandnc_loop(k, name, context):
    while k in brandnc_tasks:
        try:
            title = random.choice(brand_nc_styles).format(t=name)
            await context.bot.set_chat_title(k[1], title)
            await asyncio.sleep(NC_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1.5)


async def spmnc_loop(k, text, context):
    while k in spmnc_tasks:
        try:
            emo = random.choice(ncspam_emojis)
            await context.bot.set_chat_title(k[1], f"{text} {emo}")
            await context.bot.send_message(k[1], f"{text} {emo}")
            await asyncio.sleep(NC_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1.5)


# ---------------- SPAM & SLIDE LOOPS ----------------

async def spam_loop(k, text, context):
    while k in spam_tasks:
        try:
            await context.bot.send_message(k[1], text)
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except (TimedOut, NetworkError):
            await asyncio.sleep(2)
        except Exception:
            await asyncio.sleep(1)


async def gcspm_loop(k, text, context):
    while k in gcspm_tasks:
        try:
            await context.bot.send_message(k[1], f"{text} {random.choice(ncspam_emojis)}")
            await asyncio.sleep(GCSPM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def rspm_loop(k, name, context):
    while k in rspm_tasks:
        try:
            await context.bot.send_message(k[1], f"{name} {random.choice(reply_list)}")
            await asyncio.sleep(RSPM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def slidespam_loop(k, text, context):
    words = text.split()
    if not words:
        words = [text]
    idx = 0
    while k in slidespam_tasks:
        try:
            msg = " ".join(words[idx:] + words[:idx])
            await context.bot.send_message(k[1], msg)
            idx = (idx + 1) % len(words)
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def targetslide_loop(k, name, context):
    while k in targetslide_tasks:
        try:
            line = random.choice(reply_list)
            await context.bot.send_message(k[1], f"🎯 {name} ➔ {line}")
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def forwardspm_loop(k, from_chat_id, message_id, context):
    while k in forwardspm_tasks:
        try:
            await context.bot.forward_message(
                chat_id=k[1],
                from_chat_id=from_chat_id,
                message_id=message_id
            )
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1.5)


async def swipe_loop(k, name, context):
    while k in swipe_tasks:
        try:
            await context.bot.send_message(k[1], random.choice(swipe_list).format(name=name))
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def react_loop(k, msg_id, emoji_char, context):
    while k in react_tasks:
        try:
            await context.bot.set_message_reaction(
                chat_id=k[1],
                message_id=msg_id,
                reaction=[{"type": "emoji", "emoji": emoji_char}]
            )
            await asyncio.sleep(1.2)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(2)


# ---------------- REPLY & MEDIA LOOPS ----------------

async def reply_loop(k, msg_id, context):
    while k in reply_tasks:
        try:
            for _ in range(15):
                if k not in reply_tasks:
                    return
                await context.bot.send_message(
                    k[1],
                    random.choice(reply_list),
                    reply_to_message_id=msg_id
                )
                await asyncio.sleep(0.2)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except (TimedOut, NetworkError):
            await asyncio.sleep(2)
        except Exception:
            await asyncio.sleep(1)


async def replybrand_loop(k, msg_id, context):
    while k in replybrand_tasks:
        try:
            line = random.choice(reply_list)
            await context.bot.send_message(
                k[1],
                f"{BRAND_NAME} ✘ {line}",
                reply_to_message_id=msg_id
            )
            await asyncio.sleep(0.4)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def pfp_loop(k, file_id, context):
    while k in pfp_tasks:
        try:
            tg_file = await context.bot.get_file(file_id)
            photo_bytes = io.BytesIO()
            await tg_file.download_to_memory(photo_bytes)
            photo_bytes.seek(0)
            photo_bytes.name = "pfp.jpg"
            await context.bot.set_chat_photo(k[1], photo=photo_bytes)
            await asyncio.sleep(PFP_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except (TimedOut, NetworkError):
            await asyncio.sleep(5)
        except Exception:
            await asyncio.sleep(5)


async def timenc_loop(k, prefix, context):
    while k in timenc_tasks:
        try:
            dt = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
            time_str = dt.strftime("%I:%M %p")
            emo1 = random.choice(clock_emojis)
            emo2 = random.choice(clock_emojis)
            await context.bot.set_chat_title(k[1], f"{emo1} {prefix} {time_str} {emo2}")
            await asyncio.sleep(TIME_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(2)


async def flower_loop(k, prefix, context):
    while k in flower_tasks:
        try:
            await context.bot.set_chat_title(k[1], f"{random.choice(flower_emojis)} {prefix} {random.choice(flower_emojis)}")
            await asyncio.sleep(FLOWER_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(2)


async def animal_loop(k, prefix, context):
    while k in animal_tasks:
        try:
            await context.bot.set_chat_title(k[1], f"{random.choice(animal_emojis)} {prefix} {random.choice(animal_emojis)}")
            await asyncio.sleep(ANIMAL_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(2)


async def heart_loop(k, prefix, context):
    while k in heart_tasks:
        try:
            await context.bot.set_chat_title(k[1], f"{random.choice(heart_emojis)} {prefix} {random.choice(heart_emojis)}")
            await asyncio.sleep(HEART_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(2)


async def fruit_loop(k, prefix, context):
    while k in fruit_tasks:
        try:
            await context.bot.set_chat_title(k[1], f"{random.choice(fruit_emojis)} {prefix} {random.choice(fruit_emojis)}")
            await asyncio.sleep(FRUIT_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(2)


def make_ncspam_msgs(target):
    line1 = f"{target}   ƓƛƝƊ Ƙƛ ʆƠƦ ԼƓƛԼЄ ƛƁӇƖ ƁƛƛƤ ƘƠ ƁӇƛƓƛ ƝӇƖ ƤƳƓƛ_/\n"
    line2 = f"{target}   𝐊𝐄 𝐁𝐀𝐀𝐏 { 𝗔𝗕𝗛𝗜 } 𝐘𝐄 𝐇𝐀𝐈 𝐈𝐍𝐊𝐈 𝐌𝐀 𝐊𝐄 𝐘𝐀𝐀𝐑\n"
    line3 = f"{target}   ƧƛƳ ƛƁӇƖ ƁƛƛƤ ƠƤ__/\n"
    line4 = f" {target}   ƁƖӇƛƦƖ ƓƛƝƓ ƬƲM ƧƛƁƘƖ Mƛ Ƙƛ ƁӇƠƧƊƛ࿐ཽ༵\n"
    return [line1 * 22, line2 * 29, line3 * 25, line4 * 24]


async def ncspam_combo_loop(k, target, context):
    msgs = make_ncspam_msgs(target)
    while k in ncspam_tasks:
        try:
            await context.bot.send_message(k[1], random.choice(msgs))
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            pass

        await asyncio.sleep(NCSPAM_DELAY)
        if k not in ncspam_tasks:
            break

        try:
            emo = random.choice(ncspam_emojis)
            title = f"{target}𓂃˖˳·˖ ִֶָ ⋆{emo}͙⋆ ִֶָ˖·˳˖𓂃 ִֶָ⁀➴༯ sꪶꪖꪜꫀ ִֶָ. ..𓂃 ࣪ ִֶָ🌈་༘࿐ 𝗟𝗡𝗗 𝗖𝗛𝗢𝗢𝗦 -/- ⋆˚{emo} ݁˖⭑"
            await context.bot.set_chat_title(k[1], title)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            pass

        await asyncio.sleep(NCSPAM_DELAY)


async def stickerspm_loop(k, sticker_id, context):
    while k in stickerspm_tasks:
        try:
            await context.bot.send_sticker(k[1], sticker=sticker_id)
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def gifspm_loop(k, anim_id, context):
    while k in gifspm_tasks:
        try:
            await context.bot.send_animation(k[1], animation=anim_id)
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def mediaspm_loop(k, media_type, file_id, context):
    while k in mediaspm_tasks:
        try:
            if media_type == "photo":
                await context.bot.send_photo(k[1], photo=file_id)
            elif media_type == "video":
                await context.bot.send_video(k[1], video=file_id)
            elif media_type == "document":
                await context.bot.send_document(k[1], document=file_id)
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


async def voicespm_loop(k, voice_id, context):
    while k in voicespm_tasks:
        try:
            await context.bot.send_voice(k[1], voice=voice_id)
            await asyncio.sleep(SPAM_DELAY)
        except RetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
        except asyncio.CancelledError:
            break
        except Exception:
            await asyncio.sleep(1)


# ---------------- INTELLIGENCE COMMANDS ----------------

@only_owner
async def addbot_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}addbot <token>")
    token = context.args[0].strip()
    if token in ACTIVE_BOT_APPS:
        return await update.message.reply_text("⚠️ Bot token already active!")
    try:
        asyncio.create_task(run_bot(token))
        BOT_ORDER.append(token)
        await update.message.reply_text(f"✅ Starting bot `{token[:10]}...`", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to start bot: {e}")


@only_owner
async def delbot_cmd(update, context):
    if not context.args or not context.args[0].isdigit():
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}delbot <number>")
    idx = int(context.args[0]) - 1
    if idx < 0 or idx >= len(BOT_ORDER):
        return await update.message.reply_text("❌ Invalid bot position!")
    token = BOT_ORDER.pop(idx)
    info = ACTIVE_BOT_APPS.pop(token, None)
    if info:
        uname = info.get("username")
        if uname in BOT_USERNAMES:
            BOT_USERNAMES.remove(uname)
        if info.get("task") and not info["task"].done():
            info["task"].cancel()
        await update.message.reply_text(f"🗑️ Removed bot #{idx + 1} (@{uname or 'unknown'})")
    else:
        await update.message.reply_text("🗑️ Bot entry removed.")


async def listbots_cmd(update, context):
    if not BOT_ORDER:
        return await update.message.reply_text("🤖 No bots configured.")
    lines = ["🤖 **BOT FLEET:**\n"]
    for i, tok in enumerate(BOT_ORDER, start=1):
        info = ACTIVE_BOT_APPS.get(tok, {})
        uname = info.get("username") or "starting..."
        status = "🟢 Active" if info.get("task") and not info["task"].done() else "🔴 Stopped"
        lines.append(f"{i}. @{uname} (`{tok[:8]}...`) — {status}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


# ---------------- NC COMMANDS ----------------

@only_sudo
async def baapnc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}baapnc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in nc_tasks:
        return await update.message.reply_text("🔀 NC already running in this group")
    nc_tasks[k] = asyncio.create_task(nc_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 NC Loop Started")


@only_sudo
async def dbaapnc(update, context):
    if cancel_task_dict(nc_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 NC Loop Stopped")
    else:
        await update.message.reply_text("⚠️ No NC loop running")


@only_sudo
async def dakshnc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}dakshnc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in daksh_tasks:
        return await update.message.reply_text(f"🔀 {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC already running")
    daksh_tasks[k] = asyncio.create_task(daksh_loop(k, " ".join(context.args), context))
    await update.message.reply_text(f"🔁 {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC Started")


@only_sudo
async def ddakshnc(update, context):
    if cancel_task_dict(daksh_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text(f"🛑 {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC Stopped")
    else:
        await update.message.reply_text(f"⚠️ No {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC running")


@only_sudo
async def anc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}anc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in emo_tasks:
        return await update.message.reply_text("🔀 Emoji loop already running")
    emo_tasks[k] = asyncio.create_task(emo_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Emoji NC Started ✅")


@only_sudo
async def danc(update, context):
    if cancel_task_dict(emo_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Emoji NC Stopped")
    else:
        await update.message.reply_text("⚠️ No emoji loop running")


@only_sudo
async def sequentialnc_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}sequentialnc <text>")
    k = key(context, update.effective_chat.id)
    if k in seqnc_tasks:
        return await update.message.reply_text("🔀 Sequential NC already running")
    seqnc_tasks[k] = asyncio.create_task(seqnc_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Sequential NC Started ✅")


@only_sudo
async def dsequentialnc_cmd(update, context):
    if cancel_task_dict(seqnc_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Sequential NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Sequential NC running")


@only_sudo
async def nc_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}nc <name>")
    k = key(context, update.effective_chat.id)
    if k in namednc_tasks:
        return await update.message.reply_text("🔀 Named NC already running")
    namednc_tasks[k] = asyncio.create_task(namednc_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Named NC Started ✅")


@only_sudo
async def dnc_cmd(update, context):
    if cancel_task_dict(namednc_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Named NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Named NC running")


@only_sudo
async def ncemo_cmd(update, context):
    await anc(update, context)


@only_sudo
async def dncemo_cmd(update, context):
    await danc(update, context)


@only_sudo
async def kengnc_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}kengnc <name>")
    k = key(context, update.effective_chat.id)
    if k in kengnc_tasks:
        return await update.message.reply_text("🔀 Keng NC already running")
    kengnc_tasks[k] = asyncio.create_task(kengnc_loop(k, " ".join(context.args), context))
    await update.message.reply_text("👑 Keng NC Started ✅")


@only_sudo
async def dkengnc_cmd(update, context):
    if cancel_task_dict(kengnc_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Keng NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Keng NC running")


@only_sudo
async def brandnc_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}{BRAND_NAME}nc <name>")
    k = key(context, update.effective_chat.id)
    if k in brandnc_tasks:
        return await update.message.reply_text(f"🔀 {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC already running")
    brandnc_tasks[k] = asyncio.create_task(brandnc_loop(k, " ".join(context.args), context))
    await update.message.reply_text(f"🖤 {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC Started ✅")


@only_sudo
async def dbrandnc_cmd(update, context):
    if cancel_task_dict(brandnc_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text(f"🛑 {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC Stopped")
    else:
        await update.message.reply_text(f"⚠️ No {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} NC running")


@only_sudo
async def spmnc_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}spmnc <text>")
    k = key(context, update.effective_chat.id)
    if k in spmnc_tasks:
        return await update.message.reply_text("🔀 SpmNC already running")
    spmnc_tasks[k] = asyncio.create_task(spmnc_loop(k, " ".join(context.args), context))
    await update.message.reply_text("💥 SpmNC Started ✅")


@only_sudo
async def dspmnc_cmd(update, context):
    if cancel_task_dict(spmnc_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 SpmNC Stopped")
    else:
        await update.message.reply_text("⚠️ No SpmNC running")


@only_sudo
async def delaync_cmd(update, context):
    global NC_DELAY
    try:
        ms = float(context.args[0])
        if 50 <= ms <= 60000:
            NC_DELAY = ms / 1000.0
            await update.message.reply_text(f"⏱ NC Delay set: {ms}ms ({NC_DELAY}s)")
        else:
            await update.message.reply_text("⚠️ Range: 50 - 60000 ms")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}delaync <ms>")


@only_sudo
async def timenc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}timenc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in timenc_tasks:
        return await update.message.reply_text("🔀 Time NC already running in this group")
    timenc_tasks[k] = asyncio.create_task(timenc_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Time NC Started ✅")


@only_sudo
async def dtimenc(update, context):
    if cancel_task_dict(timenc_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Time NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Time NC running")


@only_sudo
async def flowernc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}flowernc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in flower_tasks:
        return await update.message.reply_text("🔀 Flower NC already running in this group")
    flower_tasks[k] = asyncio.create_task(flower_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Flower NC Started ✅")


@only_sudo
async def dflowernc(update, context):
    if cancel_task_dict(flower_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Flower NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Flower NC running")


@only_sudo
async def animalnc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}animalnc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in animal_tasks:
        return await update.message.reply_text("🔀 Animal NC already running in this group")
    animal_tasks[k] = asyncio.create_task(animal_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Animal NC Started ✅")


@only_sudo
async def danimalnc(update, context):
    if cancel_task_dict(animal_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Animal NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Animal NC running")


@only_sudo
async def heartnc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}heartnc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in heart_tasks:
        return await update.message.reply_text("🔀 Heart NC already running in this group")
    heart_tasks[k] = asyncio.create_task(heart_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Heart NC Started ✅")


@only_sudo
async def dheartnc(update, context):
    if cancel_task_dict(heart_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Heart NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Heart NC running")


@only_sudo
async def fruitnc(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}fruitnc <prefix>")
    k = key(context, update.effective_chat.id)
    if k in fruit_tasks:
        return await update.message.reply_text("🔀 Fruit NC already running in this group")
    fruit_tasks[k] = asyncio.create_task(fruit_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Fruit NC Started ✅")


@only_sudo
async def dfruitnc(update, context):
    if cancel_task_dict(fruit_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Fruit NC Stopped")
    else:
        await update.message.reply_text("⚠️ No Fruit NC running")


@only_sudo
async def ncspam(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}ncspam <name>")
    target = " ".join(context.args)
    k = key(context, update.effective_chat.id)
    if k in ncspam_tasks:
        return await update.message.reply_text("🔀 NC+Spam combo already running in this group!")
    ncspam_tasks[k] = asyncio.create_task(ncspam_combo_loop(k, target, context))
    await update.message.reply_text(f"🔁 NC + Spam Combo Started ✅\n🎯 Target: {target}")


@only_sudo
async def dncspam(update, context):
    if cancel_task_dict(ncspam_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 NC + Spam Combo Stopped")
    else:
        await update.message.reply_text("⚠️ No NC+Spam combo running")


# ---------------- MEDIA & STICKERS COMMANDS ----------------

@only_sudo
async def tts_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}tts <text>")
    if not HAS_GTTS:
        return await update.message.reply_text("⚠️ Install `gTTS` (`pip install gTTS`) to use tts")
    text = " ".join(context.args)
    buf = io.BytesIO()
    tts = gTTS(text=text, lang="en")
    tts.write_to_fp(buf)
    buf.seek(0)
    buf.name = "tts.mp3"
    await update.message.reply_voice(voice=buf, caption=f"🎙️ {text}")


@only_sudo
async def stickerspm_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied or not replied.sticker:
        return await update.message.reply_text(f"⚠️ Reply to a sticker with {PREFIX}stickerspm")
    k = key(context, update.effective_chat.id)
    if k in stickerspm_tasks:
        return await update.message.reply_text("🔀 Sticker spam already running")
    stickerspm_tasks[k] = asyncio.create_task(stickerspm_loop(k, replied.sticker.file_id, context))
    await update.message.reply_text("🔁 Sticker Spam Started ✅")


@only_sudo
async def dstickerspm_cmd(update, context):
    if cancel_task_dict(stickerspm_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Sticker Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No Sticker spam running")


@only_sudo
async def gifspm_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied or not replied.animation:
        return await update.message.reply_text(f"⚠️ Reply to a GIF/animation with {PREFIX}gifspm")
    k = key(context, update.effective_chat.id)
    if k in gifspm_tasks:
        return await update.message.reply_text("🔀 GIF spam already running")
    gifspm_tasks[k] = asyncio.create_task(gifspm_loop(k, replied.animation.file_id, context))
    await update.message.reply_text("🔁 GIF Spam Started ✅")


@only_sudo
async def dgifspm_cmd(update, context):
    if cancel_task_dict(gifspm_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 GIF Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No GIF spam running")


@only_sudo
async def mediaspm_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied:
        return await update.message.reply_text(f"⚠️ Reply to a photo, video, or document with {PREFIX}mediaspm")
    media_type, file_id = None, None
    if replied.photo:
        media_type, file_id = "photo", replied.photo[-1].file_id
    elif replied.video:
        media_type, file_id = "video", replied.video.file_id
    elif replied.document:
        media_type, file_id = "document", replied.document.file_id
    else:
        return await update.message.reply_text("⚠️ Unsupported media type")
    k = key(context, update.effective_chat.id)
    if k in mediaspm_tasks:
        return await update.message.reply_text("🔀 Media spam already running")
    mediaspm_tasks[k] = asyncio.create_task(mediaspm_loop(k, media_type, file_id, context))
    await update.message.reply_text("🔁 Media Spam Started ✅")


@only_sudo
async def dmediaspm_cmd(update, context):
    if cancel_task_dict(mediaspm_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Media Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No Media spam running")


@only_sudo
async def voicespm_cmd(update, context):
    replied = update.message.reply_to_message
    voice_id = None
    if replied and replied.voice:
        voice_id = replied.voice.file_id
    elif replied and replied.audio:
        voice_id = replied.audio.file_id
    if not voice_id:
        return await update.message.reply_text(f"⚠️ Reply to a voice note or audio with {PREFIX}voicespm")
    k = key(context, update.effective_chat.id)
    if k in voicespm_tasks:
        return await update.message.reply_text("🔀 Voice spam already running")
    voicespm_tasks[k] = asyncio.create_task(voicespm_loop(k, voice_id, context))
    await update.message.reply_text("🔁 Voice Spam Started ✅")


@only_sudo
async def dvoicespm_cmd(update, context):
    if cancel_task_dict(voicespm_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Voice Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No Voice spam running")


@only_sudo
async def changepfp(update, context):
    k = key(context, update.effective_chat.id)
    if k in pfp_tasks:
        return await update.message.reply_text(f"🖼️ PFP loop already running! Use {PREFIX}dpfp to stop.")
    replied = update.message.reply_to_message
    if not replied or not replied.photo:
        return await update.message.reply_text(f"⚠️ Reply to a photo with {PREFIX}changepfp or {PREFIX}pfp!")
    file_id = replied.photo[-1].file_id
    pfp_tasks[k] = asyncio.create_task(pfp_loop(k, file_id, context))
    await update.message.reply_text(f"🔁 PFP Loop Started ✅ (every {PFP_DELAY}s)")


@only_sudo
async def dpfp(update, context):
    if cancel_task_dict(pfp_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 PFP Loop Stopped")
    else:
        await update.message.reply_text("⚠️ No PFP loop running in this group")


@only_sudo
async def gpfp_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied or not replied.photo:
        return await update.message.reply_text(f"⚠️ Reply to a photo with {PREFIX}gpfp to set group photo once")
    tg_file = await context.bot.get_file(replied.photo[-1].file_id)
    buf = io.BytesIO()
    await tg_file.download_to_memory(buf)
    buf.seek(0)
    buf.name = "group.jpg"
    await context.bot.set_chat_photo(update.effective_chat.id, photo=buf)
    await update.message.reply_text("🖼️ Group PFP Updated ✅")


@only_sudo
async def save_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied:
        return await update.message.reply_text(f"⚠️ Reply to a message/media with {PREFIX}save")
    k = key(context, update.effective_chat.id)
    item = {"text": replied.text or replied.caption or "", "type": "text", "file_id": None}
    if replied.photo:
        item = {"text": replied.caption or "", "type": "photo", "file_id": replied.photo[-1].file_id}
    elif replied.video:
        item = {"text": replied.caption or "", "type": "video", "file_id": replied.video.file_id}
    elif replied.sticker:
        item = {"text": "", "type": "sticker", "file_id": replied.sticker.file_id}
    elif replied.animation:
        item = {"text": replied.caption or "", "type": "animation", "file_id": replied.animation.file_id}
    elif replied.voice:
        item = {"text": "", "type": "voice", "file_id": replied.voice.file_id}
    elif replied.document:
        item = {"text": replied.caption or "", "type": "document", "file_id": replied.document.file_id}
    saved_media.setdefault(k, []).append(item)
    await update.message.reply_text(f"💾 Saved (#{len(saved_media[k])}) ✅")


@only_sudo
async def del_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied:
        return await update.message.reply_text(f"⚠️ Reply to a message with {PREFIX}del")
    try:
        await replied.delete()
        await update.message.delete()
    except Exception as e:
        await update.message.reply_text(f"❌ Could not delete: {e}")


@only_sudo
async def gsave_cmd(update, context):
    k = key(context, update.effective_chat.id)
    items = saved_media.get(k, [])
    if not items:
        return await update.message.reply_text("⚠️ Nothing saved in this group.")
    item = items[-1]
    t = item["type"]
    fid = item["file_id"]
    cap = item["text"] or None
    if t == "photo" and fid:
        await update.message.reply_photo(photo=fid, caption=cap)
    elif t == "video" and fid:
        await update.message.reply_video(video=fid, caption=cap)
    elif t == "sticker" and fid:
        await update.message.reply_sticker(sticker=fid)
    elif t == "animation" and fid:
        await update.message.reply_animation(animation=fid, caption=cap)
    elif t == "voice" and fid:
        await update.message.reply_voice(voice=fid)
    elif t == "document" and fid:
        await update.message.reply_document(document=fid, caption=cap)
    else:
        await update.message.reply_text(cap or "(empty saved message)")


@only_sudo
async def delaypfp_cmd(update, context):
    global PFP_DELAY
    try:
        ms = float(context.args[0])
        if 500 <= ms <= 600000:
            PFP_DELAY = ms / 1000.0
            await update.message.reply_text(f"⏱ PFP Delay set: {ms}ms ({PFP_DELAY}s)")
        else:
            await update.message.reply_text("⚠️ Range: 500 - 600000 ms")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}delaypfp <ms>")


@only_sudo
async def delallmedia_cmd(update, context):
    k = key(context, update.effective_chat.id)
    saved_media.pop(k, None)
    replied = update.message.reply_to_message
    if replied:
        try:
            await replied.delete()
        except Exception:
            pass
    await update.message.reply_text("🗑️ Cleared saved media for this chat ✅")


# ---------------- SLIDE & SPAM COMMANDS ----------------

@only_sudo
async def spam(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}spam <text>")
    k = key(context, update.effective_chat.id)
    if k in spam_tasks:
        return await update.message.reply_text("🔀 Spam already running")
    spam_tasks[k] = asyncio.create_task(spam_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🔁 Spam Loop Started")


@only_sudo
async def unspam(update, context):
    if cancel_task_dict(spam_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Spam Loop Stopped")
    else:
        await update.message.reply_text("⚠️ No spam running")


@only_sudo
async def spm_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}spm <text>")
    k = key(context, update.effective_chat.id)
    if k in gcspm_tasks:
        return await update.message.reply_text("🔀 GC Spam already running")
    gcspm_tasks[k] = asyncio.create_task(gcspm_loop(k, " ".join(context.args), context))
    await update.message.reply_text("💥 GC Spam Started ✅")


@only_sudo
async def dspm_cmd(update, context):
    if cancel_task_dict(gcspm_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 GC Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No GC Spam running")


@only_sudo
async def rspm_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}rspm <name>")
    k = key(context, update.effective_chat.id)
    if k in rspm_tasks:
        return await update.message.reply_text("🔀 Reply Spam already running")
    rspm_tasks[k] = asyncio.create_task(rspm_loop(k, " ".join(context.args), context))
    await update.message.reply_text("💥 Reply Spam Started ✅")


@only_sudo
async def drspm_cmd(update, context):
    if cancel_task_dict(rspm_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Reply Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No Reply Spam running")


@only_sudo
async def slidespam_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}slidespam <text>")
    k = key(context, update.effective_chat.id)
    if k in slidespam_tasks:
        return await update.message.reply_text("🔀 Slide spam already running")
    slidespam_tasks[k] = asyncio.create_task(slidespam_loop(k, " ".join(context.args), context))
    await update.message.reply_text("💦 Slide Spam Started ✅")


@only_sudo
async def dslidespam_cmd(update, context):
    if cancel_task_dict(slidespam_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Slide Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No Slide spam running")


@only_sudo
async def targetslide_cmd(update, context):
    if not context.args:
        return await update.message.reply_text(f"⚠️ Usage: {PREFIX}targetslide <name>")
    k = key(context, update.effective_chat.id)
    if k in targetslide_tasks:
        return await update.message.reply_text("🔀 Target slide already running")
    targetslide_tasks[k] = asyncio.create_task(targetslide_loop(k, " ".join(context.args), context))
    await update.message.reply_text("🎯 Target Slide Started ✅")


@only_sudo
async def dtargetslide_cmd(update, context):
    if cancel_task_dict(targetslide_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Target Slide Stopped")
    else:
        await update.message.reply_text("⚠️ No Target slide running")


@only_sudo
async def forwardspm_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied:
        return await update.message.reply_text(f"⚠️ Reply to a message with {PREFIX}forwardspm")
    k = key(context, update.effective_chat.id)
    if k in forwardspm_tasks:
        return await update.message.reply_text("🔀 Forward spam already running")
    forwardspm_tasks[k] = asyncio.create_task(
        forwardspm_loop(k, replied.chat.id, replied.message_id, context)
    )
    await update.message.reply_text("🔁 Forward Spam Started ✅")


@only_sudo
async def dforwardspm_cmd(update, context):
    if cancel_task_dict(forwardspm_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Forward Spam Stopped")
    else:
        await update.message.reply_text("⚠️ No Forward spam running")


@only_sudo
async def dallspm_cmd(update, context):
    k = key(context, update.effective_chat.id)
    stopped = 0
    for d in (
        spam_tasks, gcspm_tasks, rspm_tasks, slidespam_tasks,
        targetslide_tasks, forwardspm_tasks, ncspam_tasks,
        stickerspm_tasks, gifspm_tasks, mediaspm_tasks, voicespm_tasks
    ):
        if cancel_task_dict(d, k):
            stopped += 1
    await update.message.reply_text(f"🛑 Stopped {stopped} spam task(s) ✅")


@only_sudo
async def delaygcspm_cmd(update, context):
    global GCSPM_DELAY, SPAM_DELAY
    try:
        ms = float(context.args[0])
        if 50 <= ms <= 60000:
            GCSPM_DELAY = ms / 1000.0
            SPAM_DELAY = ms / 1000.0
            await update.message.reply_text(f"⏱ GC Spam Delay set: {ms}ms")
        else:
            await update.message.reply_text("⚠️ Range: 50 - 60000 ms")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}delaygcspm <ms>")


@only_sudo
async def delayrspm_cmd(update, context):
    global RSPM_DELAY
    try:
        ms = float(context.args[0])
        if 50 <= ms <= 60000:
            RSPM_DELAY = ms / 1000.0
            await update.message.reply_text(f"⏱ Reply Spam Delay set: {ms}ms")
        else:
            await update.message.reply_text("⚠️ Range: 50 - 60000 ms")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}delayrspm <ms>")


# ---------------- REPLY, REACT & SWIPE ----------------

@only_sudo
async def replydaksh(update, context):
    if not update.message.reply_to_message:
        return await update.message.reply_text(f"⚠️ Reply to a message with {PREFIX}reply{BRAND_NAME}")
    k = key(context, update.effective_chat.id)
    if k in reply_tasks:
        return await update.message.reply_text("🔀 Reply loop already running")
    reply_tasks[k] = asyncio.create_task(reply_loop(k, update.message.reply_to_message.message_id, context))
    await update.message.reply_text(f"⚡ Reply {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} Started")


@only_sudo
async def dreply(update, context):
    if cancel_task_dict(reply_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text(f"🛑 Reply {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} Stopped")
    else:
        await update.message.reply_text("⚠️ No reply loop running")


@only_sudo
async def replybrand_cmd(update, context):
    if not update.message.reply_to_message:
        return await update.message.reply_text(f"⚠️ Reply to a message with {PREFIX}reply{𝘼𝘽𝙐𝙎𝙄𝙑𝙀}")
    k = key(context, update.effective_chat.id)
    if k in replybrand_tasks:
        return await update.message.reply_text("🔀 Reply loop already running")
    replybrand_tasks[k] = asyncio.create_task(replybrand_loop(k, update.message.reply_to_message.message_id, context))
    await update.message.reply_text("🔥 Reply Loop Started ✅")


@only_sudo
async def dreplybrand_cmd(update, context):
    if cancel_task_dict(replybrand_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Reply Loop Stopped")
    else:
        await update.message.reply_text("⚠️ No reply loop running")


@only_sudo
async def react_cmd(update, context):
    replied = update.message.reply_to_message
    if not replied:
        return await update.message.reply_text(f"⚠️ Reply to a message with {PREFIX}react <emoji>")
    emo = context.args[0] if context.args else "🔥"
    k = key(context, update.effective_chat.id)
    if k in react_tasks:
        react_tasks[k].cancel()
    react_tasks[k] = asyncio.create_task(react_loop(k, replied.message_id, emo, context))
    await update.message.reply_text(f"⚡ Reacting with {emo} ✅")


@only_sudo
async def dreact_cmd(update, context):
    if cancel_task_dict(react_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 React Loop Stopped")
    else:
        await update.message.reply_text("⚠️ No React loop running")


@only_sudo
async def swipe_cmd(update, context):
    name = " ".join(context.args) if context.args else (
        update.message.reply_to_message.from_user.first_name
        if update.message.reply_to_message and update.message.reply_to_message.from_user
        else "Target"
    )
    k = key(context, update.effective_chat.id)
    if k in swipe_tasks:
        return await update.message.reply_text("🔀 Swipe loop already running")
    swipe_tasks[k] = asyncio.create_task(swipe_loop(k, name, context))
    await update.message.reply_text(f"💨 Swipe Started on {name} ✅")


@only_sudo
async def dswipe_cmd(update, context):
    if cancel_task_dict(swipe_tasks, key(context, update.effective_chat.id)):
        await update.message.reply_text("🛑 Swipe Stopped")
    else:
        await update.message.reply_text("⚠️ No Swipe loop running")


# ---------------- MUTE & ADMIN COMMANDS ----------------

async def _resolve_target_user(update, context):
    if update.message.reply_to_message and update.message.reply_to_message.from_user:
        return update.message.reply_to_message.from_user.id
    if context.args:
        arg = context.args[0].lstrip("@")
        if arg.isdigit():
            return int(arg)
        for ent in (update.message.entities or []):
            if ent.user:
                return ent.user.id
    return None


@only_sudo
async def mute_cmd(update, context):
    uid = await _resolve_target_user(update, context)
    if not uid:
        return await update.message.reply_text(f"⚠️ Reply to a user or pass user ID / mention with {PREFIX}mute")
    try:
        perms = ChatPermissions(can_send_messages=False)
        await context.bot.restrict_chat_member(update.effective_chat.id, uid, permissions=perms)
        k = key(context, update.effective_chat.id)
        muted_users.setdefault(k, set()).add(uid)
        await update.message.reply_text(f"🤫 Muted `{uid}` ✅", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Mute failed: {e}")


@only_sudo
async def unmute_cmd(update, context):
    uid = await _resolve_target_user(update, context)
    if not uid:
        return await update.message.reply_text(f"⚠️ Reply to a user or pass user ID / mention with {PREFIX}unmute")
    try:
        perms = ChatPermissions(
            can_send_messages=True,
            can_send_media_messages=True,
            can_send_polls=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
            can_change_info=False,
            can_invite_users=True,
            can_pin_messages=False,
        )
        await context.bot.restrict_chat_member(update.effective_chat.id, uid, permissions=perms)
        k = key(context, update.effective_chat.id)
        muted_users.get(k, set()).discard(uid)
        await update.message.reply_text(f"🔊 Unmuted `{uid}` ✅", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Unmute failed: {e}")


@only_sudo
async def mutelist_cmd(update, context):
    k = key(context, update.effective_chat.id)
    users = sorted(muted_users.get(k, set()))
    if not users:
        return await update.message.reply_text("🤫 No muted users tracked in this chat.")
    await update.message.reply_text("🤫 **MUTED USERS:**\n" + "\n".join(map(str, users)), parse_mode="Markdown")


@only_sudo
async def promoteall_cmd(update, context):
    replied = update.message.reply_to_message
    uid = replied.from_user.id if (replied and replied.from_user) else None
    if not uid and context.args and context.args[0].isdigit():
        uid = int(context.args[0])
    if not uid:
        return await update.message.reply_text(f"⚠️ Reply to a user or pass user ID with {PREFIX}promoteall")
    try:
        await context.bot.promote_chat_member(
            chat_id=update.effective_chat.id,
            user_id=uid,
            can_change_info=True,
            can_post_messages=True,
            can_edit_messages=True,
            can_delete_messages=True,
            can_invite_users=True,
            can_restrict_members=True,
            can_pin_messages=True,
            can_promote_members=False,
            can_manage_video_chats=True,
        )
        await update.message.reply_text(f"👑 Promoted `{uid}` ✅", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"❌ Promote failed: {e}")


@only_sudo
async def promoteallbots_cmd(update, context):
    promoted = 0
    for info in ACTIVE_BOT_APPS.values():
        bid = info.get("id")
        if not bid:
            continue
        try:
            await context.bot.promote_chat_member(
                chat_id=update.effective_chat.id,
                user_id=bid,
                can_change_info=True,
                can_delete_messages=True,
                can_invite_users=True,
                can_restrict_members=True,
                can_pin_messages=True,
                can_manage_video_chats=True,
            )
            promoted += 1
        except Exception:
            pass
    await update.message.reply_text(f"🤖 Promoted {promoted} fleet bot(s) ✅")


@only_owner
async def addsudo(update, context):
    uid = await _resolve_target_user(update, context)
    if not uid:
        return await update.message.reply_text(f"⚠️ Reply to a user or pass user ID with {PREFIX}addsudo")
    s = load_sudo()
    if uid not in s:
        s.append(uid)
        save_sudo(s)
    await update.message.reply_text(f"✅ Added `{uid}` to sudo", parse_mode="Markdown")


@only_owner
async def delsudo_cmd(update, context):
    uid = await _resolve_target_user(update, context)
    if not uid:
        return await update.message.reply_text(f"⚠️ Reply to a user or pass user ID with {PREFIX}delsudo")
    s = load_sudo()
    if uid in s:
        s.remove(uid)
        save_sudo(s)
    await update.message.reply_text(f"❌ Removed `{uid}` from sudo", parse_mode="Markdown")


@only_owner
async def listsudo(update, context):
    s = load_sudo()
    text = "👑 SUDO USERS:\n\n" + "\n".join(map(str, s)) if s else "No sudo users"
    await update.message.reply_text(text)


# ---------------- SYSTEM CONTROL COMMANDS ----------------

@only_sudo
async def startpfp_cmd(update, context):
    await changepfp(update, context)


async def activebots_cmd(update, context):
    active = [f"@{info['username']}" for info in ACTIVE_BOT_APPS.values() if info.get("username")]
    await update.message.reply_text(
        f"🟢 Active Bots ({len(active)}):\n" + ("\n".join(active) if active else "None")
    )


async def missingbots_cmd(update, context):
    missing = []
    for i, tok in enumerate(BOT_ORDER, start=1):
        info = ACTIVE_BOT_APPS.get(tok)
        if not info or not info.get("task") or info["task"].done():
            missing.append(f"#{i} (`{tok[:8]}...`)")
    await update.message.reply_text(
        f"🔴 Missing/Stopped Bots ({len(missing)}):\n" + ("\n".join(missing) if missing else "None"),
        parse_mode="Markdown"
    )


async def uptime_cmd(update, context):
    elapsed = int(time.time() - START_TIME)
    days, rem = divmod(elapsed, 86400)
    hrs, rem = divmod(rem, 3600)
    mins, secs = divmod(rem, 60)
    await update.message.reply_text(f"⏱️ Uptime: {days}d {hrs}h {mins}m {secs}s")


async def on_cmd(update, context):
    await update.message.reply_text(f"⚡ **{𝘼𝘽𝙐𝙎𝙄𝙑𝙀} IS ONLINE & READY** 🟢", parse_mode="Markdown")


@only_sudo
async def optimize_cmd(update, context):
    pruned = 0
    all_dicts = [
        nc_tasks, daksh_tasks, emo_tasks, seqnc_tasks, namednc_tasks,
        kengnc_tasks, brandnc_tasks, spmnc_tasks, spam_tasks, gcspm_tasks,
        rspm_tasks, slidespam_tasks, targetslide_tasks, forwardspm_tasks,
        swipe_tasks, react_tasks, reply_tasks, replybrand_tasks, pfp_tasks,
        timenc_tasks, flower_tasks, animal_tasks, heart_tasks, fruit_tasks,
        ncspam_tasks, stickerspm_tasks, gifspm_tasks, mediaspm_tasks, voicespm_tasks
    ]
    for d in all_dicts:
        done_keys = [k for k, t in d.items() if t.done()]
        for k in done_keys:
            del d[k]
            pruned += 1
    collected = gc.collect()
    await update.message.reply_text(f"🧹 Optimized! Pruned {pruned} finished tasks, GC collected {collected} objects ✅")


@only_owner
async def leave_cmd(update, context):
    chat_id = update.effective_chat.id
    await update.message.reply_text("👋 Leaving chat across fleet...")
    for info in list(ACTIVE_BOT_APPS.values()):
        b_app = info.get("app")
        if b_app:
            try:
                await b_app.bot.leave_chat(chat_id)
            except Exception:
                pass


@only_sudo
async def stopall(update, context):
    k = key(context, update.effective_chat.id)
    count = 0
    task_dicts = [
        nc_tasks, daksh_tasks, emo_tasks, seqnc_tasks, namednc_tasks,
        kengnc_tasks, brandnc_tasks, spmnc_tasks, timenc_tasks,
        flower_tasks, animal_tasks, heart_tasks, fruit_tasks,
        ncspam_tasks, spam_tasks, gcspm_tasks, rspm_tasks,
        slidespam_tasks, targetslide_tasks, forwardspm_tasks,
        swipe_tasks, react_tasks, pfp_tasks, reply_tasks, replybrand_tasks,
        stickerspm_tasks, gifspm_tasks, mediaspm_tasks, voicespm_tasks
    ]
    for d in task_dicts:
        if cancel_task_dict(d, k):
            count += 1
    if k in autodel_chats:
        autodel_chats.discard(k)
        count += 1
    if count > 0:
        await update.message.reply_text(f"🛑 ALL LOOPS STOPPED! ({count} tasks terminated in this group) ✅")
    else:
        await update.message.reply_text("⚠️ No active loops to stop in this group!")


@only_sudo
async def autodel(update, context):
    k = key(context, update.effective_chat.id)
    if k in autodel_chats:
        return await update.message.reply_text("🔀 Auto-Delete already ON in this group!")
    autodel_chats.add(k)
    await update.message.reply_text("🗑️ Auto-Delete ON ✅")


@only_sudo
async def dautodel(update, context):
    k = key(context, update.effective_chat.id)
    if k in autodel_chats:
        autodel_chats.discard(k)
        await update.message.reply_text("🛑 Auto-Delete OFF")
    else:
        await update.message.reply_text("⚠️ Auto-Delete is not running")


@only_sudo
async def deldelay(update, context):
    global DEL_DELAY
    try:
        sec = float(context.args[0])
        if 0 <= sec <= 30:
            DEL_DELAY = sec
            await update.message.reply_text(f"⏱ Delete Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0 - 30")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}deldelay <sec>")


async def ready(update, context):
    await update.message.reply_text(f"❤️‍🔥 {𝘼𝘽𝙐𝙎𝙄𝙑𝙀} READY 💥\n\n😈 Lᴇᴛ's Bᴇɢɪɴ...")


async def ping(update, context):
    start = time.time()
    msg = await update.message.reply_text("Pinging...")
    end = time.time()
    await msg.edit_text(f"🏓 {round((end - start) * 1000)} ms")


async def status(update, context):
    await update.message.reply_text(
        f"NC:{len(nc_tasks)} | SEQ:{len(seqnc_tasks)} | BRD:{len(brandnc_tasks)} | KENG:{len(kengnc_tasks)} | "
        f"SPAM:{len(spam_tasks)+len(gcspm_tasks)} | RSPM:{len(rspm_tasks)} | SLIDE:{len(slidespam_tasks)+len(targetslide_tasks)} | "
        f"COMBO:{len(ncspam_tasks)} | PFP:{len(pfp_tasks)} | MEDIA:{len(stickerspm_tasks)+len(gifspm_tasks)+len(mediaspm_tasks)+len(voicespm_tasks)}"
    )


async def myid(update, context):
    await update.message.reply_text(f"🆔 {update.effective_user.id}")


@only_owner
async def refresh(update, context):
    await update.message.reply_text("🔄 Refreshed sudo list")


@only_sudo
async def delay(update, context):
    global DELAY
    try:
        sec = float(context.args[0])
        if 0.1 <= sec <= 20:
            DELAY = sec
            await update.message.reply_text(f"⏱ Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0.1 - 20")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}delay <sec>")


@only_owner
async def setprefix(update, context):
    global PREFIX
    if not context.args:
        return await update.message.reply_text(f"⚠️ Current prefix: {PREFIX}\nUsage: {PREFIX}prefix <new_prefix>")
    PREFIX = context.args[0]
    await update.message.reply_text(f"✅ Prefix changed to: {PREFIX}")


@only_sudo
async def timedelay(update, context):
    global TIME_DELAY
    try:
        sec = float(context.args[0])
        if 0.5 <= sec <= 60:
            TIME_DELAY = sec
            await update.message.reply_text(f"⏱ Time NC Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0.5 - 60")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}timedelay <sec>")


@only_sudo
async def flowerdelay(update, context):
    global FLOWER_DELAY
    try:
        sec = float(context.args[0])
        if 0.5 <= sec <= 60:
            FLOWER_DELAY = sec
            await update.message.reply_text(f"⏱ Flower NC Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0.5 - 60")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}flowerdelay <sec>")


@only_sudo
async def animaldelay(update, context):
    global ANIMAL_DELAY
    try:
        sec = float(context.args[0])
        if 0.5 <= sec <= 60:
            ANIMAL_DELAY = sec
            await update.message.reply_text(f"⏱ Animal NC Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0.5 - 60")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}animaldelay <sec>")


@only_sudo
async def heartdelay(update, context):
    global HEART_DELAY
    try:
        sec = float(context.args[0])
        if 0.5 <= sec <= 60:
            HEART_DELAY = sec
            await update.message.reply_text(f"⏱ Heart NC Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0.5 - 60")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}heartdelay <sec>")


@only_sudo
async def ncspamdelay(update, context):
    global NCSPAM_DELAY
    try:
        sec = float(context.args[0])
        if 0.1 <= sec <= 60:
            NCSPAM_DELAY = sec
            await update.message.reply_text(f"⏱ NC-Spam Combo Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0.1 - 60")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}ncspamdelay <sec>")


@only_sudo
async def fruitdelay(update, context):
    global FRUIT_DELAY
    try:
        sec = float(context.args[0])
        if 0.5 <= sec <= 60:
            FRUIT_DELAY = sec
            await update.message.reply_text(f"⏱ Fruit NC Delay set: {sec}s")
        else:
            await update.message.reply_text("⚠️ Range: 0.5 - 60")
    except Exception:
        await update.message.reply_text(f"⚠️ Usage: {PREFIX}fruitdelay <sec>")


async def menu(update, context):
    p = PREFIX
    b = 𝘼𝘽𝙐𝙎𝙄𝙑𝙀
    text = f"""
✦ ─── {b} ─── ✦

  🛠️ ＩＮＴＥＬＬＩＧＥＮＣＥ
  ▸ {p}addbot  {p}delbot  {p}listbots

  🤍 ＮＣ ＥＮＧＩＮＥ
  ▸ {p}sequentialnc / {p}dsequentialnc
  ▸ {p}nc / {p}dnc · {p}ncemo / {p}dncemo
  ▸ {p}kengnc / {p}dkengnc · {p}{b}nc / {p}d{b}nc
  ▸ {p}spmnc / {p}dspmnc · {p}delaync

  📸 ＭＥＤＩＡ ＆ ＳＴＩＣＫＥＲＳ
  ▸ {p}tts · {p}stickerspm / {p}dstickerspm · {p}gifspm / {p}dgifspm
  ▸ {p}mediaspm / {p}dmediaspm · {p}voicespm / {p}dvoicespm
  ▸ {p}pfp / {p}dpfp / {p}gpfp · {p}save / {p}del / {p}gsave
  ▸ {p}delaypfp · {p}delallmedia

  💦 ＳＬＩＤＥ ＆ ＳＰＡＭ
  ▸ {p}forwardspm / {p}dforwardspm · {p}targetslide / {p}dtargetslide
  ▸ {p}slidespam / {p}dslidespam · {p}spm / {p}dspm
  ▸ {p}rspm / {p}drspm · {p}dallspm
  ▸ {p}delaygcspm · {p}delayrspm

  🔥 ＲＥＰＬＹ ＆ ＲＥＡＣＴ
  ▸ {p}reply{b} / {p}dreply{b}
  ▸ {p}react / {p}dreact · {p}swipe / {p}dswipe

  🤫 ＭＵＴＥ ＆ ＡＤＭＩＮ
  ▸ {p}mute / {p}unmute · {p}mutelist / {p}listsudo
  ▸ {p}promoteall / {p}promoteallbots · {p}addsudo / {p}delsudo

  ⚙️ ＳＹＳＴＥＭ ＣＯＮＴＲＯＬ
  ▸ {p}startpfp · {p}activebots · {p}missingbots
  ▸ {p}status · {p}uptime · {p}ping · {p}on
  ▸ {p}o · {p}leave · {p}dall

✦ ─── {b} ─── ✦
"""
    await update.message.reply_text(text)


HANDLERS = [
    # Intelligence
    ("addbot",         addbot_cmd),
    ("delbot",         delbot_cmd),
    ("listbots",       listbots_cmd),
    # NC
    ("baapnc",         baapnc),
    ("dbaapnc",        dbaapnc),
    ("dakshnc",        dakshnc),
    ("ddakshnc",       ddakshnc),
    ("anc",            anc),
    ("danc",           danc),
    ("sequentialnc",   sequentialnc_cmd),
    ("dsequentialnc",  dsequentialnc_cmd),
    ("nc",             nc_cmd),
    ("dnc",            dnc_cmd),
    ("ncemo",          ncemo_cmd),
    ("dncemo",         dncemo_cmd),
    ("kengnc",         kengnc_cmd),
    ("dkengnc",        dkengnc_cmd),
    ("#𝘼𝘽𝙐𝙎𝙄𝙑Enc",      brandnc_cmd),
    ("d#𝘼𝘽𝙐𝙎𝙄𝙑Enc",     dbrandnc_cmd),
    ("abusivenc",      brandnc_cmd),
    ("dabusivenc",     dbrandnc_cmd),
    ("spmnc",          spmnc_cmd),
    ("dspmnc",         dspmnc_cmd),
    ("delaync",        delaync_cmd),
    ("timenc",         timenc),
    ("dtimenc",        dtimenc),
    ("flowernc",       flowernc),
    ("dflowernc",      dflowernc),
    ("animalnc",       animalnc),
    ("danimalnc",      danimalnc),
    ("heartnc",        heartnc),
    ("dheartnc",       dheartnc),
    ("fruitnc",        fruitnc),
    ("dfruitnc",       dfruitnc),
    ("ncspam",         ncspam),
    ("dncspam",        dncspam),
    # Media & Stickers
    ("tts",            tts_cmd),
    ("stickerspm",     stickerspm_cmd),
    ("dstickerspm",    dstickerspm_cmd),
    ("gifspm",         gifspm_cmd),
    ("dgifspm",        dgifspm_cmd),
    ("mediaspm",       mediaspm_cmd),
    ("dmediaspm",      dmediaspm_cmd),
    ("voicespm",       voicespm_cmd),
    ("dvoicespm",      dvoicespm_cmd),
    ("pfp",            changepfp),
    ("changepfp",      changepfp),
    ("dpfp",           dpfp),
    ("gpfp",           gpfp_cmd),
    ("save",           save_cmd),
    ("del",            del_cmd),
    ("gsave",          gsave_cmd),
    ("delaypfp",       delaypfp_cmd),
    ("delallmedia",    delallmedia_cmd),
    # Slide & Spam
    ("forwardspm",     forwardspm_cmd),
    ("dforwardspm",    dforwardspm_cmd),
    ("targetslide",    targetslide_cmd),
    ("dtargetslide",   dtargetslide_cmd),
    ("slidespam",      slidespam_cmd),
    ("dslidespam",     dslidespam_cmd),
    ("spm",            spm_cmd),
    ("dspm",           dspm_cmd),
    ("rspm",           rspm_cmd),
    ("drspm",          drspm_cmd),
    ("spam",           spam),
    ("unspam",         unspam),
    ("dallspm",        dallspm_cmd),
    ("delaygcspm",     delaygcspm_cmd),
    ("delayrspm",      delayrspm_cmd),
    # Reply & React
    ("reply#𝘼𝘽𝙐𝙎𝙄𝙑𝙀",    replybrand_cmd),
    ("dreply#𝘼𝘽𝙐𝙎𝙄𝙑𝙀",   dreplybrand_cmd),
    ("replyabusive",   replybrand_cmd),
    ("dreplyabusive",  dreplybrand_cmd),
    ("replydaksh",     replydaksh),
    ("dreply",         dreply),
    ("react",          react_cmd),
    ("dreact",         dreact_cmd),
    ("swipe",          swipe_cmd),
    ("dswipe",         dswipe_cmd),
    # Mute & Admin
    ("mute",           mute_cmd),
    ("unmute",         unmute_cmd),
    ("mutelist",       mutelist_cmd),
    ("promoteall",     promoteall_cmd),
    ("promoteallbots", promoteallbots_cmd),
    ("addsudo",        addsudo),
    ("delsudo",        delsudo_cmd),
    ("listsudo",       listsudo),
    # System Control
    ("startpfp",       startpfp_cmd),
    ("activebots",     activebots_cmd),
    ("missingbots",    missingbots_cmd),
    ("status",         status),
    ("uptime",         uptime_cmd),
    ("ping",           ping),
    ("on",             on_cmd),
    ("o",              optimize_cmd),
    ("leave",          leave_cmd),
    ("dall",           stopall),
    ("stopall",        stopall),
    ("autodel",        autodel),
    ("dautodel",       dautodel),
    ("deldelay",       deldelay),
    ("delay",          delay),
    ("ncspamdelay",    ncspamdelay),
    ("timedelay",      timedelay),
    ("flowerdelay",    flowerdelay),
    ("animaldelay",    animaldelay),
    ("heartdelay",     heartdelay),
    ("fruitdelay",     fruitdelay),
    ("ready",          ready),
    ("myid",           myid),
    ("refresh",        refresh),
    ("menu",           menu),
    ("prefix",         setprefix),
]


async def run_bot(token):
    bot_app = (
        Application.builder()
        .token(token)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .build()
    )

    current_task = asyncio.current_task()
    ACTIVE_BOT_APPS[token] = {
        "app": bot_app,
        "task": current_task,
        "username": None,
        "id": None,
    }

    async def dispatch(update, context):
        try:
            if not update.message:
                return
            user = update.effective_user
            chat_id = update.effective_chat.id
            bot_id = context.bot.id

            if (bot_id, chat_id) in autodel_chats:
                if user and user.is_bot and user.id != bot_id:
                    async def delayed_del(msg, d):
                        if d > 0:
                            await asyncio.sleep(d)
                        try:
                            await msg.delete()
                        except Exception:
                            pass
                    asyncio.create_task(delayed_del(update.message, DEL_DELAY))
                    return

            text = (update.message.text or "").strip()
            if not text.startswith(PREFIX):
                return
            text_no_prefix = text[len(PREFIX):]
            parts_no_prefix = text_no_prefix.split()
            if not parts_no_prefix:
                return
            cmd_part = parts_no_prefix[0].lower()
            for cmd, func in HANDLERS:
                if cmd.lower() == cmd_part:
                    parts = text.strip().split()
                    context.args = parts[1:] if len(parts) > 1 else []
                    return await func(update, context)
        except Exception as e:
            print(f"DISPATCH ERROR: {e}")

    async def error_handler(update, context):
        print(f"BOT ERROR: {context.error}")

    bot_app.add_handler(MessageHandler(filters.TEXT, dispatch))
    bot_app.add_error_handler(error_handler)

    await bot_app.initialize()
    await bot_app.start()

    me = await bot_app.bot.get_me()
    ACTIVE_BOT_APPS[token]["username"] = me.username
    ACTIVE_BOT_APPS[token]["id"] = me.id
    if me.username and me.username not in BOT_USERNAMES:
        BOT_USERNAMES.append(me.username)

    print(f"✅ Bot Started: @{me.username} ({token[:10]}...)")

    await bot_app.updater.start_polling(
        drop_pending_updates=True,
        allowed_updates=["message"],
        poll_interval=1.0,
        timeout=15,
    )

    try:
        while True:
            await asyncio.sleep(3600)
    except asyncio.CancelledError:
        pass
    finally:
        try:
            await bot_app.updater.stop()
            await bot_app.stop()
            await bot_app.shutdown()
        except Exception:
            pass
        ACTIVE_BOT_APPS.pop(token, None)


async def main():
    for tok in BOT_TOKENS:
        if tok not in BOT_ORDER:
            BOT_ORDER.append(tok)

    while True:
        try:
            tasks = [asyncio.create_task(run_bot(token)) for token in BOT_TOKENS]
            if SELF_URL:
                tasks.append(asyncio.create_task(self_ping_loop()))
            if tasks:
                await asyncio.gather(*tasks)
            else:
                await asyncio.sleep(10)
        except Exception as e:
            print(f"❌ CRASH DETECTED: {e}")
            print("🔄 Restarting in 3 seconds...")
            await asyncio.sleep(3)


def run_web():
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 10000))
    )


Thread(target=run_web, daemon=True).start()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("👋 Bot stopped by user")
    except Exception as e:
        print(f"FATAL: {e}")
