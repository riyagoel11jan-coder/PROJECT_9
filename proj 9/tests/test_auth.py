from src.utils import auth


def test_gate_disabled_without_password(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD", raising=False)
    assert not auth.configured() and auth.require_login() is True and not auth.verify("")


def test_verify_constant_time_and_exact(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "s3cret pass")
    assert auth.configured() and auth.verify("s3cret pass")
    assert not auth.verify("s3cret pas") and not auth.verify("") and not auth.verify("S3CRET PASS")
    monkeypatch.setenv("APP_PASSWORD", "   ")
    assert not auth.configured()
