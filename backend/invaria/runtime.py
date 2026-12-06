"""Exclusive ownership of local scan execution and startup recovery."""

import os
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from sqlalchemy import text


@contextmanager
def runtime_guard(engine):
    if engine.dialect.name == "postgresql":
        with engine.connect() as connection:
            acquired = connection.execute(text("SELECT pg_try_advisory_lock(1229870657)")).scalar()
            connection.rollback()
            if not acquired:
                raise RuntimeError("Another Invaria runner owns this database. Stop it before starting another.")
            try:
                yield
            finally:
                connection.execute(text("SELECT pg_advisory_unlock(1229870657)"))
                connection.commit()
    elif engine.dialect.name == "sqlite":
        database = engine.url.database
        if not database or database == ":memory:":
            yield
            return
        lock_path = Path(str(Path(database).resolve()) + ".invaria.lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open("a+b") as lock:
            lock.seek(0)
            lock.write(b"1")
            lock.flush()
            lock.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise RuntimeError("Another Invaria runner owns this database. Stop it before starting another.") from exc
            try:
                yield
            finally:
                lock.seek(0)
                if os.name == "nt":
                    msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(lock, fcntl.LOCK_UN)
    else:
        raise RuntimeError("Unsupported database runtime lock.")


def cleanup_orphans(data_dir, active_ids):
    import shutil

    for name in ("snapshots", "uploads"):
        owned = data_dir / name
        root = owned.resolve()
        if owned.is_symlink() or not root.is_relative_to(data_dir.resolve()) or not root.is_dir():
            continue
        for entry in root.iterdir():
            try:
                if str(UUID(entry.name)) != entry.name or entry.name in active_ids:
                    continue
            except ValueError:
                continue
            if entry.is_dir() and not entry.is_symlink() and entry.resolve().is_relative_to(root):
                shutil.rmtree(entry)
