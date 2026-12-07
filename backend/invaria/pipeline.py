import hashlib
import importlib.metadata
import logging
import platform
import shutil
from collections import Counter
from pathlib import Path
from time import perf_counter

from .algorithm import VERSION, candidate_decision, decision_record, scan_ledger
from .config import settings
from .documents import process_documents
from .engine import verify
from .ingestion import ingest
from .rag import guidance_for
from .reasoning import PROMPT_VERSION, model_health, reason
from .redaction import scrub
from .semgrep_runner import run_semgrep
from .storage import document_metadata, replace_scan_documents, update_scan
from .worker import isolated_analysis

logger = logging.getLogger(__name__)
STAGES = ["ingestion", "extraction", "baseline", "reasoning", "verification", "report"]


def execute_scan(id, request):
    started = perf_counter()
    root = settings.data_dir / "snapshots" / id
    documents_root = settings.data_dir / "uploads" / id
    events = []

    def stage(name, message):
        events.append(
            {"stage": name, "message": message, "elapsed_seconds": round(perf_counter() - started, 2)}
        )
        update_scan(id, status="running", stage=name, events=events)

    try:
        stage("ingestion", "Reading the repository snapshot and optional business documentation.")
        documents = process_documents(documents_root)
        replace_scan_documents(id, documents)
        documentation = {
            "trust": "untrusted-hints-only",
            "documents": document_metadata(documents),
            "business_context": [
                {"name": document["name"], "headings": document["headings"], "excerpt": document["excerpt"]}
                for document in documents
                if document["status"] == "ingested"
            ],
        }
        warnings = [
            f"Could not extract {document['name']}: {document.get('error', 'unknown error')}"
            for document in documents
            if document["status"] == "unreadable"
        ]
        update_scan(id, documentation=documentation)
        files, source_warnings, commit = ingest(request.source, request.repository, root)
        warnings += source_warnings
        if not files:
            raise ValueError("No supported source files found in this repository.")
        stage("extraction", f"Parsing {len(files)} files and building the application security graph.")
        analysis = isolated_analysis(root)
        warnings += analysis.pop("warnings")
        findings = analysis.pop("findings")
        decisions = analysis.pop("decisions", [])
        stage("baseline", "Running deterministic security checks and the optional Semgrep baseline.")
        extra, semgrep = run_semgrep(root, files)
        for candidate in extra:
            candidate.algorithm = decision_record(
                candidate,
                uncertainties=candidate.assumptions,
                risk_signals=["external deterministic baseline"],
            )
            candidate.confidence = candidate.algorithm["confidence"]
            if candidate.algorithm["decision"] != "reported":
                warnings.append(f"Baseline candidate {candidate.id} did not satisfy the INVARIANT evidence gate.")
                decisions.append(candidate_decision(candidate, "rejected", "evidence gate failed"))
                continue
            if not any(
                f.category == candidate.category
                and any(
                    e.file == candidate.evidence[0].file
                    and e.line <= candidate.evidence[0].line <= e.end_line
                    for e in f.evidence
                )
                for f in findings
            ):
                findings.append(candidate)
                decisions.append(candidate_decision(candidate, "reported", "baseline evidence checked"))
            else:
                decisions.append(candidate_decision(candidate, "deduplicated", "overlapping deterministic candidate"))
        verified = []
        for finding in findings:
            if verify(finding, files):
                verified.append(finding)
            else:
                decisions = [record for record in decisions if record["finding_id"] != finding.id]
                decisions.append(candidate_decision(finding, "rejected", "invalid source evidence"))
                warnings.append("A candidate with inconsistent evidence was rejected before model review.")
        findings = verified
        analysis["algorithm"] = scan_ledger(findings)
        analysis["decisions"] = decisions
        stage("reasoning", "Retrieving trusted guidance and reviewing evidence bundles.")
        health = model_health() if request.use_model else {"reasoning_ready": False}
        model_status = (
            "not-requested"
            if not request.use_model
            else "completed"
            if health["reasoning_ready"]
            else "unavailable"
        )
        if request.use_model and not health["reasoning_ready"]:
            warnings.append(
                f"Requested model {settings.reasoning_model} is unavailable. Findings have deterministic evidence only."
            )
        if request.use_model and not findings:
            model_status = "no-candidates"
        llm_runs, retrieval_modes = [], set()
        deadline = perf_counter() + settings.model_job_timeout
        use_vector = True
        budget_reported = False
        for finding in findings:
            guidance, mode = guidance_for(finding, use_vector=use_vector, timeout=deadline - perf_counter())
            use_vector = mode == "pgvector"
            retrieval_modes.add(mode)
            finding.references = [{"title": g["title"], "url": g["url"]} for g in guidance]
            if request.use_model and health["reasoning_ready"]:
                remaining = deadline - perf_counter()
                if remaining <= 0:
                    model_status = "partial"
                    llm_runs.append({"finding_id": finding.id, "status": "skipped", "reason": "time-budget"})
                    if not budget_reported:
                        warnings.append("Model review reached its time budget. All static findings were retained.")
                        budget_reported = True
                    continue
                try:
                    finding.reasoning = reason(finding, guidance, documentation["business_context"], remaining)
                    llm_runs.append(
                        {"finding_id": finding.id, "status": "accepted", "model": settings.reasoning_model}
                    )
                except Exception as exc:
                    model_status = "partial"
                    llm_runs.append(
                        {
                            "finding_id": finding.id,
                            "status": "rejected",
                            "model": settings.reasoning_model,
                            "reason": type(exc).__name__,
                        }
                    )
                    warnings.append(
                        f"Model review unavailable or rejected for {finding.id}; static finding retained."
                    )
        stage("verification", "Checking every evidence file, line range, and snippet against the snapshot.")
        verified = findings  # Already verified before any inference; source snapshot is immutable.
        if analysis["coverage"].get("javascript_files") and not analysis["routes"]:
            warnings.append(
                "No supported Express routes found. Zero route findings does not mean this application is safe."
            )
        elif not analysis["routes"]:
            warnings.append(
                "No supported server routes were found. Direct Python and client configuration checks ran; zero findings does not mean this application is safe."
            )
        stage("report", "Saving findings, graph, coverage and model audit records.")
        if semgrep.get("errors"):
            warnings.append("Semgrep coverage is partial; inspect its error count.")
        package_versions = {}
        for package in ("tree-sitter", "tree-sitter-javascript", "tree-sitter-typescript", "semgrep", "invaria"):
            try:
                package_versions[package] = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError:
                package_versions[package] = "unavailable-in-api-environment"
        package_versions["semgrep"] = semgrep.get("version", package_versions["semgrep"])
        analysis["analysis_manifest"] = {
            "schema_version": 1, "studio_schema_version": 1, "commit": commit, "python": platform.python_version(),
            "packages": package_versions, "algorithm_version": VERSION, "prompt_version": PROMPT_VERSION,
            "rules_sha256": hashlib.sha256((Path(__file__).parent / "rules/baseline.yml").read_bytes()).hexdigest(),
            "source_hashes": {name: hashlib.sha256(content.encode()).hexdigest() for name, content in files.items()},
            "settings": scrub(settings.model_dump(exclude={"api_token", "database_url", "data_dir", "fixture_dir", "ollama_url"})),
            "model_digest": health.get("model_digests", {}).get(settings.reasoning_model),
            "full_replay": "unavailable; source snapshots are ephemeral",
        }
        counts = Counter(f.severity for f in verified)
        update_scan(
            id,
            status="completed",
            stage="completed",
            **analysis,
            documentation=documentation,
            findings=[f.model_dump() for f in verified],
            commit=commit,
            warnings=warnings,
            semgrep=semgrep,
            model_status=model_status,
            llm_runs=llm_runs,
            retrieval_modes=sorted(retrieval_modes),
            duration_seconds=round(perf_counter() - started, 2),
            summary={"total": len(verified), **{s: counts[s] for s in ["critical", "high", "medium", "low"]}},
            limitations=[
                "Express routes receive bounded JavaScript/TypeScript analysis. Python credential fallbacks and Firebase client configuration receive direct source checks.",
                "Bounded syntax and local alias analysis; no complete control-flow, type, or runtime proof.",
                "Authorization candidates require confirmation of the resource access policy and external controls.",
                "Model prose is advisory; only its schema and evidence references are mechanically validated.",
            ],
        )
    except Exception as exc:
        logger.error("Scan %s failed: %s", id, type(exc).__name__)
        message = (
            str(exc)
            if isinstance(exc, ValueError)
            else "Scan failed while processing the repository. Check the local server log and retry."
        )
        update_scan(id, status="failed", stage="failed", error=message, events=events)
    finally:
        # Only our generated UUID snapshot directory is removed; evidence is persisted.
        if root.exists() and root.resolve().is_relative_to((settings.data_dir / "snapshots").resolve()):
            shutil.rmtree(root)
        if documents_root.exists() and documents_root.resolve().is_relative_to((settings.data_dir / "uploads").resolve()):
            shutil.rmtree(documents_root)
