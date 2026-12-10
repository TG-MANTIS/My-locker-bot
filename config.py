import os


class Config:
    # Telegram API & Bot Credentials (Set these in Koyeb Environment Variables)
    API_ID = int(os.environ.get("API_ID", "0"))
    API_HASH = os.environ.get("API_HASH", "")
    BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

    # MongoDB Atlas Connection String
    MONGO_DB_URI = os.environ.get("MONGO_DB_URI", "")
    DB_NAME = os.environ.get("DB_NAME", "safe_locker_bot")

    # Private Storage Channel ID (e.g., -1001234567890) where media/files are stored
    STORAGE_CHANNEL_ID = int(os.environ.get("STORAGE_CHANNEL_ID", "0"))

    # Password & Nominee Security Rules
    NUMBER_PIN_LENGTH = 4          # Exact 4 digits for numeric password
    LETTER_PASS_MAX_LENGTH = 8     # Max 8 characters for letter/name password
    MAX_NOMINEE_ATTEMPTS = 2       # 2 chances to enter correct nominee name
    LOCKOUT_SECONDS = int(os.environ.get("LOCKOUT_SECONDS", "300"))  # Default: 5 minutes (300s)

    # Optional HTTP Health Check Port for Koyeb Web Service
    PORT = int(os.environ.get("PORT", "8080"))

