"""Opt-in integration check against the local Compose PostgreSQL instance."""

import os
import subprocess
import sys

import pytest


@pytest.mark.skipif(
    not os.environ.get("INVARIA_TEST_POSTGRES_URL"),
    reason="Set INVARIA_TEST_POSTGRES_URL to test PostgreSQL + live EmbeddingGemma",
)
def test_postgres_vector_and_scan_roundtrip():
    env = {**os.environ, "INVARIA_DATABASE_URL": os.environ["INVARIA_TEST_POSTGRES_URL"]}
    script = """
from invaria.storage import init_db, database_health, Session, Scan
from invaria.rag import index_knowledge, guidance_for
from invaria.engine import analyze
from invaria.ingestion import inventory, FIXTURES
init_db(recover=False)
assert database_health() == 'postgresql'
assert index_knowledge()['mode'] == 'pgvector'
finding = analyze(inventory(FIXTURES / 'bola-vulnerable')[0])['findings'][0]
guidance, mode = guidance_for(finding)
assert mode == 'pgvector'
assert any(g['category'] == 'authorization' for g in guidance)
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from invaria.storage import update_scan, write_session
from invaria.runtime import runtime_guard
from fastapi.testclient import TestClient
from invaria.api import app
import time
with runtime_guard(__import__('invaria.storage',fromlist=['engine']).engine):
    try:
        with runtime_guard(__import__('invaria.storage',fromlist=['engine']).engine):
            raise AssertionError('second runtime accepted')
    except RuntimeError:
        pass
id=str(uuid4())
with write_session() as db:
    db.add(Scan(id=id, repository='verification-fixture',source='fixture',status='completed'))
with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(lambda n:update_scan(id, **{f'parallel{n}':n}),range(12)))
with Session() as db:
    assert all(db.get(Scan,id).payload[f'parallel{n}']==n for n in range(12))
with TestClient(app) as client:
    response=client.post('/api/scans',json={'source':'fixture','repository':'bola-vulnerable'})
    assert response.status_code==202
    scan_id=response.json()['id']
    for _ in range(200):
        scan=client.get(f'/api/scans/{scan_id}').json()
        if scan['status'] in {'completed','failed'}: break
        time.sleep(.05)
    assert scan['status']=='completed',scan
    fid=scan['findings'][0]['id']
    target=f'/api/scans/{scan_id}/findings/{fid}'
    body={'status':'confirmed','note':'isolated PostgreSQL check','expected_review_revision':0}
    assert client.patch(target,json=body).status_code==200
    assert client.patch(target,json=body).status_code==409
    assert client.get(f'/api/scans/{scan_id}/export').json()['review_history']
print('PostgreSQL vector, runtime lock, concurrent updates, scan/review/export passed')
"""
    result = subprocess.run(
        [sys.executable, "-c", script], env=env, text=True, capture_output=True, timeout=120, check=False
    )
    assert result.returncode == 0, result.stderr
