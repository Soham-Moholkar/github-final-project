import copy

import pytest
from invaria.engine import analyze
from invaria.ingestion import FIXTURES, inventory
from invaria.models import InvestigationRequest
from invaria.studio import compare_scans, explain, investigate
from invaria.traces import bounded_paths


def saved(name, identifier=None, files=None):
    files = inventory(FIXTURES / name)[0] if files is None else files
    report = analyze(files)
    return {**report, "id": identifier or name, "source": "fixture", "repository": name,
            "status": "completed", "commit": "fixture-v1",
            "findings": [f.model_dump() for f in report["findings"]],
            "semgrep": {"status": "completed", "errors": 0},
            "analysis_manifest": {"algorithm_version": "1.1", "rules_sha256": "test-rules", "packages": {"parser": "test"},
                                  "studio_schema_version": 1, "source_hashes": dict.fromkeys(files, "test-hash")}}


@pytest.mark.parametrize("family", ["bola", "injection", "secrets", "business"])
def test_paired_comparison_and_candidate_trace(family):
    vulnerable, fixed = saved(f"{family}-vulnerable"), saved(f"{family}-fixed")
    finding = vulnerable["findings"][0]
    assert finding["trace"]["paths"]
    assert finding["comparison"]["key"]
    assert compare_scans(vulnerable, fixed)["counts"]["no_longer_reported"] == 1
    assert compare_scans(fixed, vulnerable)["counts"]["introduced"] == 1


def test_scope_observation_explains_fixed_result_without_proving_security():
    fixed = saved("bola-fixed")
    result = investigate(fixed, InvestigationRequest(scan_id=fixed["id"], question="Can another tenant read orders?"))
    assert result["conclusion"] == "unknown"
    assert any("scope predicate" in o["text"] for o in result["observations"])
    comparison = compare_scans(saved("bola-vulnerable"), fixed)
    assert comparison["rows"][0]["control_observations"]["candidate"]


def test_investigation_returns_saved_evidence_without_mutating_findings():
    scan = saved("bola-vulnerable")
    original = copy.deepcopy(scan)
    result = investigate(scan, InvestigationRequest(scan_id=scan["id"], question="Can another user read orders?"))
    assert result["conclusion"] == "candidate_requires_review"
    assert result["evidence"] and result["paths"]
    ids = {e["id"] for f in scan["findings"] for e in f["evidence"]}
    assert all(e["id"] in ids for e in result["evidence"])
    assert scan == original


def test_unknown_ambiguous_entity_and_invalid_entity_are_explicit():
    files = {"routes.ts": "import express from 'express'; const app=express(); app.get('/a',(req,res)=>A.findByPk(req.params.id)); app.get('/b',(req,res)=>B.findByPk(req.params.id));"}
    scan = saved("bola-vulnerable", files=files)
    unknown = investigate(scan, InvestigationRequest(scan_id=scan["id"], question="Predict tomorrow's weather"))
    assert unknown["conclusion"] == "unknown" and not unknown["observations"]
    ambiguous = investigate(scan, InvestigationRequest(scan_id=scan["id"], question="Can another user access records?"))
    assert len(ambiguous["entity_choices"]) == 2 and not ambiguous["observations"]
    selected = investigate(scan, InvestigationRequest(scan_id=scan["id"], question="Trace the request", entity_id=ambiguous["entity_choices"][0]["id"]))
    assert selected["paths"]
    invalid = investigate(scan, InvestigationRequest(scan_id=scan["id"], question="Trace the request", entity_id="invented"))
    assert invalid["conclusion"] == "unknown" and not invalid["observations"]


def test_sensitive_control_calls_remain_unverified_in_studio():
    scan = saved("business-controls")
    result = investigate(scan, InvestigationRequest(scan_id=scan["id"], question="Which endpoints can change payment amounts?"))
    assert result["intent"] == "sensitive_writes"
    assert result["conclusion"] == "candidate_requires_review"
    assert scan["findings"][0]["trace"]["observed_controls"] == ["assertRefundAllowed"]


def test_sensitive_inventory_can_cover_multiple_routes_without_guessing_entity():
    files = inventory(FIXTURES / "business-vulnerable")[0]
    files["routes.ts"] += "\napp.get('/orders/:id',(req,res)=>Order.findByPk(req.params.id));"
    scan = saved("business-vulnerable", files=files)
    result = investigate(scan, InvestigationRequest(scan_id=scan["id"], question="Which endpoints can change sensitive values?"))
    assert result["entity"]["kind"] == "Scope"
    assert [f["rule_id"] for f in result["findings"]] == ["BFL001"]


def test_line_movement_does_not_change_matching_identity():
    base = saved("bola-vulnerable")
    files = inventory(FIXTURES / "bola-vulnerable")[0]
    moved = saved("bola-vulnerable", identifier="moved", files={name: "\n\n" + text for name, text in files.items()})
    comparison = compare_scans(base, moved)
    assert comparison["counts"]["persistent"] == 1


@pytest.mark.parametrize("damage", ["warnings", "legacy", "versions", "route", "file", "baseline-errors"])
def test_missing_coverage_and_legacy_data_never_mean_fixed(damage):
    base, fixed = saved("bola-vulnerable"), saved("bola-fixed")
    if damage == "warnings":
        fixed["warnings"] = ["Unresolved route"]
    elif damage == "legacy":
        base["findings"][0].pop("comparison")
    elif damage == "versions":
        fixed["analysis_manifest"]["algorithm_version"] = "future"
    elif damage == "route":
        fixed["routes"] = []
    elif damage == "file":
        fixed["analysis_manifest"]["source_hashes"] = {}
    else:
        fixed["semgrep"] = {"status": "partial", "errors": 1}
    comparison = compare_scans(base, fixed)
    assert comparison["counts"]["unknown"] == 1
    assert comparison["counts"]["no_longer_reported"] == 0


def test_duplicate_keys_and_different_targets_are_not_guessed():
    base = saved("bola-vulnerable")
    base["findings"].append(copy.deepcopy(base["findings"][0]))
    assert compare_scans(base, saved("bola-fixed"))["counts"]["unknown"] == 1
    with pytest.raises(ValueError):
        compare_scans(base, saved("injection-fixed"))


def test_traversal_limits_and_disconnected_graph():
    graph = {"nodes": [{"id": str(n), "kind": "Function"} for n in range(12)],
             "edges": [{"source": str(n), "target": str(n+1), "kind": "CALLS"} for n in range(11)]}
    paths, limited = bounded_paths(graph, "0", "11")
    assert limited and not paths
    assert bounded_paths(graph, "0", "11", max_hops=20, max_visited=2)[1]
    graph["edges"] = []
    assert bounded_paths(graph, "0", "11") == ([], False)


def test_each_trace_uses_its_own_sensitive_operation():
    files = {"routes.ts": "import express from 'express'; const app=express(); app.get('/orders/:id',(req,res)=>{ const a=Order.findByPk(req.params.id); return Order.findOne({where:{id:req.query.id}}); });"}
    scan = saved("bola-vulnerable", files=files)
    for finding in scan["findings"]:
        for path in finding["trace"]["paths"]:
            queries = [step for step in path["steps"] if step["kind"] == "Query"]
            assert len(queries) == 1
            assert queries[0]["label"] == finding["comparison"]["operation"]


def test_optional_model_rejection_preserves_deterministic_result(monkeypatch):
    import invaria.studio as studio
    result = investigate(saved("bola-vulnerable"), InvestigationRequest(scan_id="x", question="Can another user access orders?"))
    original = copy.deepcopy(result)
    class Response:
        def raise_for_status(self):
            pass
        def json(self):
            return {"message": {"content": '{"explanation":"An unsupported assertion","evidence_ids":["fabricated"]}'}}
    monkeypatch.setattr(studio.httpx, "post", lambda *args, **kwargs: Response())
    assert explain(result)["status"] == "unavailable-or-rejected"
    assert result == original
