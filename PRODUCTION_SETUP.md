# 누구나 사용 가능하게 설정하기 - 완벽 가이드

현재 앱은 **Testing 모드**여서 테스트 사용자만 로그인할 수 있습니다. 누구나 사용하려면 **Production 모드**로 전환해야 합니다.

## 🚀 설정 방법 (단계별)

### 1단계: Privacy Policy 생성 (필수!)

**가장 먼저 해야 할 일입니다.** Privacy Policy 없이는 Production 모드로 전환할 수 없습니다.

#### 방법 A: GitHub Pages 사용 (추천)

1. GitHub repository 생성 (예: `ingyu87/privacy-policy`)
2. `index.html` 파일 생성:

```html
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <title>개인정보 처리방침 - PDF to Google Form</title>
</head>
<body>
    <h1>개인정보 처리방침</h1>
    <p><strong>최종 업데이트: 2024년 10월</strong></p>
    
    <h2>1. 수집하는 정보</h2>
    <p>본 서비스는 Google OAuth 2.0를 통해 다음 정보에 접근합니다:</p>
    <ul>
        <li>Google 계정 기본 정보 (이메일 주소)</li>
        <li>Google Forms 생성 권한</li>
    </ul>
    
    <h2>2. 정보 사용 목적</h2>
    <ul>
        <li>Google Forms API를 사용하여 사용자가 업로드한 PDF 설문지를 Google Form으로 변환</li>
        <li>인증 및 서비스 제공</li>
    </ul>
    
    <h2>3. 데이터 저장</h2>
    <p>본 서비스는 다음과 같이 데이터를 처리합니다:</p>
    <ul>
        <li><strong>서버 세션:</strong> 로그인 정보는 서버 세션에 임시 저장되며, 로그아웃 시 삭제됩니다.</li>
        <li><strong>PDF 파일:</strong> 브라우저에서만 처리되며 서버로 전송되지 않습니다.</li>
        <li><strong>생성된 Google Form:</strong> 사용자의 Google 계정에 저장됩니다.</li>
    </ul>
    
    <h2>4. Google API 사용</h2>
    <p>본 서비스는 다음 Google API를 사용합니다:</p>
    <ul>
        <li>Google Forms API (`https://www.googleapis.com/auth/forms.body`): Google Form 생성 및 수정</li>
    </ul>
    
    <h2>5. 쿠키 사용</h2>
    <p>인증을 위해 세션 쿠키를 사용합니다. 쿠키는 로그아웃 시 삭제됩니다.</p>
    
    <h2>6. 사용자 권리</h2>
    <ul>
        <li>언제든지 Google 계정에서 앱 권한을 취소할 수 있습니다.</li>
        <li>생성된 Google Form의 소유권은 사용자에게 있습니다.</li>
    </ul>
    
    <h2>7. 문의</h2>
    <p>개인정보 처리방침에 대한 질문이 있으시면 다음으로 연락해주세요:</p>
    <p>이메일: ingyu8705@gmail.com</p>
</body>
</html>
```

3. GitHub Pages 설정:
   - Repository Settings → Pages
   - Source: `main` 브랜치, `/root` 폴더
   - 저장 후 URL 확인 (예: `https://ingyu87.github.io/privacy-policy/`)

#### 방법 B: Google Sites 사용

1. [Google Sites](https://sites.google.com) 접속
2. 새 사이트 생성
3. Privacy Policy 내용 작성 (위 내용 참고)
4. 사이트 URL 확인 (예: `https://sites.google.com/view/form-app-privacy/home`)

#### 방법 C: 무료 생성 도구 사용

- [FreePrivacyPolicy](https://www.freeprivacypolicy.com/)
- [Privacy Policy Generator](https://www.privacypolicygenerator.info/)

### 2단계: Google Cloud Console 설정

1. [Google Cloud Console](https://console.cloud.google.com/) 접속
2. 프로젝트 선택
3. **APIs & Services** → **OAuth consent screen** 클릭

#### 필수 정보 입력:

**App information:**
- **App name**: `PDF to Google Form` (또는 원하는 이름)
- **User support email**: `ingyu8705@gmail.com`
- **App logo**: 선택사항 (업로드 가능)

**App domain:**
- **Application homepage link**: `https://form-app-sooty-seven.vercel.app`
- **Authorized domains**: `vercel.app` (자동 추가되거나 수동 추가)

**Developer contact information:**
- **Email addresses**: `ingyu8705@gmail.com`

**Scopes:**
- `https://www.googleapis.com/auth/forms.body` (이미 추가되어 있어야 함)

**Test users (임시):**
- 검토 완료 전까지 필요한 사용자 추가

### 3단계: Production 모드로 게시

1. OAuth consent screen 페이지에서 **"PUBLISH APP"** 버튼 클릭
2. 경고 메시지 확인 후 **"Confirm"** 클릭
3. Privacy Policy URL 입력 (1단계에서 생성한 URL)
4. **"SAVE AND CONTINUE"** 클릭

⚠️ **중요**: 이 시점부터 Google 검토가 시작됩니다!

### 4단계: 검토 상태 확인

**검토 전 (Unverified 상태):**
- 사용자는 "This app isn't verified" 경고를 보게 됩니다
- "Advanced" → "Go to PDF to Google Form (unsafe)" 클릭 시 사용 가능
- 일부 사용자는 보안 경고 때문에 사용을 꺼려할 수 있음

**검토 중:**
- Google이 앱을 검토합니다 (7-14일 소요)
- 이 기간 동안에도 "Advanced" 옵션으로 사용 가능

**검토 완료 (Verified 상태):**
- 경고 없이 모든 사용자에게 제공 가능
- 더 많은 사용자가 안심하고 사용 가능

## ⚠️ 주요 문제점과 해결책

### 문제 1: Privacy Policy 필요
**문제:**
- Production 모드 전환 시 Privacy Policy URL이 **필수**
- 없으면 전환 불가

**해결책:**
- 위의 "1단계"를 따라 Privacy Policy 생성
- GitHub Pages나 Google Sites 활용 (무료)

---

### 문제 2: Google 검토 시간
**문제:**
- 검토에 **7-14일** 소요
- 검토 중에는 "Unverified app" 경고 표시

**해결책:**
- **검토 중에도 사용 가능**: 사용자가 "Advanced" 클릭하면 사용 가능
- **검증 신청**: 더 빨리 승인받으려면 "Submit for verification" 클릭

---

### 문제 3: 사용자 신뢰도
**문제:**
- "Unverified app" 경고로 인해 사용자가 꺼려함
- 개인정보 보호에 대한 우려

**해결책:**
- 명확한 Privacy Policy 제공
- 앱의 목적과 기능을 투명하게 설명
- 지원 이메일 제공으로 신뢰성 향상

---

### 문제 4: 범위(Scope) 제한
**문제:**
- 민감한 범위 요청 시 추가 검토 필요
- 현재 사용 중인 `forms.body`는 비교적 제한적인 범위

**해결책:**
- ✅ 현재 범위(`forms.body`)는 문제 없음
- 추가 범위가 필요하면 검토 시간 증가 예상

---

### 문제 5: 테스트 사용자 제한
**문제:**
- Testing 모드에서는 최대 100명만 추가 가능
- 각 사용자를 수동으로 추가해야 함

**해결책:**
- Production 모드로 전환하면 제한 없음
- 자동으로 모든 사용자에게 제공

---

### 문제 6: 검토 거부 가능성
**문제:**
- Google이 검토를 거부할 수 있음
- 정보 부족 또는 정책 위반 시

**해결책:**
- Privacy Policy를 명확하게 작성
- 앱의 목적과 데이터 사용 방법을 상세히 설명
- 필요 시 다시 제출

---

### 문제 7: 검토 후 추가 요구사항
**문제:**
- 검토 중 추가 정보 요청 가능
- 보안 관행(Security practices) 설명 필요할 수 있음

**해결책:**
- 검토 요청 시 빠르게 응답
- 보안 조치를 문서화 (예: HTTPS 사용, 세션 암호화)

## 📋 체크리스트

### 필수 항목
- [ ] Privacy Policy 생성 및 URL 확보
- [ ] Google Cloud Console에 Privacy Policy URL 입력
- [ ] 앱 정보 모두 입력 (이름, 이메일, 도메인 등)
- [ ] Production 모드로 게시

### 권장 항목
- [ ] 앱 검증 신청 (Submit for verification)
- [ ] Terms of Service 작성 및 추가
- [ ] 앱 로고 추가 (선택사항)
- [ ] 지원 이메일 확인 가능하도록 설정

## 🎯 예상 타임라인

1. **Privacy Policy 생성**: 30분 - 1시간
2. **Production 모드 전환**: 5분
3. **검토 완료**: 7-14일 (검증 신청 시 더 빨라질 수 있음)
4. **모든 사용자에게 제공 시작**: 검토 완료 후 즉시

## 🔍 현재 상태 확인 방법

Google Cloud Console → OAuth consent screen에서 확인:
- **Publishing status**: 
  - "Testing" = 테스트 사용자만 가능
  - "In production" = 모든 사용자에게 제공 (검토 완료 후)

## 📚 참고 자료

- [Google OAuth 동의 화면 가이드](https://developers.google.com/identity/protocols/oauth2/policy)
- [앱 검증 가이드](https://support.google.com/cloud/answer/9110914)
- [Privacy Policy 요구사항](https://support.google.com/cloud/answer/10313155)

## 🆘 문제 발생 시

### "Publishing status: Testing"이 계속 표시되는 경우
- Privacy Policy가 입력되었는지 확인
- 모든 필수 필드가 채워졌는지 확인
- "PUBLISH APP" 버튼을 클릭했는지 확인

### 검토가 거부된 경우
- Google이 제공한 피드백 확인
- 부족한 정보 보완
- Privacy Policy 개선
- 다시 제출

---

**요약**: Privacy Policy 생성 → Production 모드 전환 → Google 검토 대기 (7-14일) → 완료!







