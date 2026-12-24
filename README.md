# 설문 편집실 · PDF 문항 분석 및 폼 생성기

교사가 PDF나 텍스트에서 원문을 확인하고 Google 설문지를 만드는 웹앱입니다. 원문 파일은 브라우저에서 읽습니다. 학생 정보와 답안이 없는 자료만 사용하세요.

## 사용 방법

1. 예시를 열거나 새 설문을 만듭니다. PDF 또는 TXT를 열어 필요한 부분만 남기세요. 스캔본은 먼저 글자를 인식해야 합니다.
2. 문항을 직접 작성하거나 Google 연결 후 발췌문을 확인하고 GPT에 정리를 요청합니다. 직접 편집과 파일 저장에는 로그인과 AI 연결이 필요 없습니다.
3. 문항 유형과 원문 번호, 필수 응답, 보기를 확인하세요. 객관식과 체크박스의 기타 입력, 단답·장문형, 드롭다운, 선형 척도와 두 종류의 그리드를 지원합니다. 그리드는 원문의 행·열을 유지하며 3·5·7열 숫자 보기도 만들 수 있습니다.
4. 파일 저장으로 설문지 JSON을 내려받으면 다시 불러와 편집할 수 있습니다. 발췌문과 PDF는 포함하지 않습니다.
5. 미리보기에서 문항을 대조한 뒤 Google에 설문지 초안을 만듭니다. 응답 수집과 공개 설정은 Google 설문지에서 확인하세요. 생성 도중 연결이 끊기면 드라이브를 먼저 확인하세요.

## 로컬 실행

Python 3.12에서 확인했습니다. 가상환경을 활성화한 뒤 실행합니다.

```sh
python -m pip install -r requirements.txt
python app.py
```

브라우저에서 http://localhost:5000 을 엽니다. 테스트는 별도로 pytest를 설치한 뒤 `python -m pytest -q`로 실행합니다. 외부 API는 모의 응답으로 검사합니다.

## 선택 기능과 환경 변수

| 변수 | 설정 |
|---|---|
| SECRET_KEY | 서버에서만 사용하는 안정적인 무작위 비밀값. 배포 환경에서 Google 연결을 사용하려면 최소 32자 |
| GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET | Google Cloud의 웹 애플리케이션용 OAuth 클라이언트 |
| GOOGLE_REDIRECT_URI | 배포 주소 뒤에 `/auth/google/callback`을 붙인 HTTPS 주소. Google에 같은 주소를 등록합니다. |
| OPENAI_API_KEY | 선택 사항. 서버의 GPT-4.1 mini 분석 요청에만 사용합니다. 미설정 시 AI 전송을 하지 않습니다. |

서버의 환경 변수로 설정하세요. 브라우저 코드나 저장소에 키를 넣지 마세요. Google 계정 연결에는 Forms API를 사용하며, `forms.body` 권한만 요청합니다. 인증 정보를 담은 세션 쿠키는 최대 한 시간 동안 사용합니다. AI는 교사가 선택한 글만 OpenAI Responses API에 보내며 `store: false`로 요청합니다. 설문지 생성은 검토를 마친 설문 제목·설명·문항만 사용합니다.

## 배포 확인

- [Vercel 배포](VERCEL_DEPLOY.md)와 [Google OAuth 설정](GOOGLE_OAUTH_SETUP.md)을 확인하세요.
- 개인정보처리방침은 `/privacy.html`, 이용약관과 학교 제출용 자료는 `/terms.html#school`에 있습니다.
- PDF.js의 코드와 문자 매핑 자료는 [PDF.js 라이선스](static/pdf/LICENSE)와 [CMap 라이선스](static/pdf/cmaps/LICENSE)를 따릅니다.

## 라이선스

MIT
