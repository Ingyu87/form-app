# 빠른 배포 가이드 (수동 방법)

GitHub CLI 로그인이 어려운 경우 이 방법을 사용하세요.

## 🚀 1단계: GitHub 웹에서 Repository 생성

1. 브라우저에서 [GitHub](https://github.com) 접속 및 로그인
2. 우측 상단의 **"+"** 버튼 클릭 → **"New repository"** 선택
3. 다음 정보 입력:
   - **Repository name**: `form-app` (또는 원하는 이름)
   - **Description**: "PDF to Google Form converter"
   - **Visibility**: Public 또는 Private 선택
   - ⚠️ **중요**: "Initialize this repository with a README"는 **체크하지 마세요**
4. **"Create repository"** 클릭

## 📤 2단계: Git 명령어로 연결 및 푸시

Repository 생성 후 GitHub에서 보여주는 다음 명령어를 실행하세요:

```bash
git remote add origin https://github.com/YOUR_USERNAME/form-app.git
git branch -M main
git push -u origin main
```

⚠️ **주의**: `YOUR_USERNAME`을 본인의 GitHub 사용자명으로 변경하세요!

## ✅ 확인

GitHub 웹사이트에서 파일들이 올라갔는지 확인하세요.

## 🎯 다음 단계: Vercel 배포

이제 `GITHUB_DEPLOY.md` 파일의 "4단계: Vercel 배포" 섹션을 따라 진행하세요!







