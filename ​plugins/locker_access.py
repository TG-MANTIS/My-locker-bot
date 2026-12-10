from pyrogram import Client, filters
from pyrogram.handlers import MessageHandler
from pyrogram.types import Message
from utils.texts import Texts
from plugins.start import lockout_filter
from plugins.locker_setup import _store_in_storage_channel


async def _send_locker_items(client: Client, chat_id: int, user_id: int):
    items_db = client.items_db
    items = await items_db.get_user_items(user_id)

    if not items:
        await client.send_message(chat_id, "📭 നിങ്ങളുടെ ലോക്കറിൽ നിലവിൽ സാധനങ്ങളൊന്നുമില്ല.")
        return

    await client.send_message(
        chat_id,
        f"🔓 <b>ലോക്കർ തുറന്നു!</b> ആകെ <b>{len(items)}</b> ഐറ്റംസ് ലഭ്യമാണ്:",
    )

    for item in items:
        item_type = item.get("item_type")
        if item_type == "text":
            await client.send_message(
                chat_id,
                f"📝 <b>സേവ് ചെയ്ത നോട്ട്:</b>\n\n{item.get('text_content', '')}",
            )
        else:
            src_chat = item.get("storage_chat_id")
            src_msg = item.get("storage_msg_id")
            if src_chat and src_msg:
                await client.copy_message(
                    chat_id=chat_id,
                    from_chat_id=src_chat,
                    message_id=src_msg,
                    caption=item.get("caption"),
                )


async def handle_unlock_or_wrong_password(client: Client, message: Message):
    """
    When a user with an active password sends text, check if it matches their locker password.
    If it matches, unlock and return stored items; otherwise notify wrong password.
    """
    if not message.from_user or not message.text:
        return

    user_id = message.from_user.id
    users_db = client.users_db
    user = await users_db.get_user(user_id)

    # Ignore if user has no password yet or is in another active flow
    saved_pass = user.get("password")
    if not saved_pass or user.get("state"):
        return

    entered = message.text.strip()
    pass_type = user.get("password_type")

    is_match = False
    if pass_type == "number":
        is_match = entered == saved_pass
    else:
        # Letter/name password comparison
        is_match = entered == saved_pass

    if is_match:
        await _send_locker_items(client, message.chat.id, user_id)
    else:
        await message.reply_text(Texts.WRONG_PASSWORD_MSG)


async def handle_add_item_to_locker(client: Client, message: Message):
    """
    When a user with an active password sends a photo, file, document, video, audio, etc.,
    store it in the same locker without asking for a new password.
    """
    if not message.from_user:
        return

    user_id = message.from_user.id
    users_db = client.users_db
    items_db = client.items_db
    user = await users_db.get_user(user_id)

    if not user.get("password") or user.get("state"):
        return

    payload = await _store_in_storage_channel(client, message)
    if not payload:
        return

    await items_db.add_item(user_id, payload)
    await message.reply_text(Texts.ITEM_SAVED_MSG)


def register_locker_access_handlers(app: Client):
    app.add_handler(
        MessageHandler(
            handle_unlock_or_wrong_password,
            filters.private
            & filters.text
            & ~filters.command(["start", "password"])
            & lockout_filter,
        ),
        group=2,
    )
    app.add_handler(
        MessageHandler(
            handle_add_item_to_locker,
            filters.private
            & ~filters.text
            & ~filters.command(["start", "password"])
            & lockout_filter,
        ),
        group=3,
    )

