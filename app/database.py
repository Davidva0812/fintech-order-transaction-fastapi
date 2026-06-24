import os
import aiosqlite
from fastapi import FastAPI
from contextlib import asynccontextmanager

DB_FILE = "local_fintech.db"

async def init_db():
    # Ha még nem létezik az adatbázis fájl, létrehozzuk és lefuttatjuk a sémát
    if not os.path.exists(DB_FILE):
        async with aiosqlite.connect(DB_FILE) as db:
            # Beolvassuk és lefuttatjuk a sémát
            with open("database/schema.sql", "r", encoding="utf-8") as f:
                await db.executescript(f.read())
            # Beolvassuk és lefuttatjuk a tesztadatokat
            with open("database/seed.sql", "r", encoding="utf-8") as f:
                await db.executescript(f.read())
            await db.commit()
        print("💡 SQLite adatbázis sikeresen létrehozva és inicializálva!")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Induláskor ellenőrizzük/létrehozzuk az SQLite fájlt
    await init_db()
    yield
    # Leálláskor nincs teendő, az SQLite automatikusan lezárja a kapcsolatokat