"""Reset a MediDecode account password in the configured local MongoDB."""

import asyncio
from getpass import getpass

from app.database import client, db
from app.security import hash_password


async def main():
    try:
        email = input("Account email: ").strip().lower()
        if not email:
            print("Email is required.")
            return

        user = await db.users.find_one({"email": email}, {"_id": 1})
        if not user:
            print("No account with that email exists in the database configured for this backend.")
            return

        password = getpass("New password (10 to 128 characters): ")
        confirmation = getpass("Confirm new password: ")
        if not 10 <= len(password) <= 128:
            print("Password must be between 10 and 128 characters.")
            return
        if password != confirmation:
            print("Passwords did not match; no changes were made.")
            return

        await db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": hash_password(password)}})
        await db.user_sessions.delete_many({"user_id": user["_id"]})
        print("Password updated. Sign in with the new password.")
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())
