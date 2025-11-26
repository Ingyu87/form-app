# GitHub 및 Vercel 배포 가이드

이 가이드에 따라 GitHub에 코드를 올리고 Vercel로 배포하세요.

## 📦 1단계: GitHub Repository 생성

### 방법 A: GitHub 웹사이트에서 생성

1. [GitHub](https://github.com)에 로그인
2. 우측 상단의 **"+"** 버튼 클릭 → **"New repository"** 선택
3. 다음 정보 입력:
   - **Repository name**: `form-app` (또는 원하는 이름)
   - **Description**: "PDF to Google Form converter"
   - **Visibility**: Public 또는 Private 선택
   - **⚠️ 중요**: "Initialize this repository with a README"는 **체크하지 마세요** (이미 README가 있음)
4. **"Create repository"** 클릭

### 방법 B: GitHub CLI 사용 (설치되어 있다면)

```bash
gh repo create form-app --public --source=. --remote=origin --push
```

## 🔗 2단계: 로컬 저장소를 GitHub에 연결

GitHub repository 생성 후 표시되는 명령어를 복사하여 실행하세요.

일반적으로 다음과 같은 명령어가 표시됩니다:

```bash
git remote add origin https://github.com/YOUR_USERNAME/form-app.git
git branch -M main
git push -u origin main
```

⚠️ **주의**: 
- `YOUR_USERNAME`을 본인의 GitHub 사용자명으로 변경하세요
- GitHub에서 기본 브랜치가 `main`인 경우 `master`를 `main`으로 변경해야 할 수 있습니다

### 브랜치 이름 변경 (필요한 경우)

```bash
git branch -M main
```

## 📤 3단계: 코드 푸시

```bash
git remote add origin https://github.com/YOUR_USERNAME/form-app.git
git push -u origin main
```

또는 이미 remote가 추가되어 있다면:

```bash
git push -u origin main
```

## 🚀 4단계: Vercel 배포

### 방법 A: Vercel 웹사이트에서 배포 (권장)

1. [Vercel](https://vercel.com)에 로그인 (GitHub 계정으로 로그인 권장)
2. **"Add New..."** → **"Project"** 클릭
3. **"Import Git Repository"** 섹션에서 방금 생성한 GitHub repository 선택
4. **"Import"** 클릭
5. 프로젝트 설정:
   - **Framework Preset**: Vercel이 자동 감지 (Flask/Python)
   - **Root Directory**: `./` (기본값)
   - **Build Command**: 비워두기 (필요 없음)
   - **Output Directory**: 비워두기 (필요 없음)
6. **"Environment Variables"** 섹션으로 이동하여 다음 변수 추가:

   ```
   SECRET_KEY=여기에_랜덤_문자열_입력 (예: python -c "import secrets; print(secrets.token_hex(32))")
   GOOGLE_CLIENT_ID=YOUR_CLIENT_ID (Google Cloud Console에서 확인)
   GOOGLE_CLIENT_SECRET=YOUR_CLIENT_SECRET (Google Cloud Console에서 확인)
   GEMINI_API_KEY=YOUR_GEMINI_API_KEY (선택사항, Google AI Studio에서 발급)
   GOOGLE_REDIRECT_URI=https://YOUR_VERCEL_APP.vercel.app/auth/google/callback
   FLASK_ENV=production
   ```

   ⚠️ **중요**: 
   - `GOOGLE_REDIRECT_URI`는 배포 후 실제 도메인으로 변경해야 합니다
   - `SECRET_KEY`는 랜덤 문자열을 생성하세요 (예: `openssl rand -hex 32`)

7. **"Deploy"** 클릭

### 방법 B: Vercel CLI 사용

```bash
# Vercel CLI 설치 (없는 경우)
npm i -g vercel

# Vercel 로그인
vercel login

# 프로젝트 배포
vercel

# 환경 변수 설정 (대화형으로 진행)
vercel env add SECRET_KEY
vercel env add GOOGLE_CLIENT_ID
vercel env add GOOGLE_CLIENT_SECRET
vercel env add GEMINI_API_KEY
vercel env add GOOGLE_REDIRECT_URI
vercel env add FLASK_ENV

# 프로덕션 배포
vercel --prod
```

## 🔧 5단계: Google Cloud Console 설정

Vercel 배포 후 **반드시** 다음을 설정해야 합니다:

### 1. 리디렉션 URI 추가

1. [Google Cloud Console](https://console.cloud.google.com/) 접속
2. **APIs & Services** → **Credentials** 클릭
3. OAuth 2.0 Client ID 클릭
4. **"Authorized redirect URIs"**에 다음 추가:
   ```
   https://YOUR_VERCEL_APP.vercel.app/auth/google/callback
   ```
   (실제 Vercel 배포 도메인으로 변경)
5. **"Save"** 클릭

### 2. 환경 변수 업데이트

Vercel 대시보드에서 `GOOGLE_REDIRECT_URI` 환경 변수를 실제 배포된 URL로 업데이트:
```
GOOGLE_REDIRECT_URI=https://YOUR_VERCEL_APP.vercel.app/auth/google/callback
```

그 다음 **Vercel에서 재배포**해야 변경사항이 적용됩니다.

## ✅ 배포 확인

1. Vercel 대시보드에서 배포 상태 확인
2. 배포된 URL로 접속하여 앱이 정상 작동하는지 확인
3. Google 로그인 테스트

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
- `requirements.txt`에 모든 의존성이 포함되어 있는지 확인
- Vercel 빌드 로그 확인

### OAuth 리디렉션 오류
- Google Cloud Console의 리디렉션 URI가 정확한지 확인
- Vercel 환경 변수 `GOOGLE_REDIRECT_URI`가 올바른지 확인

### 환경 변수 인식 안 됨
- Vercel 대시보드에서 환경 변수가 제대로 설정되었는지 확인
- 환경 변수 변경 후 재배포 필요







