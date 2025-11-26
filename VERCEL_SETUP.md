# Vercel 배포 빠른 가이드

✅ **GitHub 푸시 완료!** 이제 Vercel로 배포하세요.

## 🚀 Vercel 배포 단계

### 1단계: Vercel 계정 만들기
1. [Vercel](https://vercel.com) 접속
2. **"Sign Up"** 클릭
3. **"Continue with GitHub"** 선택 (GitHub 계정으로 로그인)

### 2단계: 프로젝트 Import
1. Vercel 대시보드에서 **"Add New..."** → **"Project"** 클릭
2. **"Import Git Repository"** 섹션에서 `Ingyu87/form-app` 찾아서 선택
3. **"Import"** 클릭

### 3단계: 프로젝트 설정

#### Framework Settings
- **Framework Preset**: Vercel이 자동으로 감지 (Python/Flask로 표시될 것)
- **Root Directory**: `./` (기본값 유지)
- **Build Command**: 비워두기
- **Output Directory**: 비워두기

#### ⚠️ **중요: Environment Variables 추가**

**"Environment Variables"** 섹션을 클릭하고 다음 변수들을 추가하세요:

| 변수 이름 | 값 | 설명 |
|---------|-----|------|
| `SECRET_KEY` | 랜덤 문자열 | Flask 세션 암호화용 (아래 참고) |
| `GOOGLE_CLIENT_ID` | `YOUR_CLIENT_ID` | Google OAuth 클라이언트 ID (Google Cloud Console에서 확인) |
| `GOOGLE_CLIENT_SECRET` | `YOUR_CLIENT_SECRET` | Google OAuth 클라이언트 시크릿 (Google Cloud Console에서 확인) |
| `GEMINI_API_KEY` | `YOUR_GEMINI_API_KEY` | Google Gemini API 키 (선택사항, Google AI Studio에서 발급) |
| `GOOGLE_REDIRECT_URI` | `https://YOUR_APP.vercel.app_IN/auth/google/callback` | **배포 후 실제 URL로 변경 필요!** |
| `FLASK_ENV` | `production` | Flask 환경 설정 |

#### SECRET_KEY 생성 방법

터미널에서 다음 명령어 실행:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

또는 PowerShell에서:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

출력된 문자열을 `SECRET_KEY` 값으로 사용하세요.

### 4단계: Deploy 클릭
모든 환경 변수를 추가한 후 **"Deploy"** 버튼 클릭

### 5단계: 배포 완료 후 설정

배포가 완료되면 Vercel이 다음과 같은 URL을 제공합니다:
```
https://form-app-xxxxx.vercel.app
```

#### ⚠️ **반드시 해야 할 작업:**

1. **Vercel 환경 변수 업데이트**
   - Vercel 대시보드 → 프로젝트 → Settings → Environment Variables
   - `GOOGLE_REDIRECT_URI` 값을 실제 배포 URL로 업데이트:
     ```
     https://form-app-xxxxx.vercel.app/auth/google/callback
     ```
   - **"Redeploy"** 클릭하여 재배포

2. **Google Cloud Console 리디렉션 URI 추가**
   - [Google Cloud Console](https://console.cloud.google.com/) 접속
   - **APIs & Services** → **Credentials** 클릭
   - OAuth 2.0 Client ID 클릭
   - **"Authorized redirect URIs"**에 다음 추가:
     ```
     https://form-app-xxxxx.vercel.app/auth/google/callback
     ```
   - **"Save"** 클릭

## ✅ 배포 확인

1. 배포된 URL로 접속
2. "Google로 로그인" 버튼 클릭하여 로그인 테스트
3. PDF 업로드 및 Google Form 생성 테스트

## 🔄 업데이트 배포

코드를 수정하고 배포하려면:

```bash
git add .
git commit -m "업데이트 내용"
git push
```

Vercel이 자동으로 GitHub 푸시를 감지하여 재배포합니다!

## ❗ 문제 해결

### "Module not found" 오류
- `requirements.txt` 확인
- Vercel 빌드 로그에서 누락된 패키지 확인

### OAuth 오류 (리디렉션 불일치)
- Google Cloud Console의 리디렉션 URI 확인
- Vercel 환경 변수 `GOOGLE_REDIRECT_URI` 확인
- 둘 다 정확히 일치해야 함

### 환경 변수 인식 안 됨
- 환경 변수 추가 후 재배포 필요
- 변수 이름 오타 확인

## 📚 추가 자료

- [Vercel 공식 문서](https://vercel.com/docs)
- [Flask 배포 가이드](https://vercel.com/docs/frameworks/python)
- 자세한 가이드: `VERCEL_DEPLOY.md` 참고







