import asyncio
import logging
from aiohttp import web
from pyrogram import Client
from pyrogram.enums import ParseMode
from config import Config
from database.users_db import UsersDB
from database.items_db import ItemsDB
from plugins.start import register_start_handlers
from plugins.locker_setup import register_locker_setup_handlers
from plugins.locker_access import register_locker_access_handlers
from plugins.password import register_password_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def start_health_server(port: int) -> web.AppRunner:
    """
    Lightweight HTTP server so Koyeb health checks succeed cleanly.
    """
    app_web = web.Application()

    async def health(_request):
        return web.Response(text="OK - Safe Locker Bot is running")

    app_web.router.add_get("/", health)
    app_web.router.add_get("/health", health)

    runner = web.AppRunner(app_web)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("Health server listening on port %s", port)
    return runner


async def main():
    if not Config.BOT_TOKEN or not Config.API_ID or not Config.API_HASH:
        raise RuntimeError("BOT_TOKEN, API_ID, and API_HASH must be set in environment variables.")
    if not Config.MONGO_DB_URI:
        raise RuntimeError("MONGO_DB_URI must be set in environment variables.")

    bot = Client(
        name="safe_locker_bot",
        api_id=Config.API_ID,
        api_hash=Config.API_HASH,
        bot_token=Config.BOT_TOKEN,
        parse_mode=ParseMode.HTML,
        in_memory=True,
    )

    bot.users_db = UsersDB(Config.MONGO_DB_URI, Config.DB_NAME)
    bot.items_db = ItemsDB(Config.MONGO_DB_URI, Config.DB_NAME)

    register_start_handlers(bot)
    register_locker_setup_handlers(bot)
    register_locker_access_handlers(bot)
    register_password_handlers(bot)

    runner = await start_health_server(Config.PORT)

    await bot.start()
    me = await bot.get_me()
    logger.info("Safe Locker Bot started as @%s (%s)", me.username, me.id)

    try:
        await asyncio.Event().wait()
    finally:
        await bot.stop()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())

