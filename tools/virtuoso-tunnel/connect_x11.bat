@echo off
chcp 65001 >nul
title PA_-D College Server - Virtuoso over X11
setlocal
set "TARGET_IP=%~1"
if "%TARGET_IP%"=="" set "TARGET_IP=172.16.108.251"
set "TARGET_USER=yjs26216899"
set "SSH_CFG=%~dp0ssh_config"

set "B=%APPDATA%\MobaXterm\slash\mx86_64b\bin"
tasklist /fi "imagename eq XWin.exe" 2>nul | find /i "XWin.exe" >nul
if errorlevel 1 (
  if exist "%B%\XWin.exe" (
    echo 正在启动 MobaXterm 独立 X server（display :1，端口 6001）...
    start "MobaXterm X server" "%B%\XWin.exe" :1 -multiwindow -clipboard -ac -listen tcp
    timeout /t 4 >nul
  ) else (
    echo [提示] 未检测到 MobaXterm XWin.exe，请确保已手动启动 X Server（如 MobaXterm / VcXsrv）。
  )
)
echo.
echo ============================================================
echo  目标服务器: %TARGET_USER%@%TARGET_IP%
echo  登录后，在服务器提示符下依次输入：
echo      source /etc/env/icfb
echo      export DISPLAY=localhost:1.0
echo      cd ~/workspace
echo      virtuoso ^&
echo ============================================================
echo.
ssh -F "%SSH_CFG%" -o ServerAliveInterval=30 -R 6001:127.0.0.1:6001 %TARGET_USER%@%TARGET_IP%
echo.
pause
