"""Background Studio jobs sharing the existing local scan executor and capacity."""

import json
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select

from .finding_history import finding_history
from .models import ComparisonRequest, InvestigationRequest
from .redaction import scrub
from .report_markdown import fenced, plain_text
from .storage import Scan, Session, StudioJob, now, write_session
from .studio import compare_scans, comparison_preconditions, explain, investigate


def studio_router(capacity, get_scan):
    router = APIRouter()

    def completed(id):
        scan = get_scan(id)
        if scan["status"] != "completed":
            raise HTTPException(409, "Wait for the source scan to complete.")
        return scan

    def enqueue(executor, kind, request, candidate_id, baseline_id=None):
        scan = completed(candidate_id)
        baseline = completed(baseline_id) if baseline_id else None
        if baseline is not None:
            try:
                comparison_preconditions(baseline, scan)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
        if not capacity.acquire(blocking=False):
            raise HTTPException(429, "The local queue is full. Wait for current work to finish.")
        identifier = str(uuid4())
        try:
            with write_session() as db:
                db.add(StudioJob(id=identifier, kind=kind, scan_id=candidate_id, baseline_scan_id=baseline_id,
                                 payload={"request": scrub(request.model_dump())}))

            def run():
                try:
                    update(identifier, "running")
                    if kind == "comparison":
                        result = compare_scans(baseline, scan)
                    else:
                        result = investigate(scan, request, baseline)
                        if request.use_model and result.get("observations"):
                            result["model_explanation"] = explain(result)
                        elif request.use_model:
                            result["model_explanation"] = {"status": "not-needed", "message": "Resolve the question or entity first; deterministic guidance is available."}
                    update(identifier, "completed", result=result)
                except Exception as exc:
                    update(identifier, "failed", error="Studio work could not complete. " + type(exc).__name__)
                finally:
                    capacity.release()

            executor.submit(run)
        except Exception:
            capacity.release()
            with write_session() as db:
                job = db.get(StudioJob, identifier)
                if job:
                    job.status = "failed"
                    job.payload = {**job.payload, "error": "Could not enqueue Studio work."}
            raise
        return {"id": identifier, "status": "queued", "kind": kind}

    def update(identifier, status, **payload):
        with write_session() as db:
            job = db.scalar(select(StudioJob).where(StudioJob.id == identifier).with_for_update())
            job.status, job.updated_at = status, now()
            job.payload = {**job.payload, **scrub(payload)}

    def read(identifier, kind):
        with Session() as db:
            job = db.get(StudioJob, identifier)
            if not job or job.kind != kind:
                raise HTTPException(404, "Studio result not found.")
            return {"id": job.id, "kind": job.kind, "status": job.status, "scan_id": job.scan_id,
                    "baseline_scan_id": job.baseline_scan_id, "created_at": job.created_at.isoformat(),
                    "updated_at": job.updated_at.isoformat(), **scrub(job.payload)}

    def export(identifier, kind, format):
        job = read(identifier, kind)
        if job["status"] != "completed":
            raise HTTPException(409, "Wait for Studio work to complete before exporting.")
        if format not in {"json", "markdown"}:
            raise HTTPException(422, "Export format must be json or markdown.")
        text = json.dumps(job, indent=2)
        if format == "markdown":
            summary = plain_text(job["result"].get("summary", "Comparison of saved static-analysis results."))
            text = (f"# Invaria {kind}\n\n{summary}\n\n"
                    "Static evidence does not establish runtime execution or exploitability.\n\n"
                    + fenced(text, "json") + "\n")
        return Response(text, media_type="application/json" if format == "json" else "text/markdown",
                        headers={"Content-Disposition": f'attachment; filename="invaria-{kind}-{identifier}.{"json" if format == "json" else "md"}"'})

    @router.post("/api/investigations", status_code=202)
    def create_investigation(body: InvestigationRequest, request: Request):
        return enqueue(request.app.state.executor, "investigation", body, body.scan_id, body.baseline_scan_id)

    @router.get("/api/scans/{id}/studio-jobs")
    def history(id: str):
        get_scan(id)
        with Session() as db:
            return [{"id": job.id, "kind": job.kind, "status": job.status, "created_at": job.created_at.isoformat(),
                     "question": scrub(job.payload.get("request", {}).get("question", "Scan comparison"))}
                    for job in db.scalars(select(StudioJob).where(StudioJob.scan_id == id).order_by(StudioJob.created_at.desc()).limit(20))]

    @router.get("/api/scans/{id}/finding-history")
    def finding_timeline(id: str):
        with Session() as db:
            scan = db.get(Scan, id)
            if scan is None:
                raise HTTPException(404, "Scan not found.")
            if scan.status != "completed":
                raise HTTPException(409, "Wait for the source scan to complete.")
            try:
                return finding_history(db, scan)
            except ValueError as exc:
                raise HTTPException(422, "Finding history is unavailable for this scan target.") from exc

    @router.get("/api/investigations/{id}")
    def get_investigation(id: str):
        return read(id, "investigation")

    @router.get("/api/investigations/{id}/export")
    def export_investigation(id: str, format: str = "json"):
        return export(id, "investigation", format)

    @router.post("/api/comparisons", status_code=202)
    def create_comparison(body: ComparisonRequest, request: Request):
        return enqueue(request.app.state.executor, "comparison", body, body.candidate_scan_id, body.baseline_scan_id)

    @router.get("/api/comparisons/{id}")
    def get_comparison(id: str):
        return read(id, "comparison")

    @router.get("/api/comparisons/{id}/export")
    def export_comparison(id: str, format: str = "json"):
        return export(id, "comparison", format)

    return router
