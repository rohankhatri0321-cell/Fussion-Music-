
import os
import asyncio
import logging

from pyrogram import Client, filters
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream
from yt_dlp import YoutubeDL

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("FusionMusic")

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
SESSION_STRING = os.environ["SESSION_STRING"]

# Bot receives commands
bot = Client(
    "FusionMusicBot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)

# User account joins voice chats
user = Client(
    "FusionMusicUser",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING
)

calls = PyTgCalls(user)


def get_stream(query):
    options = {
        "format": "bestaudio/best",
        "quiet": True,
        "no_warnings": True,
        "default_search": "ytsearch",
        "noplaylist": True,
    }

    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(query, download=False)

        if "entries" in info:
            info = next(iter(info["entries"]), None)

        if not info:
            raise ValueError("No music found.")

        return info["url"], info.get("title", "Unknown")


@bot.on_message(filters.command("start"))
async def start(_, message):
    await message.reply_text(
        "🎵 **Fusion Music Bot is online!**\n\n"
        "/play song name\n"
        "/pause\n"
        "/resume\n"
        "/stop"
    )


@bot.on_message(filters.command("play"))
async def play(_, message):
    if len(message.command) < 2:
        return await message.reply_text("Usage: /play song name")

    status = await message.reply_text("🔎 Searching music...")

    try:
        query = " ".join(message.command[1:])
        stream_url, title = await asyncio.to_thread(get_stream, query)

        await calls.play(
            message.chat.id,
            MediaStream(stream_url)
        )

        await status.edit_text(f"🎵 **Now playing:**\n{title}")

    except Exception as e:
        log.exception("Playback error")
        await status.edit_text(f"❌ Playback failed: {e}")


@bot.on_message(filters.command("pause"))
async def pause(_, message):
    try:
        await calls.pause(message.chat.id)
        await message.reply_text("⏸ Paused.")
    except Exception:
        await message.reply_text("❌ Nothing is playing.")


@bot.on_message(filters.command("resume"))
async def resume(_, message):
    try:
        await calls.resume(message.chat.id)
        await message.reply_text("▶️ Resumed.")
    except Exception:
        await message.reply_text("❌ Nothing is paused.")


@bot.on_message(filters.command("stop"))
async def stop(_, message):
    try:
        await calls.leave_call(message.chat.id)
        await message.reply_text("⏹ Playback stopped.")
    except Exception:
        await message.reply_text("❌ Nothing is playing.")


async def main():
    await bot.start()
    await user.start()
    await calls.start()

    print("Fusion Music Bot started!")

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
