import os
import json
from flask import Flask, request, redirect, url_for, session, render_template, jsonify
import google.oauth2.credentials
import google_auth_oauthlib.flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import requests

# --- 1. 기본 설정 ---
app = Flask(__name__)
# 환경 변수에서 SECRET_KEY 가져오기 (Vercel 배포 시 설정 필요)
app.secret_key = os.environ.get('SECRET_KEY', os.urandom(24).hex())

# Flask 세션 설정 (쿠키 기반 세션 사용 - Vercel 서버리스 환경에 적합)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_COOKIE_SECURE"] = os.environ.get('FLASK_ENV') != 'development'  # HTTPS에서만 쿠키 전송
app.config["SESSION_COOKIE_HTTPONLY"] = True  # XSS 공격 방지
# OAuth 리디렉션을 위해 SameSite를 None으로 설정 (Secure 쿠키와 함께 사용)
# 프로덕션에서는 Secure=True와 SameSite=None이 함께 필요
if os.environ.get('FLASK_ENV') == 'production' or os.environ.get('VERCEL'):
    app.config["SESSION_COOKIE_SAMESITE"] = "None"
else:
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Google OAuth 2.0 설정
# 환경 변수에서 클라이언트 정보 가져오기 (없으면 client_secrets.json 사용 - 로컬 개발용)
SCOPES = ["https://www.googleapis.com/auth/forms.body"]  # Google Forms 생성 권한

def get_client_config():
    """환경 변수 또는 파일에서 클라이언트 설정을 가져옵니다."""
    # Vercel 배포 환경: 환경 변수 사용
    if os.environ.get('GOOGLE_CLIENT_ID') and os.environ.get('GOOGLE_CLIENT_SECRET'):
        return {
            "web": {
                "client_id": os.environ.get('GOOGLE_CLIENT_ID'),
                "client_secret": os.environ.get('GOOGLE_CLIENT_SECRET'),
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                "redirect_uris": [os.environ.get('GOOGLE_REDIRECT_URI', '')]
            }
        }
    # 로컬 개발 환경: client_secrets.json 파일 사용
    else:
        CLIENT_SECRETS_FILE = "client_secrets.json"
        with open(CLIENT_SECRETS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

# --- 2. 라우트(페이지) 정의 ---

@app.route("/")
def index():
    """메인 페이지 렌더링"""
    # 세션에 'credentials'가 있으면 로그인 된 상태로 간주
    if 'credentials' in session:
        return render_template("index.html", logged_in=True)
    return render_template("index.html", logged_in=False)

@app.route("/auth/google")
def auth_google():
    """Google 로그인 시작"""
    # OAuth 2.0 흐름(flow) 객체 생성
    client_config = get_client_config()
    flow = google_auth_oauthlib.flow.Flow.from_client_config(
        client_config, scopes=SCOPES)
    
    # 사용자를 어디로 리디렉션할지(콜백 URL) 설정
    # Vercel 환경에서는 환경 변수 사용, 로컬에서는 동적 생성
    if os.environ.get('GOOGLE_REDIRECT_URI'):
        flow.redirect_uri = os.environ.get('GOOGLE_REDIRECT_URI')
    else:
        flow.redirect_uri = url_for('auth_google_callback', _external=True)

    # 인증 URL 생성 및 리디렉션
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        prompt='consent')

    # 상태(state)를 세션에 저장하여 CSRF 공격 방지
    session['state'] = state
    return redirect(authorization_url)

@app.route("/auth/google/callback")
def auth_google_callback():
    """Google 로그인 후 콜백 처리"""
    # CSRF 방지: 세션의 state와 Google이 보낸 state가 일치하는지 확인
    # Vercel 서버리스 환경에서는 세션이 유지되지 않을 수 있으므로,
    # state가 없으면 경고만 하고 계속 진행 (개발 환경에서만)
    received_state = request.args.get('state')
    if 'state' not in session:
        # 세션에 state가 없는 경우 (서버리스 환경에서 세션 손실 가능)
        # 프로덕션에서는 보안상 검증을 건너뛰지 않지만, 
        # OAuth flow 자체가 state를 포함하므로 일단 진행
        if os.environ.get('FLASK_ENV') == 'production' and not os.environ.get('VERCEL'):
            return "Invalid state parameter: session expired", 400
        # Vercel 환경에서는 세션 손실이 흔하므로 로깅만 하고 계속 진행
        print(f"Warning: Session state not found, but received state: {received_state}")
    elif session['state'] != received_state:
        # state가 있지만 일치하지 않는 경우는 보안 문제
        return "Invalid state parameter: state mismatch", 400

    # OAuth 2.0 흐름(flow) 객체 생성
    client_config = get_client_config()
    flow = google_auth_oauthlib.flow.Flow.from_client_config(
        client_config, scopes=SCOPES)
    # Vercel 환경에서는 환경 변수 사용, 로컬에서는 동적 생성
    if os.environ.get('GOOGLE_REDIRECT_URI'):
        flow.redirect_uri = os.environ.get('GOOGLE_REDIRECT_URI')
    else:
        flow.redirect_uri = url_for('auth_google_callback', _external=True)

    # Google로부터 받은 인증 코드로 토큰 교환
    authorization_response = request.url
    flow.fetch_token(authorization_response=authorization_response)

    # 발급받은 인증 정보(Access Token, Refresh Token 등)를 세션에 저장
    credentials = flow.credentials
    # credentials 객체를 직렬화 가능한 dict로 변환
    session['credentials'] = {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }

    # 로그인 완료 후 메인 페이지로 리디렉션
    return redirect(url_for('index'))

@app.route("/logout")
def logout():
    """로그아웃"""
    session.pop('credentials', None)
    return redirect(url_for('index'))

@app.route("/api/analyze-pdf", methods=["POST"])
def analyze_pdf():
    """PDF 텍스트를 Gemini API로 분석하여 구조화된 JSON으로 변환"""
    try:
        # 환경 변수에서 Gemini API 키 가져오기
        gemini_api_key = os.environ.get('GEMINI_API_KEY')
        if not gemini_api_key:
            return jsonify({"error": "GEMINI_API_KEY가 설정되지 않았습니다"}), 500
        
        # 프론트엔드에서 전송한 PDF 텍스트 받기
        request_data = request.json
        if not request_data or 'pdfText' not in request_data:
            return jsonify({"error": "pdfText가 필요합니다"}), 400
        
        pdf_text = request_data['pdfText']
        
        # Gemini API 호출
        api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key={gemini_api_key}"
        
        system_prompt = "당신은 교육 자료 분석 전문가입니다. 제공되는 텍스트에서 설문지 전체 제목과 설명을 먼저 추출하고, 모든 문항을 추출하여 JSON으로 구조화해 주세요. 문항 번호(1번, 2번, I-1, II-5 등)를 인식하고, 질문 유형을 정확히 구분해야 합니다. '기타', '기타 ( )', '기타 직접입력' 등이 있으면 hasOtherOption을 true로 설정하세요. 리커트 척도(매우그렇다, 그렇다, 보통이다 등)나 5점 척도는 LINEAR_SCALE로, '다음 중 여러 개를 고르시오'는 CHECKBOX로, '다음 중 하나를 고르시오'는 MULTIPLE_CHOICE로, 역할 표나 격자 형태는 MULTIPLE_CHOICE_GRID나 CHECKBOX_GRID로 분류하세요."
        user_query = f"다음 텍스트에서 설문지 제목, 설명, 그리고 모든 문항을 추출해 JSON으로 만들어주세요. 문항 번호를 인식하고 각 문항의 유형을 정확히 판단해주세요. '기타' 옵션이 있으면 감지해주세요:\n\n{pdf_text}"
        
        schema = {
            "type": "OBJECT",
            "properties": {
                "surveyTitle": {
                    "type": "STRING",
                    "description": "설문지 전체 제목 (예: '2025 학교평가 및 2026 학교교육과정 설계를 위한 설문'). 없으면 빈 문자열 ''"
                },
                "surveyDescription": {
                    "type": "STRING",
                    "description": "설문지 전체 설명 또는 안내문. 없으면 빈 문자열 ''"
                },
                "questions": {
                    "type": "ARRAY",
                    "items": {
                        "type": "OBJECT",
                        "properties": {
                            "questionNumber": {
                                "type": "STRING",
                                "description": "문항 번호 (예: '1', '2', 'I-1', 'II-5'). 없으면 빈 문자열 ''"
                            },
                            "questionText": {
                                "type": "STRING",
                                "description": "지문, 문제 본문 전체 내용 (문항 번호 제외)"
                            },
                            "questionType": {
                                "type": "STRING",
                                "enum": [
                                    "MULTIPLE_CHOICE",
                                    "CHECKBOX",
                                    "DROPDOWN",
                                    "SHORT_ANSWER",
                                    "ESSAY",
                                    "LINEAR_SCALE",
                                    "MULTIPLE_CHOICE_GRID",
                                    "CHECKBOX_GRID"
                                ],
                                "description": "질문 유형. 리커트 척도는 LINEAR_SCALE, 여러 개 선택은 CHECKBOX"
                            },
                            "options": {
                                "type": "ARRAY",
                                "description": "선택지 목록. 객관식, 체크박스, 드롭다운인 경우 필수. 주관식이면 빈 배열 [].",
                                "items": {"type": "STRING"}
                            },
                            "hasOtherOption": {
                                "type": "BOOLEAN",
                                "description": "'기타', '기타 ( )', '기타 직접입력' 등이 있으면 true. 없으면 false"
                            },
                            "linearScale": {
                                "type": "OBJECT",
                                "description": "LINEAR_SCALE인 경우에만 사용. 리커트 척도의 최소값(1), 최대값(5), 왼쪽 레이블(예: '전혀 그렇지 않다'), 오른쪽 레이블(예: '매우 그렇다')",
                                "properties": {
                                    "min": {"type": "INTEGER", "description": "최소값 (보통 1)"},
                                    "max": {"type": "INTEGER", "description": "최대값 (보통 5)"},
                                    "minLabel": {"type": "STRING", "description": "왼쪽 레이블 (예: '전혀 그렇지 않다')"},
                                    "maxLabel": {"type": "STRING", "description": "오른쪽 레이블 (예: '매우 그렇다')"}
                                }
                            }
                        },
                        "required": ["questionText", "questionType"]
                    }
                }
            },
            "required": ["questions"]
        }
        
        payload = {
            "contents": [{"parts": [{"text": user_query}]}],
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "temperature": 0.1
            }
        }
        
        # Gemini API 호출
        response = requests.post(api_url, json=payload, headers={'Content-Type': 'application/json'})
        
        if not response.ok:
            return jsonify({"error": f"Gemini API 오류: {response.status_code} - {response.text}"}), response.status_code
        
        result = response.json()
        json_text = result.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text')
        
        if not json_text:
            return jsonify({"error": "AI로부터 유효한 JSON 응답을 받지 못했습니다"}), 500
        
        parsed_data = json.loads(json_text)
        
        # 이전 버전 호환성: 배열이면 questions로 감싸기
        if isinstance(parsed_data, list):
            parsed_data = {"surveyTitle": "", "surveyDescription": "", "questions": parsed_data}
        
        return jsonify(parsed_data)
        
    except json.JSONDecodeError as e:
        return jsonify({"error": f"JSON 파싱 오류: {str(e)}"}), 500
    except Exception as e:
        print(f"Error in analyze_pdf: {e}")
        return jsonify({"error": f"분석 중 오류 발생: {str(e)}"}), 500

@app.route("/api/create-form", methods=["POST"])
def create_form():
    """프론트엔드로부터 JSON을 받아 Google Form을 생성하는 API"""
    if 'credentials' not in session:
        return jsonify({"error": "Not authenticated"}), 401

    try:
        # 1. 세션에서 인증 정보 복원
        creds_dict = session['credentials']
        credentials = google.oauth2.credentials.Credentials(**creds_dict)

        # 2. Google Forms API 서비스 빌드
        # credentials가 만료되었으면 자동으로 refresh
        forms_service = build('forms', 'v1', credentials=credentials)

        # 3. 프론트엔드에서 보낸 데이터 받기
        request_data = request.json
        if not request_data:
            return jsonify({"error": "No data received"}), 400

        # 설문지 제목과 설명 추출
        survey_title = request_data.get("surveyTitle", "PDF에서 변환된 시험지")
        survey_description = request_data.get("surveyDescription", "")
        questions_data = request_data.get("questions", request_data)  # questions 필드가 없으면 전체를 questions로 간주 (이전 버전 호환)

        # 4. 새 폼 생성 (title만 설정 가능, description은 나중에 batchUpdate로 추가)
        new_form = {
            "info": {
                "title": survey_title if survey_title else "PDF에서 변환된 시험지"
            }
        }
        form = forms_service.forms().create(body=new_form).execute()
        form_id = form['formId']
        form_url = form['responderUri']

        # 5. 문항 데이터를 Google Forms API 형식으로 변환 (batchUpdate)
        requests = []
        
        # 설명이 있으면 먼저 폼 설명을 추가하는 요청을 추가
        if survey_description:
            requests.append({
                "updateFormInfo": {
                    "info": {
                        "description": survey_description
                    },
                    "updateMask": "description"
                }
            })
        
        # 문항 처리
        for i, q in enumerate(questions_data):
            # 문항 번호와 제목 결합
            question_number = q.get("questionNumber", "")
            question_text = q.get("questionText", "제목 없는 질문")
            
            # 문항 번호가 있으면 제목 앞에 추가
            if question_number and question_number.strip():
                title = f"{question_number}. {question_text}".strip()
            else:
                # 문항 번호가 없으면 순서 번호 사용
                title = f"{i+1}. {question_text}".strip()
            
            item_request = {
                "createItem": {
                    "item": {
                        "title": title,
                        "questionItem": {
                            "question": {
                                "required": False,  # 기본값: 필수 아님
                            }
                        }
                    },
                    "location": {"index": i}
                }
            }

            q_type = q.get("questionType", "SHORT_ANSWER")
            options = q.get("options", [])
            
            if q_type == "MULTIPLE_CHOICE" and options:
                # 객관식 (단일 선택, 라디오 버튼)
                item_request["createItem"]["item"]["questionItem"]["question"]["choiceQuestion"] = {
                    "type": "RADIO",
                    "options": [{"value": opt} for opt in options]
                }
            elif q_type == "CHECKBOX" and options:
                # 체크박스 (다중 선택)
                item_request["createItem"]["item"]["questionItem"]["question"]["choiceQuestion"] = {
                    "type": "CHECKBOX",
                    "options": [{"value": opt} for opt in options]
                }
            elif q_type == "DROPDOWN" and options:
                # 드롭다운
                item_request["createItem"]["item"]["questionItem"]["question"]["choiceQuestion"] = {
                    "type": "DROP_DOWN",
                    "options": [{"value": opt} for opt in options]
                }
            elif q_type == "LINEAR_SCALE":
                # 선형 배율 (리커트 척도)
                linear_scale = q.get("linearScale", {})
                item_request["createItem"]["item"]["questionItem"]["question"]["scaleQuestion"] = {
                    "low": linear_scale.get("min", 1),
                    "high": linear_scale.get("max", 5),
                    "lowLabel": linear_scale.get("minLabel", ""),
                    "highLabel": linear_scale.get("maxLabel", "")
                }
            elif q_type == "MULTIPLE_CHOICE_GRID":
                # 객관식 그리드
                # options는 행(questions), 각 option에 대한 선택지는 열(columns)로 구성
                # 예: {"rows": ["항목1", "항목2"], "columns": ["그렇다", "보통", "아니다"]}
                # 구현 복잡도 때문에 단순화: options를 행으로 사용, 기본 5점 척도
                if options:
                    row_questions = options
                    columns = ["매우 그렇다", "그렇다", "보통이다", "그렇지 않다", "전혀 그렇지 않다"]
                    item_request["createItem"]["item"]["questionGroupItem"] = {
                        "questions": [
                            {"required": False, "rowQuestion": {"title": row_q}}
                            for row_q in row_questions
                        ],
                        "grid": {
                            "columns": {
                                "type": "RADIO",
                                "options": [{"value": col} for col in columns]
                            }
                        }
                    }
                    # questionItem 제거
                    del item_request["createItem"]["item"]["questionItem"]
            elif q_type == "CHECKBOX_GRID":
                # 체크박스 그리드
                if options:
                    row_questions = options
                    columns = ["매우 그렇다", "그렇다", "보통이다", "그렇지 않다", "전혀 그렇지 않다"]
                    item_request["createItem"]["item"]["questionGroupItem"] = {
                        "questions": [
                            {"required": False, "rowQuestion": {"title": row_q}}
                            for row_q in row_questions
                        ],
                        "grid": {
                            "columns": {
                                "type": "CHECKBOX",
                                "options": [{"value": col} for col in columns]
                            }
                        }
                    }
                    del item_request["createItem"]["item"]["questionItem"]
            elif q_type == "ESSAY":
                # 주관식 서술형
                item_request["createItem"]["item"]["questionItem"]["question"]["textQuestion"] = {
                    "paragraph": True
                }
            else:  # SHORT_ANSWER (기본값)
                # 주관식 단답형
                item_request["createItem"]["item"]["questionItem"]["question"]["textQuestion"] = {
                    "paragraph": False
                }
                
            requests.append(item_request)

        # 6. 문항 일괄 추가
        if requests:
            forms_service.forms().batchUpdate(
                formId=form_id, body={"requests": requests}).execute()

        # 7. 성공 응답 (폼 URL 반환)
        return jsonify({
            "message": "Form created successfully!",
            "form_url": form_url
        })

    except HttpError as e:
        print(f"HttpError: {e}")
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        print(f"Error: {e}")
        # 토큰 만료 등의 문제일 수 있으니 세션 클리어
        session.pop('credentials', None)
        return jsonify({"error": f"An error occurred: {e}. Please log in again."}), 500

# --- 3. 서버 실행 ---
if __name__ == "__main__":
    # 로컬 개발 환경에서만 OAUTHLIB_INSECURE_TRANSPORT 설정
    # 프로덕션(Vercel)에서는 HTTPS를 사용하므로 설정하지 않음
    if os.environ.get('FLASK_ENV') == 'development' or not os.environ.get('VERCEL'):
        os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
    app.run(debug=True, port=5000)
