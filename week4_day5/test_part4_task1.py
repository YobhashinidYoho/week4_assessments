from fastapi.testclient import TestClient
import task2_error_handling as app_file

client = TestClient(app_file.app)
job = "Required skills: Python, Django, SQL, Git"
resume = "Resume of Priya Nair\n Skills: Python, Django"

def test_success(monkeypatch):
    monkeypatch.setattr(app_file, "fake_llm", lambda text: '{"ok": true}')
    r = client.post("/analyze", data = {"job_description": job, "resume_text": resume})
    assert r.status_code == 200
    assert r.json()["score"] == 50

def test_invalid_json_then_success(monkeypatch):
    replies = ["this is not json", '{"ok": true}']
    monkeypatch.setattr(app_file, "fake_llm", lambda text: replies.pop(0))
    monkeypatch.setattr(app_file.time, "sleep", lambda s: None)
    r = client.post("/analyze", data = {"job_description": job, "resume_text": resume})
    assert r.status_code == 200
    assert replies == []

def test_empty_file():
    r = client.post("/analyze", data = {"job_description": job},
                    files = {"resume_file": ("empty.txt", b"")})
    assert r.status_code == 422

def test_wrong_type():
    r = client.post("/analyze", data = {"job_description": job},
                        files = {"resume_file": ("photo.png", b"abc")})
    assert r.status_code == 415

def test_llm_timeout(monkeypatch):
    def slow(text):
        raise TimeoutError("too slow")
    monkeypatch.setattr(app_file, "fake_llm", slow)
    monkeypatch.setattr(app_file.time, "sleep", lambda s: None)
    r = client.post("/analyze", data = {"job_description": job, "resume_text": resume})
    assert r.status_code == 503

def test_resume_too_long():
    r = client.post("/analyze", data = {"job_description": job, "resume_text": "python " * 400})
    assert r.status_code == 413

def test_nothing_sent():
    r = client.post("/analyze", data = {"job_description": job})
    assert r.status_code == 400

def test_health():
    assert client.get("/health").json() == {"status": "ok"}