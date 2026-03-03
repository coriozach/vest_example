import os
import io
import pytest
from vest_example.app import create_app


@pytest.fixture
def app(tmp_path, monkeypatch):
    # use a file DB inside tmp_path
    db_path = tmp_path / "test.db"
    monkeypatch.setenv('DATABASE_URL', f'sqlite:///{db_path}')
    app = create_app({'TESTING': True})
    return app


def test_ingest_and_endpoints(app):
    client = app.test_client()
    base = os.path.join(os.path.dirname(__file__), '..', 'sample_data')
    base = os.path.abspath(base)

    # ingest user-provided trades CSV (auto-detected)
    with open(os.path.join(base, 'trades_20250115.csv'), 'rb') as f:
        rv = client.post('/ingest', data={'file': (f, 'trades_20250115.csv')})
        assert rv.status_code == 200
        js = rv.get_json()
        assert js.get('detected_format') == 'trades_c'

    # ingest pipe-delimited custodial positions
    with open(os.path.join(base, 'positions_pipe_20250115.txt'), 'rb') as f:
        rv = client.post('/ingest', data={'file': (f, 'positions_pipe_20250115.txt')})
        assert rv.status_code == 200
        js = rv.get_json()
        assert js.get('detected_format') == 'trades_pipe'

    # ingest bank YAML positions
    with open(os.path.join(base, 'positions_bank_20250115.yaml'), 'rb') as f:
        rv = client.post('/ingest', data={'file': (f, 'positions_bank_20250115.yaml')})
        assert rv.status_code == 200
        js = rv.get_json()
        assert js.get('detected_format') == 'positions_yaml'

    # get positions for ACC001 on 2025-01-15
    rv = client.get('/positions?account=ACC001&date=2025-01-15')
    assert rv.status_code == 200
    js = rv.get_json()
    assert any(p['symbol'] == 'AAPL' for p in js['positions'])

    # compliance
    rv = client.get('/compliance/concentration?date=2025-01-15')
    assert rv.status_code == 200
    js = rv.get_json()
    assert 'breaches' in js

    # reconciliation
    rv = client.get('/reconciliation?date=2025-01-15')
    assert rv.status_code == 200
    js = rv.get_json()
    assert 'discrepancies' in js
