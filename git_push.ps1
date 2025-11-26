# GitHub에 푸시하는 스크립트
# 사용법: .\git_push.ps1

Write-Host "GitHub Repository URL을 입력하세요 (예: https://github.com/username/form-app.git):" -ForegroundColor Yellow
$repoUrl = Read-Host

if ($repoUrl -match "https://github.com/([^/]+)/([^/]+)\.git") {
    Write-Host "`n원격 저장소 추가 중..." -ForegroundColor Green
    git remote add origin $repoUrl
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "브랜치 이름 변경 중 (master -> main)..." -ForegroundColor Green
        git branch -M main
        
        Write-Host "`nGitHub에 푸시 중..." -ForegroundColor Green
        Write-Host "사용자 인증이 필요할 수 있습니다." -ForegroundColor Yellow
        git push -u origin main
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "`n✅ 성공적으로 푸시되었습니다!" -ForegroundColor Green
            Write-Host "GitHub 웹사이트에서 확인하세요: $repoUrl" -ForegroundColor Cyan
        } else {
            Write-Host "`n❌ 푸시 실패. GitHub 인증 정보를 확인하세요." -ForegroundColor Red
        }
    } else {
        Write-Host "`n❌ 원격 저장소 추가 실패. 이미 추가되어 있을 수 있습니다." -ForegroundColor Red
        Write-Host "기존 원격 저장소를 확인하려면: git remote -v" -ForegroundColor Yellow
    }
} else {
    Write-Host "`n❌ 잘못된 URL 형식입니다." -ForegroundColor Red
    Write-Host "올바른 형식: https://github.com/username/repository.git" -ForegroundColor Yellow
}

