# 운영 환경 확인

배포용 환경 변수와 Google 리디렉션 주소는 [설정 안내](README.md#선택-기능과-환경-변수)를 따릅니다. 연결 대상 도메인과 로그인 가능 대상은 운영자가 Google Cloud에서 확인합니다.

- 홈페이지는 앱의 배포 주소, 개인정보처리방침은 배포 주소의 `/privacy.html`, 이용약관은 `/terms.html`을 등록합니다. 교사에게 제공할 학운위 자료는 `/terms.html#school`에서 내려받을 수 있습니다.
- 요청 권한은 `https://www.googleapis.com/auth/forms.body`입니다. OAuth 동의 화면에 사용하는 기능과 권한을 정확히 설명합니다.
- 접근을 허용할 사용자 범위와 Google의 검토 요구 사항을 확인합니다. 테스트용 앱인 경우 허용된 계정으로 시험합니다.
- 실제 교육 자료를 넣기 전에 앱의 개인정보 처리 안내와 학교의 이용 절차를 확인합니다. 문항 변환에 응답자 정보나 답안은 필요하지 않습니다.
- 교사 계정에 만든 설문지는 앱에서 연결을 해제해도 남습니다. 삭제나 공개 설정 변경은 Google 드라이브 또는 Google 설문지에서 진행합니다.

[Google OAuth 웹 서버 안내](https://developers.google.com/identity/protocols/oauth2/web-server) · [설문지 생성](https://developers.google.com/workspace/forms/api/reference/rest/v1/forms/create) · [문항 추가](https://developers.google.com/workspace/forms/api/reference/rest/v1/forms/batchUpdate)
