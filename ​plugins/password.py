from pyrogram import Client, filters
from pyrogram.handlers import MessageHandler, CallbackQueryHandler
from pyrogram.types import Message, CallbackQuery
from utils.texts import Texts
from utils.validators import (
    check_nominee_match,
    validate_number_password,
    validate_letter_password,
)
from plugins.start import lockout_filter


async def password_command(client: Client, message: Message):
    if not message.from_user:
        return

    user_id = message.from_user.id
    users_db = client.users_db
    user = await users_db.get_user(user_id)

    if not user.get("password"):
        await message.reply_text(Texts.NO_PASSWORD_FOR_CMD_MSG)
        return

    await users_db.set_state(user_id, None)
    await message.reply_text(
        Texts.CHANGE_PASS_MENU_MSG,
        reply_markup=Texts.change_password_keyboard(),
    )


async def handle_change_pass_button(client: Client, query: CallbackQuery):
    if not query.from_user:
        return

    user_id = query.from_user.id
    users_db = client.users_db
    user = await users_db.get_user(user_id)

    if not user.get("password"):
        await query.answer("ആദ്യം ലോക്കർ പാസ്‌വേർഡ് സെറ്റ് ചെയ്യുക.", show_alert=True)
        return

    await users_db.reset_nominee_attempts(user_id)
    await users_db.set_state(user_id, "awaiting_verify_nominee")
    await query.message.edit_text(Texts.VERIFY_NOMINEE_MSG)
    await query.answer()


async def handle_new_pass_type_button(client: Client, query: CallbackQuery):
    if not query.from_user or not query.data:
        return

    user_id = query.from_user.id
    users_db = client.users_db

    if query.data == "newpass_num":
        await users_db.set_state(user_id, "awaiting_new_num_pass")
        await query.message.edit_text(Texts.ASK_NUMBER_PASS_MSG)
        await query.answer()
    elif query.data == "newpass_let":
        await users_db.set_state(user_id, "awaiting_new_let_pass")
        await query.message.edit_text(Texts.ASK_LETTER_PASS_MSG)
        await query.answer()


async def handle_password_recovery_messages(client: Client, message: Message):
    if not message.from_user or not message.text:
        return

    user_id = message.from_user.id
    users_db = client.users_db
    user = await users_db.get_user(user_id)
    state = user.get("state")

    if state == "awaiting_verify_nominee":
        saved_nominee = user.get("nominee_name") or ""
        if check_nominee_match(message.text, saved_nominee):
            await users_db.reset_nominee_attempts(user_id)
            await users_db.set_state(user_id, "choosing_new_pass_type")
            await message.reply_text(
                "✅ <b>നോമിനി പേര് ശരിയാണ്!</b>\n\nഇനി പുതിയ പാസ്‌വേർഡ് ഏത് രീതിയിലാണെന്ന് തിരഞ്ഞെടുക്കുക:",
                reply_markup=Texts.pass_type_keyboard(prefix="newpass"),
            )
            return

        attempts_used, locked = await users_db.record_failed_nominee_attempt(user_id)
        if locked:
            # Silent freeze/lockout: do not reply or send further prompts once locked out
            return

        await message.reply_text(
            "❌ <b>നോമിനി പേര് ശരിയല്ല!</b> നിങ്ങൾക്ക് <b>ഇനി ഒരു അവസരം കൂടിയുണ്ട് (Last Chance)</b>. "
            "നോമിനിയുടെ പേര് ശ്രദ്ധിച്ച് ടൈപ്പ് ചെയ്ത് അയക്കുക:"
        )
        return

    if state == "awaiting_new_num_pass":
        ok, result = validate_number_password(message.text)
        if not ok:
            await message.reply_text(result)
            return

        await users_db.set_password(user_id, result, "number", clear_state=True)
        await message.reply_text("✅ <b>പുതിയ നമ്പർ പാസ്‌വേർഡ് വിജയകരമായി മാറ്റി!</b>")
        return

    if state == "awaiting_new_let_pass":
        ok, result = validate_letter_password(message.text)
        if not ok:
            await message.reply_text(result)
            return

        await users_db.set_password(user_id, result, "letter", clear_state=True)
        await message.reply_text("✅ <b>പുതിയ ലെറ്റർ പാസ്‌വേർഡ് വിജയകരമായി മാറ്റി!</b>")
        return


def register_password_handlers(app: Client):
    app.add_handler(
        MessageHandler(
            password_command,
            filters.command("password") & filters.private & lockout_filter,
        ),
        group=0,
    )
    app.add_handler(
        CallbackQueryHandler(
            handle_change_pass_button,
            filters.regex(r"^change_pass_start$") & lockout_filter,
        ),
        group=0,
    )
    app.add_handler(
        CallbackQueryHandler(
            handle_new_pass_type_button,
            filters.regex(r"^newpass_(num|let)$") & lockout_filter,
        ),
        group=0,
    )
    app.add_handler(
        MessageHandler(
            handle_password_recovery_messages,
            filters.private
            & filters.text
            & ~filters.command(["start", "password"])
            & lockout_filter,
        ),
        group=1,
    )

