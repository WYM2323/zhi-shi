@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 智食 饮食健康管理（局域网手机版）

rem 优先使用已配置好的 conda 环境，其次系统 python
set "PYTHON=D:\install\anaconda3\envs\omnifood8k\python.exe"
if exist "%PYTHON%" goto :launch
where python >nul 2>nul
if %errorlevel%==0 ( set "PYTHON=python" & goto :launch )

echo [错误] 未找到 Python 环境。
echo 请安装 Anaconda 并创建 omnifood8k 环境（见 webapp\requirements.txt），
echo 或修改启动脚本第一行的 PYTHON 路径。
pause
exit /b 1

:launch
"%PYTHON%" webapp\launcher.py --host 0.0.0.0 %*
pause
