"""테스트 서버 안에서만 실행한다. 외부 요청을 허용하지 않는다."""
import json
from urllib.parse import parse_qs, urlparse

import pytest
import requests
import app
import survey

HEADER = {"X-Survey-Action": "editor"}


class Response:
    def __init__(self, data, status=200):
        self._data, self.status_code = data, status

    def json(self):
        return self._data


@pytest.fixture
def client(monkeypatch):
    def block(*args, **kwargs):
        raise AssertionError("실제 네트워크 금지")
    monkeypatch.setattr(requests.sessions.Session, "request", block)
    monkeypatch.setattr(app, "CLOUD", False)
    for key in ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "GOOGLE_REDIRECT_URI", "OPENAI_API_KEY"]:
        monkeypatch.delenv(key, raising=False)
    app.app.config.update(TESTING=True, SESSION_COOKIE_SECURE=False)
    app.AI_CALLS.clear()
    return app.app.test_client()


@pytest.fixture
def auth(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "stub-secret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://localhost/auth/google/callback")
    monkeypatch.setenv("OPENAI_API_KEY", "placeholder")
    def mock_login(url, **kwargs):
        assert url == "https://oauth2.googleapis.com/token"
        assert kwargs["data"]["code_verifier"]
        return Response({"access_token": "stub-token", "expires_in": 3600, "scope": app.SCOPE})
    monkeypatch.setattr(app.requests, "post", mock_login)
    url = client.get("/auth/google").location
    q = parse_qs(urlparse(url).query)
    assert q["scope"] == [app.SCOPE] and q["code_challenge_method"] == ["S256"]
    client.get("/auth/google/callback", query_string={"state": q["state"][0], "code": "stub-code"})
    assert client.get("/api/status").json["signedIn"]
    with client.session_transaction() as session:
        assert "stub-token" not in str(session) and "stub-secret" not in str(session)
    return client


def sample():
    return {"surveyTitle": "독서 활동", "surveyDescription": "설명", "reviewed": True,
            "questions": [{"questionText": "기억에 남은 활동", "questionType": "MULTIPLE_CHOICE",
                           "options": ["그림", "토론"], "hasOtherOption": True, "required": True}]}


def test_manual_without_keys(client):
    assert client.get("/").status_code == 200
    assert not client.get("/api/status").json["aiReady"]
    assert client.post("/api/analyze-pdf", headers=HEADER, json={}).status_code == 503
    assert client.post("/api/create-form", headers=HEADER, json=sample()).status_code == 401
    assert client.post("/api/create-form", json={}).status_code == 403
    assert client.post("/logout", headers={**HEADER, "Sec-Fetch-Site": "cross-site"}, json={}).status_code == 403
    for path in ("terms.html", "privacy.html", "static/pdf/pdf.mjs", "static/pdf/pdf.worker.mjs",
                 "legal/학운위_필수체크리스트_PDF 문항 분석 및 폼 생성기.hwpx"):
        assert client.get("/" + path).status_code == 200


def test_state_required_and_logout(auth):
    assert auth.post("/logout", headers=HEADER, json={}).status_code == 200
    auth.get("/auth/google")
    auth.get("/auth/google/callback?state=wrong&code=stub-code")
    assert not auth.get("/api/status").json["signedIn"]


def test_korean_school_download(client):
    from urllib.parse import quote
    from pathlib import Path
    legal = Path(app.app.static_folder) / "legal"
    doc, = legal.glob("*.hwpx")
    for name in (doc.name, quote(doc.name), quote(quote(doc.name)), "checklist.hwpx"):
        response = client.get("/legal/" + name)
        assert response.data == doc.read_bytes()
        assert "attachment" in response.headers["Content-Disposition"]
        assert quote(doc.name) in response.headers["Content-Disposition"]
    assert client.get("/legal/legal-content.js").status_code == 200
    assert client.get("/legal/not-a-document.txt").status_code == 404


@pytest.mark.parametrize("n", [3,5,7])
@pytest.mark.parametrize("kind,google_type", [("MULTIPLE_CHOICE_GRID","RADIO"),("CHECKBOX_GRID","CHECKBOX")])
def test_grid(n,kind,google_type):
    data = sample()
    columns = [f"열 {i}" for i in range(n)]
    data["questions"] = [{"questionText": "어땠나요?", "rows": ["짝 활동","모둠 활동"],
                          "columns":columns,"required":True,"questionType":kind}]
    group=survey.updates(survey.validate(data))[1]["createItem"]["item"]["questionGroupItem"]
    assert [opt["value"] for opt in group["grid"]["columns"]["options"]] == columns
    assert group["grid"]["columns"]["type"] == google_type
    assert [q["rowQuestion"]["title"] for q in group["questions"]] == ["짝 활동","모둠 활동"]
    assert all(q["required"] for q in group["questions"])


def test_choices_scale_and_text():
    for kind in ("MULTIPLE_CHOICE","CHECKBOX","DROPDOWN","SHORT_ANSWER","ESSAY","LINEAR_SCALE"):
        q = sample()["questions"][0]
        q.update(questionType=kind,hasOtherOption=kind in ("MULTIPLE_CHOICE","CHECKBOX"),
                 linearScale={"min":0,"max":7,"minLabel":"낮음","maxLabel":"높음"})
        item=survey.as_google_item(survey.question(q))["questionItem"]["question"]
        assert item["required"]
        if q["hasOtherOption"]:
            assert item["choiceQuestion"]["options"][-1]["isOther"]
        if kind=="DROPDOWN":
            assert item["choiceQuestion"]["type"]=="DROP_DOWN"
        if kind=="LINEAR_SCALE":
            assert item["scaleQuestion"]=={"low":0,"high":7,"lowLabel":"낮음","highLabel":"높음"}
        if kind in ("SHORT_ANSWER","ESSAY"):
            assert item["textQuestion"]["paragraph"] == (kind=="ESSAY")


def test_privacy_and_review(auth):
    for excerpt in ("이름: 예시학생", "example@example.org", "010-0000-0000", "2학년 3반 5번", " "):
        assert auth.post("/api/analyze-pdf",headers=HEADER,json={"confirmed":True,"excerpt":excerpt}).status_code==400
    assert auth.post("/api/analyze-pdf",headers=HEADER,json={"excerpt":"발췌문"}).status_code==400
    for update in ({"reviewed":False},{"surveyTitle":"example@example.org"},{"questions":[]},
                   {"questions":[{"questionType":"MULTIPLE_CHOICE_GRID","questionText":"항목","rows":["행"]}]}):
        assert auth.post("/api/create-form",headers=HEADER,json={**sample(),**update}).status_code==400


def test_gpt(auth,monkeypatch):
    def fake(url,**kwargs):
        assert url == "https://api.openai.com/v1/responses"
        data=kwargs["json"]
        assert data["store"] is False and data["model"]=="gpt-4.1-mini" and data["input"]=="발췌문"
        assert data["text"]["format"]["type"]=="json_schema"
        assert "private_source" not in str(data)
        return Response({"status":"completed","output":[{"content":[{"type":"output_text","text":json.dumps(sample())}]}]})
    monkeypatch.setattr(app.requests,"post",fake)
    response=auth.post("/api/analyze-pdf",headers=HEADER,json={"excerpt":"발췌문","confirmed":True,"extra":"private_source"})
    assert response.json["surveyTitle"]=="독서 활동" and "reviewed" not in response.json
    monkeypatch.setattr(app.requests,"post",lambda *a,**k:Response({},429))
    assert auth.post("/api/analyze-pdf",headers=HEADER,json={"excerpt":"발췌문","confirmed":True}).status_code==429


@pytest.mark.parametrize("batch_ok",[True,False])
def test_draft_and_partial_failure(auth,monkeypatch,batch_ok):
    def fake(url,**kwargs):
        assert "private_source" not in str(kwargs["json"])
        if url==app.FORMS:
            assert kwargs["params"]=={"unpublished":"true"}
            assert kwargs["json"]=={"info":{"title":"독서 활동"}}
            return Response({"formId":"fake_id"})
        assert url==app.FORMS+"/fake_id:batchUpdate"
        assert kwargs["json"]["requests"][0]["updateFormInfo"]["info"]=={"description":"설명"}
        return Response({},200 if batch_ok else 400)
    monkeypatch.setattr(app.requests,"post",fake)
    response=auth.post("/api/create-form",headers=HEADER,json={**sample(),"excerpt":"private_source"})
    assert response.status_code==(200 if batch_ok else 502)
    assert response.json["editUrl"]=="https://docs.google.com/forms/d/fake_id/edit"
