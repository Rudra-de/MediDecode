from functools import cache
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorGridFSBucket
from .core.config import settings

client = AsyncIOMotorClient(settings.mongodb_url, serverSelectionTimeoutMS=5000)
db = client[settings.database_name]

@cache
def get_files():
    # Motor needs a running event loop when constructing the bucket.
    return AsyncIOMotorGridFSBucket(db, bucket_name="report_files")

async def ensure_indexes():
    await db.users.create_index("email", unique=True)
    await db.lab_reports.create_index([("user_id", 1), ("created_at", -1)])
    await db.test_results.create_index([("user_id", 1), ("report_id", 1)])
    await db.ai_explanations.create_index([("user_id", 1), ("report_id", 1)])
    await db.user_sessions.create_index("expires_at", expireAfterSeconds=0)
    await db.user_sessions.create_index("token_hash", unique=True)
    await db.audit_logs.create_index([("user_id", 1), ("created_at", -1)])
    await db.captcha_challenges.create_index("expires_at", expireAfterSeconds=0)
