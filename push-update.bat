@echo off
REM Double-click to commit and push changes in this folder.
REM First run: turns the folder into a git repo linked to marzlo/Personal-dashboard.
cd /d "%~dp0"
if not exist .git (
  git init -b main
  git remote add origin https://github.com/marzlo/Personal-dashboard.git
)
git add -A
git commit -m "Update Personal dashboard (%date% %time%)"
git ls-remote --exit-code --heads origin main >nul 2>&1
if not errorlevel 1 (
  git pull --rebase origin main
  if errorlevel 1 (
    echo *** The rebase stopped. Tell Claude what this window says.
    pause
    exit /b 1
  )
)
git push -u origin main
echo Done.
pause
