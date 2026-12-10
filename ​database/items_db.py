import time
from motor.motor_asyncio import AsyncIOMotorClient


class ItemsDB:
    def __init__(self, uri: str, db_name: str):
        self.client = AsyncIOMotorClient(uri)
        self.db = self.client[db_name]
        self.col = self.db["locker_items"]

    async def add_item(self, user_id: int, item_data: dict):
        doc = {
            "user_id": user_id,
            "item_type": item_data.get("item_type"),       # "photo" | "document" | "video" | "audio" | "text"
            "text_content": item_data.get("text_content"),
            "storage_chat_id": item_data.get("storage_chat_id"),
            "storage_msg_id": item_data.get("storage_msg_id"),
            "caption": item_data.get("caption"),
            "created_at": time.time(),
        }
        await self.col.insert_one(doc)

    async def get_user_items(self, user_id: int) -> list[dict]:
        cursor = self.col.find({"user_id": user_id}).sort("created_at", 1)
        return await cursor.to_list(length=None)

