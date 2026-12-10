import base64
import io
import json

import coop_archive


def fake_token(*_args, **_kwargs):
    claims = base64.urlsafe_b64encode(json.dumps({"sub": "auth0|1"}).encode()).decode().rstrip("=")
    return io.BytesIO(json.dumps({"access_token": f"h.{claims}.s"}).encode())


def test_client_creates_app_session_and_keeps_device_id(tmp_path, monkeypatch):
    monkeypatch.setattr(coop_archive, "DATA", tmp_path)
    monkeypatch.setattr(coop_archive.urllib.request, "urlopen", fake_token)
    (tmp_path / "coop_tokens.json").write_text(json.dumps({"refresh_token": "r"}))

    headers = coop_archive.Client().headers
    saved = json.loads((tmp_path / "coop_session.json").read_text())["headers"]
    assert saved == headers
    assert headers["User-Agent"] == coop_archive.USER_AGENT
    assert headers["x-token"].startswith("h.") and len(headers["X-DeviceId"]) == 16

    # A hand-made pre-fix session keeps its captured device id but gets the app User-Agent.
    (tmp_path / "coop_session.json").write_text(json.dumps({"headers": {"x-deviceid": "abc", "user-agent": "curl"}}))
    headers = coop_archive.Client().headers
    assert headers["X-DeviceId"] == "abc" and headers["User-Agent"] == coop_archive.USER_AGENT
    assert not {"x-deviceid", "user-agent"} & set(headers)
