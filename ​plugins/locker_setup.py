from pyrogram import Client, filters
from pyrogram.handlers import MessageHandler, CallbackQueryHandler
from pyrogram.types import Message, CallbackQuery
from config import Config
from utils.texts import Texts
from utils.validators import (
    validate_number_password,
    validate_letter_password,
    validate_nominee_name,
)
from plugins.start import lockout_filter


async def _store_in_storage_channel(client: Client, message: Message) -> dict | None:
    """
    Extract item payload. For media/documents, copy/forward to private storage channel
    so we only save lightweight references in MongoDB.
    """
    if message.text and not message.text.startswith("/"):
        return {
            "item_type": "text",
            "text_content": message.text,
            "storage_chat_id": None,
            "storage_msg_id": None,
            "caption": None,
        }

    if message.photo:
        item_type = "photo"
    elif message.document:
        item_type = "document"
    elif message.video:
        item_type = "video"
    elif message.audio:
        item_type = "audio"
    else:
        return None

    if Config.STORAGE_CHANNEL_ID:
        copied = await message.copy(Config.STORAGE_CHANNEL_ID)
        return {
            "item_type": item_type,
            "text_content": None,
            "storage_chat_id": Config.STORAGE_CHANNEL_ID,
            "storage_msg_id": copied.id,
            "caption": message.caption,
        }

    # Fallback if STORAGE_CHANNEL_ID is not configured yet
    return {
        "item_type": item_type,
        "text_content": None,
        "storage_chat_id": message.chat.id,
        "storage_msg_id": message.id,
        "caption": message.caption,
    }


async def handle_setup_state_messages(client: Client, message: Message):
    """
    Handle messages while user is setting up password or nominee name.
    """
    if not message.from_user or not message.text:
        return

    user_id = message.from_user.id
    users_db = client.users_db
    items_db = client.items_db
    user = await users_db.get_user(user_id)
    state = user.get("state")

    if state == "awaiting_num_pass":
        ok, result = validate_number_password(message.text)
        if not ok:
            await message.reply_text(result)
            return

        await users_db.set_password(user_id, result, "number", clear_state=False)
        await users_db.set_state(user_id, "awaiting_nominee", pending_item=user.get("pending_item"))
        await message.reply_text(Texts.ASK_NOMINEE_MSG)
        return

    if state == "awaiting_let_pass":
        ok, result = validate_letter_password(message.text)
        if not ok:
            await message.reply_text(result)
            return

        await users_db.set_password(user_id, result, "letter", clear_state=False)
        await users_db.set_state(user_id, "awaiting_nominee", pending_item=user.get("pending_item"))
        await message.reply_text(Texts.ASK_NOMINEE_MSG)
        return

    if state == "awaiting_nominee":
        ok, nominee = validate_nominee_name(message.text)
        if not ok:
            await message.reply_text(nominee)
            return

        pending_item = user.get("pending_item")
        if pending_item:
            await items_db.add_item(user_id, pending_item)

        await users_db.set_nominee(user_id, nominee)
        await message.reply_text(Texts.LOCKER_READY_MSG)
        return


async def handle_pass_type_callback(client: Client, query: CallbackQuery):
    if not query.from_user or not query.data:
        return

    user_id = query.from_user.id
    users_db = client.users_db
    user = await users_db.get_user(user_id)

    if query.data == "setpass_num":
        await users_db.set_state(user_id, "awaiting_num_pass", pending_item=user.get("pending_item"))
        await query.message.edit_text(Texts.ASK_NUMBER_PASS_MSG)
        await query.answer()
    elif query.data == "setpass_let":
        await users_db.set_state(user_id, "awaiting_let_pass", pending_item=user.get("pending_item"))
        await query.message.edit_text(Texts.ASK_LETTER_PASS_MSG)
        await query.answer()


async def handle_first_item_for_setup(client: Client, message: Message):
    """
    When a user without a password yet sends their first photo/file/text,
    store it as pending and ask them to pick Number or Letter password via buttons.
    """
    if not message.from_user:
        return

    user_id = message.from_user.id
    users_db = client.users_db
    user = await users_db.get_user(user_id)

    # Only trigger initial setup when no password has been set yet and not in another flow
    if user.get("password") or user.get("state"):
        return

    payload = await _store_in_storage_channel(client, message)
    if not payload:
        return

    await users_db.set_state(user_id, "choosing_pass_type", pending_item=payload)
    await message.reply_text(
        Texts.CHOOSE_PASS_TYPE_MSG,
        reply_markup=Texts.pass_type_keyboard(prefix="setpass"),
    )


def register_locker_setup_handlers(app: Client):
    app.add_handler(
        CallbackQueryHandler(
            handle_pass_type_callback,
            filters.regex(r"^setpass_(num|let)$") & lockout_filter,
        ),
        group=0,
    )
    app.add_handler(
        MessageHandler(
            handle_setup_state_messages,
            filters.private
            & filters.text
            & ~filters.command(["start", "password"])
            & lockout_filter,
        ),
        group=1,
    )
    app.add_handler(
        MessageHandler(
            handle_first_item_for_setup,
            filters.private
            & ~filters.command(["start", "password"])
            & lockout_filter,
        ),
        group=3,
    )

