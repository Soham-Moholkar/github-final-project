"""A bounded timeline of comparable findings in saved scans."""

from sqlalchemy import and_, func, or_, select

from .redaction import scrub
from .storage import Scan
from .studio import comparison_matches, target_identity

SCAN_LIMIT = 8
LOOKBACK_LIMIT = 50
CHANGES_LIMIT = 30
STATUSES = ("introduced", "recurring", "persistent", "changed", "no_longer_reported", "unknown")
COMPARISON_FIELDS = ("findings", "analysis_manifest", "rule_coverage", "routes", "warnings", "semgrep")


def comparison_data(scan):
    return {
        **{key: scan.payload[key] for key in COMPARISON_FIELDS if key in scan.payload},
        "id": scan.id, "source": scan.source, "repository": scan.repository,
    }


def saved_versions(db, anchor):
    source, *target = target_identity({"source": anchor.source, "repository": anchor.repository})
    commit = Scan.payload["commit"].as_string()
    if source == "github":
        base = f"https://github.com/{'/'.join(target)}"
        names = [base + suffix for suffix in ("", "/", ".git", ".git/")]
    else:
        names = [f"{target[0]}-{variant}" for variant in ("vulnerable", "fixed", "controls")]
    candidates = db.execute(
        select(Scan.id, Scan.repository, Scan.created_at, commit.label("commit"))
        .where(
            Scan.source == source, Scan.status == "completed",
            func.lower(Scan.repository).in_(names),
            or_(
                Scan.created_at < anchor.created_at,
                and_(Scan.created_at == anchor.created_at, Scan.id <= anchor.id),
            ),
        )
        .order_by(Scan.created_at.desc(), Scan.id.desc())
        .limit(LOOKBACK_LIMIT + 1)
    ).all()

    versions = []
    previous = None
    for row in candidates[:LOOKBACK_LIMIT]:
        version = row.commit if source == "github" else row.repository
        if row.id == anchor.id and not version:
            return [row], False
        if row.id != anchor.id and (not version or version == previous):
            continue
        if len(versions) == SCAN_LIMIT:
            return list(reversed(versions)), True
        versions.append(row)
        previous = version
    return list(reversed(versions)), len(candidates) > LOOKBACK_LIMIT


def finding_history(db, anchor):
    versions, truncated = saved_versions(db, anchor)
    entries = []
    baseline = None
    absent = set()
    for version in versions:
        candidate = comparison_data(db.get(Scan, version.id))
        entry = {
            "scan_id": version.id, "repository": version.repository,
            "commit": version.commit, "created_at": version.created_at.isoformat(),
            "reported": len(candidate.get("findings", [])), "comparison": None,
        }
        if baseline is not None:
            matches, compatible, incomplete = comparison_matches(baseline, candidate)
            counts = dict.fromkeys(STATUSES, 0)
            changes = []
            for key, status, _, left, right in matches:
                if status == "introduced" and key in absent:
                    status = "recurring"
                if right:
                    absent.discard(key)
                elif status == "no_longer_reported":
                    absent.add(key)
                counts[status] += 1
                if len(changes) < CHANGES_LIMIT and status != "persistent":
                    witness = (right or left)[0]
                    changes.append({
                        "classification": status, "key": key, "title": witness["title"],
                        "rule_id": witness["rule_id"], "route": witness.get("route"),
                    })
            entry["comparison"] = {
                "baseline_scan_id": baseline["id"], "analysis_compatible": compatible,
                "incomplete": incomplete, "counts": counts, "changes": changes,
                "changes_truncated": sum(counts.values()) - counts["persistent"] > len(changes),
            }
        entries.append(entry)
        baseline = candidate
    return scrub({"entries": entries, "history_truncated": truncated})
