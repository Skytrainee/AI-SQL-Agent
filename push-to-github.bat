@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在推送到 origin main ...
git push -u origin main
if errorlevel 1 (
 echo.
  echo 若出现 403：请在 GitHub 生成 Personal Access Token（repo 权限），
  echo 推送时密码处粘贴 Token；或在「凭据管理器」中删除 github.com 的旧密码后重试。
 pause
  exit /b 1
)
echo 推送成功。仓库: https://github.com/Skytrainee/AI-SQL-Agent
pause
