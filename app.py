"""PDF 문항 분석 및 폼 생성기. PDF 원본과 초안은 브라우저에서만 다룬다."""
import base64
from collections import deque
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import threading
import time
from urllib.parse import urlencode, urlparse

from cryptography.fernet import Fernet, InvalidToken
from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, session
import requests

from survey import clean, gpt_body, read_gpt, updates, validate

app = Flask(__name__)
CLOUD = bool(os.getenv("VERCEL")) or os.getenv("FLASK_ENV") == "production"
SECRET = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
app.config.update(SECRET_KEY=SECRET, MAX_CONTENT_LENGTH=750_000, SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_NAME="survey_editor", SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=CLOUD,
                  PERMANENT_SESSION_LIFETIME=3600, SESSION_REFRESH_EACH_REQUEST=False)
mimetypes.add_type("text/javascript", ".mjs")
CIPHER = Fernet(base64.urlsafe_b64encode(hashlib.sha256(("form-token-v1/" + SECRET).encode()).digest()))
FORMS = "https://forms.googleapis.com/v1/forms"
SCOPE = "https://www.googleapis.com/auth/forms.body"
AI_CALLS = deque()
LOCK = threading.Lock()


def google_config():
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    callback = os.getenv("GOOGLE_REDIRECT_URI", "").strip()
    if not CLOUD:
        path = Path(__file__).with_name("client_secrets.json")
        if not client_id and path.is_file():
            try:
                local = json.loads(path.read_text("utf-8"))["web"]
                client_id, client_secret = local["client_id"], local["client_secret"]
            except (OSError, KeyError, TypeError, ValueError):
                return None
        if not callback and request.host.split(":")[0] in ("127.0.0.1", "localhost"):
            callback = request.host_url.rstrip("/") + "/auth/google/callback"
    parsed = urlparse(callback)
    if (not client_id or not client_secret or parsed.path != "/auth/google/callback" or not parsed.netloc
            or parsed.netloc.lower() != request.host.lower() or parsed.query or parsed.fragment
            or (CLOUD and (parsed.scheme != "https" or len(os.getenv("SECRET_KEY", "")) < 32))
            or (parsed.scheme != "https" and parsed.hostname not in ("localhost", "127.0.0.1"))):
        return None
    return client_id, client_secret, callback


def access():
    try:
        if session.get("expires", 0) > time.time():
            return CIPHER.decrypt(session["grant"].encode(), ttl=3600).decode()
    except (InvalidToken, KeyError):
        pass
    session.pop("grant", None)
    session.pop("expires", None)
    return None


def status():
    return {"googleReady": bool(google_config()), "signedIn": bool(access()),
            "aiReady": bool(os.getenv("OPENAI_API_KEY", "").strip())}


def error(message, code=400, **details):
    return jsonify(error=message, **details), code


@app.before_request
def guard():
    if request.method == "POST":
        # Custom header + JSON require CORS preflight for cross-origin requests. No CORS is served.
        if (request.headers.get("X-Survey-Action") != "editor" or not request.is_json
                or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin"):
            return error("편집 화면에서 다시 시도하세요.", 403)


@app.after_request
def headers(response):
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' blob: data:; font-src 'self' blob:; connect-src 'self'; object-src 'none'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def index():
    return render_template("index.html", **status())


@app.get("/api/status")
def api_status():
    return jsonify(status())


@app.get("/terms.html")
@app.get("/privacy.html")
def terms():
    return send_from_directory(app.static_folder, request.path[1:])


@app.get("/legal/legal-content.js")
def legal_content():
    return send_from_directory(Path(app.static_folder) / "legal", "legal-content.js")


@app.get("/legal/<name>.hwpx")
def school(name):
    # The serverless WSGI adapter may re-encode the Korean download path.
    # Resolve this app's one checklist from its package, never from the URL.
    directory = Path(app.static_folder) / "legal"
    checklist, = directory.glob("*.hwpx")
    return send_from_directory(directory, checklist.name, as_attachment=True,
                               download_name="학운위_필수체크리스트_PDF 문항 분석 및 폼 생성기.hwpx",
                               mimetype="application/vnd.hancom.hwpx")


def auth_result(success, message):
    return render_template("login.html", success=success, message=message)


@app.get("/auth/google")
def login():
    cfg = google_config()
    if not cfg:
        return auth_result(False, "아직 Google 계정을 연결할 수 없어요. 편집 창에서 설문지를 파일로 저장하세요.")
    client_id, _, callback = cfg
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    session["oauth"] = {"state": state, "verifier": verifier, "created": time.time()}
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return redirect("https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "scope": SCOPE, "response_type": "code", "client_id": client_id, "redirect_uri": callback,
        "access_type": "online", "state": state, "prompt": "select_account",
        "code_challenge": challenge, "code_challenge_method": "S256"}))


@app.get("/auth/google/callback")
def callback():
    cfg = google_config()
    stored = session.pop("oauth", None)
    state = request.args.get("state", "")
    if (not cfg or not stored or not secrets.compare_digest(state.encode(), stored["state"].encode())
            or time.time() - stored["created"] > 600 or not request.args.get("code")):
        return auth_result(False, "로그인을 마치지 못했어요. 편집 창에서 다시 연결하세요.")
    client_id, client_secret, redirect_uri = cfg
    try:
        reply = requests.post("https://oauth2.googleapis.com/token", timeout=(5, 12), allow_redirects=False, data={
            "client_id": client_id, "client_secret": client_secret, "code": request.args["code"],
            "grant_type": "authorization_code", "redirect_uri": redirect_uri, "code_verifier": stored["verifier"]})
        payload = reply.json()
        if (reply.status_code != 200 or SCOPE not in payload.get("scope", SCOPE).split()
                or not payload.get("access_token")):
            raise ValueError()
        lifetime = min(3600, int(payload.get("expires_in", 3600))) - 30
        encrypted = CIPHER.encrypt(payload["access_token"].encode()).decode()
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
        return auth_result(False, "Google 계정을 연결하지 못했어요. 설문지 권한을 확인하고 다시 시도하세요.")
    session.clear()
    session.update(grant=encrypted, expires=time.time() + lifetime)
    return auth_result(True, "편집 창으로 돌아가 미리보기에서 설문지를 확인하세요.")


@app.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)



def reserve_ai(body):
    import hmac
    import requests
    if body.get('model') != 'gpt-4.1-mini' or not 0 < body.get('max_output_tokens',0) <= 9000 or len(json.dumps(body,ensure_ascii=False).encode()) > 100000:
        return False
    key = os.environ.get('CLASSROOM_BUDGET_SECRET','').strip().encode()
    if len(key) != 64:
        return False
    stamp = int(time.time()*1000)
    raw = f'v3|long|{stamp}|{secrets.token_hex(16)}|-|form|t'
    def sign(data):
        return hmac.new(key,data.encode(),hashlib.sha256).hexdigest()
    reply = requests.post('https://learncompass2.vercel.app/api/ai-budget', data=raw,
            headers={'content-type':'text/plain','x-budget-signature':sign(raw)},
            allow_redirects=False,timeout=(3,9))
    now = int(time.time()*1000)
    return (reply.status_code==200 and hmac.compare_digest(reply.json().get('receipt',''),sign('ok|'+raw))
            and now-stamp<15000 and (now+32400000)//86400000==(stamp+32400000)//86400000)

@app.post("/api/analyze-pdf")
def analyze_pdf():
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        return error("AI 연결 전이에요. 발췌문을 보면서 직접 문항을 만들 수 있어요.", 503)
    if not access():
        return error("Google 계정을 다시 연결하세요. 입력한 내용은 이 창에 남아 있어요.", 401)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("confirmed") is not True:
        return error("개인정보와 답안을 지웠는지 확인하세요.")
    try:
        excerpt = clean(data.get("excerpt"), 12000)
    except ValueError as exc:
        return error(str(exc))
    # Per running function, keep only anonymous timestamps for one minute.
    with LOCK:
        now = time.monotonic()
        while AI_CALLS and now - AI_CALLS[0] >= 60:
            AI_CALLS.popleft()
        if len(AI_CALLS) >= 8:
            return error("분석 요청이 많아요. 잠시 후 다시 시도하세요.", 429)
        AI_CALLS.append(now)
    try:
        body = gpt_body(excerpt)
        if not reserve_ai(body):
            return error("지금은 AI 분석을 사용할 수 없어요. 직접 문항을 작성하거나 나중에 다시 시도하세요.", 429)
        reply = requests.post("https://api.openai.com/v1/responses", json=body,
                              headers={"Authorization": "Bearer " + key}, timeout=(5, 45), allow_redirects=False)
        if reply.status_code == 429:
            return error("지금은 AI 분석 요청이 많아요. 잠시 후 다시 시도하세요.", 429)
        if reply.status_code != 200:
            return error("AI 연결을 확인할 수 없어요. 직접 작성하거나 잠시 후 다시 시도하세요.", 502)
        result = read_gpt(reply.json())
        return jsonify(result)
    except (requests.RequestException, TypeError, ValueError, KeyError, AttributeError):
        return error("문항을 구분하지 못했어요. 발췌문을 줄여 다시 시도하거나 직접 작성하세요.", 502)


@app.post("/api/create-form")
def create():
    token = access()
    if not token:
        return error("Google 계정을 다시 연결하세요. 입력한 내용은 그대로 남아 있어요.", 401)
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("reviewed") is not True:
        return error("미리보기에서 설문지를 확인하세요.")
    try:
        survey = validate(data)
    except ValueError as exc:
        return error(str(exc))
    changes = updates(survey)
    headers = {"Authorization": "Bearer " + token}
    try:
        resp = requests.post(FORMS, params={"unpublished": "true"}, headers=headers,
                             json={"info": {"title": survey["surveyTitle"]}}, timeout=(5, 15), allow_redirects=False)
        if resp.status_code == 401:
            session.clear()
            return error("로그인 시간이 지났어요. 다시 연결하세요.", 401)
        if resp.status_code == 403:
            return error("Google 설문지 권한이나 학교 계정의 사용 설정을 확인하세요.", 403)
        if resp.status_code != 200:
            raise ValueError()
        fid = resp.json()["formId"]
        if not re.fullmatch(r"[\w-]+", fid, re.ASCII):
            raise ValueError()
    except (requests.RequestException, KeyError, TypeError, ValueError):
        return error("생성 여부를 확인하지 못했어요. 다시 만들기 전에 Google 드라이브를 확인하세요.", 502)
    link = f"https://docs.google.com/forms/d/{fid}/edit"
    try:
        resp = requests.post(f"{FORMS}/{fid}:batchUpdate", json={"requests": changes}, headers=headers,
                             timeout=(5, 20), allow_redirects=False)
        if resp.status_code != 200:
            raise ValueError()
    except (requests.RequestException, ValueError):
        return error("설문지는 만들었지만 문항 저장 여부를 확인하지 못했어요. 새로 만들기 전에 편집 링크를 확인하세요.",
                     502, editUrl=link)
    return jsonify(editUrl=link)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", 5000)), debug=False)
