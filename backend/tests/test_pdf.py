"""The printable set leaves out the answer key unless the link asks for it."""
import re
import sqlite3


def pages(pdf_bytes):
    return int(re.search(rb"/Type /Pages\s*/Kids \[.*?\]\s*/Count (\d+)", pdf_bytes, re.S).group(1))


def math_ids(path):
    conn = sqlite3.connect(path)
    ids = [r[0] for r in conn.execute("SELECT id FROM questions WHERE subject != 'ELA' ORDER BY id")]
    conn.close()
    return ids


def test_answer_key_is_opt_in(synth_client, synth_db):
    ids = ",".join(map(str, math_ids(synth_db)))
    plain = synth_client.get(f"/api/download?ids={ids}")
    keyed = synth_client.get(f"/api/download?ids={ids}&key=1")
    assert plain.status_code == keyed.status_code == 200
    assert pages(keyed.data) == pages(plain.data) + 1
    assert "with-key" not in plain.headers["Content-Disposition"]
    assert "with-key" in keyed.headers["Content-Disposition"]
    assert pages(synth_client.get(f"/api/download?ids={ids}&key=0").data) == pages(plain.data)


def test_query_offers_both_links(synth_client, monkeypatch):
    import app as app_module
    monkeypatch.setattr(app_module, "parse_query_with_ollama",
                        lambda *a, **k: ("generate", "Algebra I", "", "MCQ", 2, ""))
    body = synth_client.post("/api/query", json={"query": "2 algebra mcqs",
                                                 "session_id": "test-session-1"}).get_json()
    assert "key=" not in body["pdf_url"]
    assert body["pdf_url"] + "&amp;key=1" in body["response"]
