"""Exercise the running local Studio demo; writes verification IDs for replay."""

import argparse
import json
import time
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", action="store_true")
    args = parser.parse_args()
    client = httpx.Client(base_url="http://127.0.0.1:3001", timeout=60, trust_env=False)

    def wait(path, deadline=240):
        until = time.monotonic() + deadline
        while time.monotonic() < until:
            response = client.get(path)
            response.raise_for_status()
            data = response.json()
            if data["status"] in {"completed", "failed"}:
                assert data["status"] == "completed", data.get("error")
                return data
            time.sleep(0.5)
        raise AssertionError("Local job exceeded verification deadline")

    def post(path, body):
        response = client.post(path, json=body)
        response.raise_for_status()
        return response.json()["id"]

    with client:
        scans = {}
        for name in ("bola-vulnerable", "bola-fixed", "business-controls"):
            identifier = post("/api/scans", {"source": "fixture", "repository": name})
            scans[name] = wait(f"/api/scans/{identifier}")
        vulnerable, fixed = scans["bola-vulnerable"], scans["bola-fixed"]
        baseline_findings = vulnerable["findings"]
        investigation = post("/api/investigations", {"scan_id": vulnerable["id"], "question": "Can another tenant access orders?", "use_model": args.model})
        question_result = wait(f"/api/investigations/{investigation}")
        assert question_result["result"]["conclusion"] == "candidate_requires_review"
        assert question_result["result"]["findings"][0]["trace"]["paths"]
        assert client.get(f"/api/scans/{vulnerable['id']}").json()["findings"] == baseline_findings
        comparison = post("/api/comparisons", {"baseline_scan_id": vulnerable["id"], "candidate_scan_id": fixed["id"]})
        comparison_result = wait(f"/api/comparisons/{comparison}")
        assert comparison_result["result"]["counts"]["no_longer_reported"] == 1
        assert comparison_result["result"]["rows"][0]["control_observations"]["candidate"]
        for kind, identifier in (("investigations", investigation), ("comparisons", comparison)):
            for format in ("json", "markdown"):
                assert client.get(f"/api/{kind}/{identifier}/export?format={format}").status_code == 200
        path_job = post("/api/investigations", {"scan_id": fixed["id"], "question": "How does this request reach the database?"})
        assert wait(f"/api/investigations/{path_job}")["result"]["conclusion"] == "observed_fact"
        business_job = post("/api/investigations", {"scan_id": scans["business-controls"]["id"], "question": "Which endpoints can change payment amounts?"})
        assert wait(f"/api/investigations/{business_job}")["result"]["conclusion"] == "candidate_requires_review"
        # A pre-Studio report must remain readable and never yield an automatic fix claim.
        rows = client.get("/api/scans").json()
        for row in rows:
            if row["repository"] == "bola-vulnerable" and row["id"] != vulnerable["id"] and row["status"] == "completed":
                old = client.get(f"/api/scans/{row['id']}").json()
                if not old.get("analysis_manifest", {}).get("studio_schema_version"):
                    legacy_job = post("/api/comparisons", {"baseline_scan_id": old["id"], "candidate_scan_id": fixed["id"]})
                    assert wait(f"/api/comparisons/{legacy_job}")["result"]["counts"]["unknown"] >= 1
                    break
        result = {"scans": {name: scan["id"] for name, scan in scans.items()}, "investigation_id": investigation,
                  "comparison_id": comparison, "fixed_path_id": path_job, "business_job_id": business_job,
                  "model": question_result["result"]["model_explanation"], "comparison_counts": comparison_result["result"]["counts"],
                  "exports": "passed", "static_only": True}
        output = Path("artifacts/studio-verification.json")
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
