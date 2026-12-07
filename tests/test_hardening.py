import json
import os
import subprocess
import sys
import time

import pytest
from invaria.engine import analyze
from invaria.process import ProcessLimitError, run_bounded
from invaria.redaction import redact, scrub
from invaria.runtime import cleanup_orphans, runtime_guard
from sqlalchemy import create_engine


@pytest.mark.parametrize("body,controls,observed", [
    ("", [], []),
    ("const label='assertRefundAllowed';", ["assertRefundAllowed"], []),
    ("/* assertRefundAllowed() */", ["assertRefundAllowed"], []),
    ("if(false){assertRefundAllowed();}", ["assertRefundAllowed"], ["assertRefundAllowed"]),
    ("function assertRefundAllowed(){} assertRefundAllowed();", ["assertRefundAllowed"], ["assertRefundAllowed"]),
    ("if(req.body.allow){assertRefundAllowed();}", ["assertRefundAllowed"], ["assertRefundAllowed"]),
])
def test_declared_intent_never_suppresses_mutation(body, controls, observed):
    files = {
        "route.ts": "import express from 'express'; const app=express(); app.patch('/payments/:id/refund',authenticate,(req,res)=>{"
        + body + "return Payment.update({where:{id:req.params.id,userId:req.user.id},data:{amount:req.body.amount}});});",
        ".invaria/invariants.json": json.dumps({"version": 1, "invariants": [{"id": "refund", "route": "PATCH /payments/:id/refund", "fields": ["amount"], "controls": controls}]}),
    }
    result = analyze(files)
    assert [f.rule_id for f in result["findings"]] == ["BFL001"]
    assert result["findings"][0].algorithm["policy"].get("observed_control_markers", []) == observed
    if not controls:
        assert result["warnings"]


@pytest.mark.parametrize("source,canary", [
    ("password='tiny'", "tiny"),
    ("password=unquotedCanary", "unquotedCanary"),
    ('{"access_token":"bearerCanary"}', "bearerCanary"),
    ("postgresql://demo:urlCanary@db/app", "urlCanary"),
    ("Authorization: Bearer authCanary", "authCanary"),
    ("-----BEGIN PRIVATE KEY-----\nkeyCanary\n-----END PRIVATE KEY-----", "keyCanary"),
    ("password='firstLine\nsecondLine'", "secondLine"),
    ("os.getenv('API_KEY','fallbackCanary')", "fallbackCanary"),
])
def test_redaction_is_idempotent(source, canary):
    redacted = redact(source)
    assert canary not in redacted
    assert redact(redacted) == redacted
    assert scrub({"password": canary}) == {"password": "[REDACTED]"}


def test_bounded_worker_success_timeout_and_output():
    assert "hello" in run_bounded([sys.executable, "-c", "print('hello')"]).stdout
    started = time.monotonic()
    with pytest.raises(ProcessLimitError, match="time limit"):
        run_bounded([sys.executable, "-c", "import time; time.sleep(10)"], timeout=0.3)
    assert time.monotonic() - started < 5
    with pytest.raises(ProcessLimitError, match="output"):
        run_bounded([sys.executable, "-c", "print('x'*100000)"], stdout_limit=100)


def test_redaction_long_noncredential_text_has_bounded_cost():
    result = run_bounded([sys.executable, "-c", "from invaria.redaction import redact; assert redact('a'*750000)=='a'*750000"], timeout=3)
    assert result.returncode == 0


def test_worker_memory_limit_is_enforced():
    result = run_bounded([sys.executable, "-c", "x=bytearray(400*1024*1024)"], memory=128*1024*1024)
    assert result.returncode != 0


def test_runtime_lock_and_owned_cleanup(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "database.db"))
    with runtime_guard(engine):
        with pytest.raises(RuntimeError, match="Another Invaria"):
            with runtime_guard(engine):
                pass
    with runtime_guard(engine):
        pass
    from uuid import uuid4
    active, orphan = str(uuid4()), str(uuid4())
    for name in [active, orphan, "unrelated"]:
        (tmp_path / "snapshots" / name).mkdir(parents=True)
    cleanup_orphans(tmp_path, {active})
    assert (tmp_path / "snapshots" / active).exists()
    assert not (tmp_path / "snapshots" / orphan).exists()
    assert (tmp_path / "snapshots" / "unrelated").exists()
    engine.dispose()


def test_worker_timeout_terminates_descendants(tmp_path):
    marker = tmp_path / "escaped.txt"
    child = f"import time; from pathlib import Path; time.sleep(1); Path({str(marker)!r}).write_text('escaped')"
    wrapper = f"import subprocess,sys,time; subprocess.Popen([sys.executable,'-c',{child!r}]); time.sleep(10)"
    with pytest.raises(ProcessLimitError):
        run_bounded([sys.executable, "-c", wrapper], timeout=0.4)
    time.sleep(1)
    assert not marker.exists()


def test_backed_up_sanitization_and_restart_recovery(tmp_path):
    script = r'''
from pathlib import Path
from invaria.config import settings
from invaria.storage import Scan, ScanDocument, StudioJob, Session, init_db, engine
from invaria.maintenance import sanitize_database
from invaria.runtime import runtime_guard, cleanup_orphans
init_db(recover=False)
with Session.begin() as db:
    db.add(Scan(id='legacy', repository='fixture', source='fixture', status='running', payload={'note': "password='oldCanary'"}))
    db.add(ScanDocument(id='doc', scan_id='legacy',name='brief',extension='.txt',size_bytes=1,sha256='0'*64,status='ingested',content="password='oldCanary'"))
    db.add(StudioJob(id='interrupted-studio',kind='investigation',scan_id='legacy',status='running',payload={}))
backup=settings.data_dir / 'backup.json'
assert sanitize_database(backup)['changed_fields'] == 2
assert 'oldCanary' in backup.read_text()
assert sanitize_database(settings.data_dir / 'backup2.json')['changed_fields'] == 0
with runtime_guard(engine):
    init_db()
with Session() as db:
    assert db.get(Scan,'legacy').status == 'failed'
    assert db.get(StudioJob,'interrupted-studio').status == 'failed'
    assert 'oldCanary' not in str(db.get(Scan,'legacy').payload)
print('sanitization and recovery passed')
'''
    env = {**os.environ, "INVARIA_DATABASE_URL": "sqlite:///" + (tmp_path / "isolated.db").as_posix(),
           "INVARIA_DATA_DIR": str(tmp_path)}
    result = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr


def test_request_timeout_and_disconnect():
    import asyncio

    from invaria.config import settings
    from invaria.http_limits import RequestLimits

    async def exercise(disconnect):
        async def app(scope, receive, send):
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
        async def receive():
            if disconnect:
                return {"type": "http.disconnect"}
            await asyncio.sleep(0.1)
            return {"type": "http.request", "body": b""}
        messages = []
        async def send(message):
            messages.append(message)
        original = settings.request_body_timeout
        settings.request_body_timeout = 0.01
        try:
            await RequestLimits(app)({"type": "http", "method": "POST", "path": "/api/scans", "headers": []}, receive, send)
        finally:
            settings.request_body_timeout = original
        return messages
    assert asyncio.run(exercise(False))[0]["status"] == 408
    assert asyncio.run(exercise(True)) == []


def test_worker_does_not_inherit_service_settings(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("INVARIA_API_TOKEN=dot-env-canary")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("INVARIA_API_TOKEN", "environment-canary")
    code = "from invaria.config import settings; assert settings.api_token == ''; print(settings.max_file_bytes)"
    result = run_bounded([sys.executable, "-I", "-c", code], worker_env={"INVARIA_MAX_FILE_BYTES": "123"})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "123"


def test_production_configuration_has_no_local_fallback():
    from invaria.config import Settings

    config = Settings(deployment="production", api_token="", semgrep_enabled=False)
    with pytest.raises(RuntimeError, match="INVARIA_API_TOKEN"):
        config.validate_deployment()
    config.api_token = "a" * 40
    config.database_url = "sqlite:///test.db"
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        config.validate_deployment()
    config.database_url = "postgresql+psycopg://db/invaria"
    config.allowed_hosts = ["*"]
    with pytest.raises(RuntimeError, match="INVARIA_ALLOWED_HOSTS"):
        config.validate_deployment()
    config.allowed_hosts = ["api"]
    config.validate_deployment()
    config.semgrep_enabled = True
    with pytest.raises(RuntimeError, match="INVARIA_SEMGREP_ENABLED"):
        config.validate_deployment()


def test_markdown_keeps_evidence_and_prose_literal():
    from invaria.report_markdown import fenced, plain_text

    assert fenced("source\n````\nsource", "text") == "`````text\nsource\n````\nsource\n`````"
    assert plain_text("[draft] <draft>") == r"\[draft\] \<draft\>"


def test_ollama_response_has_wall_clock_and_size_limits(monkeypatch):
    import asyncio

    import httpx
    from invaria import reasoning

    class SlowResponse(httpx.AsyncByteStream):
        async def __aiter__(self):
            await asyncio.sleep(0.2)
            yield b"{}"

    real_client = httpx.AsyncClient
    response = httpx.Response(200, stream=SlowResponse())
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: real_client(
        transport=httpx.MockTransport(lambda request: response), **kwargs,
    ))
    with pytest.raises(TimeoutError):
        reasoning.ollama_json("GET", "/api/tags", timeout=0.02)

    response = httpx.Response(200, content=b" " * (2 * 1024 * 1024 + 1))
    with pytest.raises(ValueError, match="size limit"):
        reasoning.ollama_json("GET", "/api/tags")
