"""Explicit, backed-up, idempotent sanitization of retained legacy text."""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import inspect, select

from .redaction import scrub
from .runtime import runtime_guard
from .storage import ReviewEvent, Scan, ScanDocument, Session, StudioJob, engine, init_db, write_session


def sanitize_database(backup_path):
    backup_path = Path(backup_path).resolve()
    with runtime_guard(engine):
        # A logical backup intentionally includes original text. Keep it private;
        # its existence and checksum are recorded without printing any content.
        with Session() as db:
            backup = {
                "format": "invaria-logical-backup-v1", "created_at": datetime.now(timezone.utc).isoformat(),
                "tables": {
                    model.__tablename__: [
                        {col.name: getattr(row, col.name) for col in model.__table__.columns}
                        for row in db.scalars(select(model))
                    ] for model in (Scan, ScanDocument, ReviewEvent, StudioJob) if inspect(engine).has_table(model.__tablename__)
                },
            }
        backup_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        encoded = json.dumps(backup, default=lambda value: value.isoformat(), ensure_ascii=True).encode()
        with open(backup_path, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)) as output:
            output.write(encoded)
            output.flush()
            os.fsync(output.fileno())
        init_db(recover=False)
        changed = 0
        with write_session() as db:
            for model, fields in ((Scan, ("payload",)), (ReviewEvent, ("payload",)), (StudioJob, ("payload",)),
                                  (ScanDocument, ("content", "headings", "excerpt", "error", "name"))):
                for row in db.scalars(select(model).with_for_update()):
                    for field in fields:
                        old = getattr(row, field)
                        new = scrub(old)
                        if old != new:
                            setattr(row, field, new)
                            changed += 1
        audit = {"sanitization_version": 1, "backup": str(backup_path),
                 "backup_sha256": hashlib.sha256(encoded).hexdigest(), "changed_fields": changed,
                 "completed_at": datetime.now(timezone.utc).isoformat()}
        backup_path.with_suffix(backup_path.suffix + ".audit.json").write_text(json.dumps(audit, indent=2))
        return audit
