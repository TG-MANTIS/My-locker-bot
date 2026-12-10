from pyrogram import Client, filters
from pyrogram.handlers import MessageHandler, CallbackQueryHandler
from pyrogram.types import Message, CallbackQuery
from utils.texts import Texts


async def not_locked_out(_, client: Client, update) -> bool:
    """
    Allow updates only when the user is NOT currently under nominee lockout.
    When locked out, this filter returns False so the bot stays completely silent/freezed.
    """
    users_db = getattr(client, "users_db", None)
    if not users_db:
        return True

    user = getattr(update, "from_user", None)
    if not user:
        return True

    locked = await users_db.is_locked_out(user.id)
    return not locked


lockout_filter = filters.create(not_locked_out)


async def start_command(client: Client, message: Message):
    if not message.from_user:
        return

    users_db = client.users_db
    await users_db.get_user(message.from_user.id)
    await users_db.set_state(message.from_user.id, None)

    await message.reply_text(Texts.START_MSG, parse_mode=None) if False else await message.reply_text(
        Texts.START_MSG
    )


def register_start_handlers(app: Client):
    app.add_handler(MessageHandler(start_command, filters.command("start") & filters.private & lockout_filter), group=-1)
    # Catch-all silent guard when locked out so no other message/callback handlers react
    app.add_handler(
        MessageHandler(lambda c, m: None, filters.private & ~lockout_filter),
        group=-2,
    )
    app.add_handler(
        CallbackQueryHandler(lambda c, q: None, ~lockout_filter),
        group=-2,
    )

