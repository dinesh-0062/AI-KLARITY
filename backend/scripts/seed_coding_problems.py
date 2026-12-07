"""Idempotently seed the built-in coding practice bank."""
from app.db.session import SessionLocal
from app.services.coding_bank import ensure_seeded


def main():
    with SessionLocal() as db:
        ensure_seeded(db)
    print("Coding problem bank is seeded.")


if __name__ == "__main__":
    main()
