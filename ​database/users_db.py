import time
from motor.motor_asyncio import AsyncIOMotorClient
from config import Config


class UsersDB:
    def __init__(self, uri: str, db_name: str):
        self.client = AsyncIOMotorClient(uri)
        self.db = self.client[db_name]
        self.col = self.db["users"]

    async def get_user(self, user_id: int) -> dict:
        user = await self.col.find_one({"user_id": user_id})
        if not user:
            user = {
                "user_id": user_id,
                "password": None,
                "password_type": None,   # "number" or "letter"
                "nominee_name": None,
                "state": None,           # None | "awaiting_num_pass" | "awaiting_let_pass" | "awaiting_nominee" | "awaiting_verify_nominee" | "awaiting_new_num_pass" | "awaiting_new_let_pass"
                "pending_item": None,    # First item sent before password setup
                "nominee_attempts": 0,
                "locked_until": 0.0,
            }
            await self.col.insert_one(user)
        return user

    async def is_locked_out(self, user_id: int) -> bool:
        user = await self.get_user(user_id)
        locked_until = float(user.get("locked_until", 0.0) or 0.0)
        now = time.time()
        if locked_until > now:
            return True
        if locked_until > 0.0 and locked_until <= now:
            await self.col.update_one(
                {"user_id": user_id},
                {"$set": {"locked_until": 0.0, "nominee_attempts": 0}},
            )
        return False

    async def set_state(self, user_id: int, state: str | None, pending_item: dict | None = None):
        update_data = {"state": state}
        if pending_item is not None:
            update_data["pending_item"] = pending_item
        elif state is None:
            update_data["pending_item"] = None
        await self.col.update_one({"user_id": user_id}, {"$set": update_data})

    async def set_password(self, user_id: int, password: str, password_type: str, clear_state: bool = True):
        update_data = {
            "password": password,
            "password_type": password_type,
        }
        if clear_state:
            update_data["state"] = None
            update_data["pending_item"] = None
        await self.col.update_one({"user_id": user_id}, {"$set": update_data})

    async def set_nominee(self, user_id: int, nominee_name: str):
        await self.col.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "nominee_name": nominee_name,
                    "state": None,
                    "pending_item": None,
                    "nominee_attempts": 0,
                    "locked_until": 0.0,
                }
            },
        )

    async def record_failed_nominee_attempt(self, user_id: int) -> tuple[int, bool]:
        """
        Increment failed nominee attempts.
        Returns (attempts_used, triggered_lockout).
        """
        user = await self.get_user(user_id)
        attempts = int(user.get("nominee_attempts", 0) or 0) + 1

        if attempts >= Config.MAX_NOMINEE_ATTEMPTS:
            locked_until = time.time() + Config.LOCKOUT_SECONDS
            await self.col.update_one(
                {"user_id": user_id},
                {
                    "$set": {
                        "nominee_attempts": attempts,
                        "locked_until": locked_until,
                        "state": None,
                    }
                },
            )
            return attempts, True

        await self.col.update_one(
            {"user_id": user_id},
            {"$set": {"nominee_attempts": attempts}},
        )
        return attempts, False

    async def reset_nominee_attempts(self, user_id: int):
        await self.col.update_one(
            {"user_id": user_id},
            {"$set": {"nominee_attempts": 0, "locked_until": 0.0}},
        )

