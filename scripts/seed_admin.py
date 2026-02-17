#!/usr/bin/env python3
"""Seed an admin user. Run: python scripts/seed_admin.py [email] [password]"""

import asyncio
import sys
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Add project root to path
sys.path.insert(0, ".")

from app.config import get_settings
from app.core.security import get_password_hash
from app.models.base import Base
from app.models.user import User

settings = get_settings()


async def main():
    email = sys.argv[1] if len(sys.argv) > 1 else "admin@example.com"
    password = sys.argv[2] if len(sys.argv) > 2 else "admin123"
    # Use sync URL for simplicity with asyncpg-style URL
    url = settings.database_url
    engine = create_async_engine(url, echo=False)
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == email))
        existing = result.scalar_one_or_none()
        if existing:
            print(f"User {email} already exists (id={existing.id})")
            return
        user = User(
            id=uuid.uuid4(),
            email=email,
            password_hash=get_password_hash(password),
            full_name="Admin",
            role="admin",
            is_active=True,
        )
        session.add(user)
        await session.commit()
        print(f"Created admin user: {email} (id={user.id})")
        print("Login with the same email and password to get a JWT.")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
