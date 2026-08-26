"""临时辅助：向分发包写入启动/安装脚本与使用说明（CRLF + UTF-8）。"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "饮食健康管理系统")

BAT_RUN = r'''@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 智食 饮食健康管理
set "PYTHON="
for %%P in (
  "%USERPROFILE%\anaconda3\envs\omnifood8k\python.exe"
  "%USERPROFILE%\miniconda3\envs\omnifood8k\python.exe"
  "D:\install\anaconda3\envs\omnifood8k\python.exe"
  "C:\ProgramData\anaconda3\envs\omnifood8k\python.exe"
) do if not defined PYTHON if exist "%%~P" set "PYTHON=%%~P"
if defined PYTHON goto :launch
where python >nul 2>nul
if %errorlevel%==0 ( set "PYTHON=python" & goto :launch )
echo [提示] 未找到 omnifood8k 环境。
echo        请先双击运行「安装环境.bat」完成环境安装，然后重试。
pause
exit /b 1
:launch
"%PYTHON%" webapp\launcher.py %*
pause
'''

BAT_INSTALL = r'''@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 安装环境 智食
where conda >nul 2>nul
if errorlevel 1 (
  echo [提示] 未找到 conda，请先安装 Anaconda 或 Miniconda：
  echo        https://www.anaconda.com/download
  echo        安装完成后重新运行本脚本。
  pause
  exit /b 1
)
echo [1/3] 创建环境 omnifood8k（Python 3.10）...
call conda create -n omnifood8k python=3.10 -y
echo [2/3] 安装 PyTorch（CUDA 12.8，需 NVIDIA 显卡）...
call conda run -n omnifood8k pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
echo [3/3] 安装其余依赖（国内镜像）...
call conda run -n omnifood8k conda install -c conda-forge pytorch_wavelets -y
call conda run -n omnifood8k pip install -r webapp\requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
echo.
echo ============================================
echo  环境安装完成！现在双击「启动应用.bat」即可使用。
echo ============================================
pause
'''

README = '''智食 · 饮食健康管理（分享版）
================================

■ 这是什么
  上传一餐食物照片 → 自动估算热量/蛋白质/脂肪/碳水 → 与目标（增肌/减脂/均衡）对比
  → 指出偏高项并给出建议；记录三餐、查看历史、保存每日成果。

■ 使用前的要求（重要）
  1. Windows 10/11；
  2. NVIDIA 显卡（支持 CUDA 12.8，如 RTX 30/40/50 系）；没有显卡也能跑，但估算很慢（几分钟一张）；
  3. 需要联网安装一次依赖（约 2.5GB，仅第一次）。

■ 三步开始使用
  第一步：安装 Anaconda 或 Miniconda（若已安装可跳过）：
          https://www.anaconda.com/download
  第二步：双击运行「安装环境.bat」，等待安装完成（自动创建环境并下载依赖）。
  第三步：双击「启动应用.bat」，稍等 1-2 分钟，浏览器会自动打开页面。

■ 常见问题
  - 双击「启动应用.bat」提示找不到环境 → 先完成第二步。
  - 估算很慢/卡住 → 首次计算需加载 4.6GB 模型（约 1-2 分钟），之后单张约 5-10 秒；
    若长期极慢，请确认 NVIDIA 驱动与显卡。
  - 上传自定义照片误差偏大 → 模型基于数据集训练，随手拍的照片可能不准（已知限制）。

■ 数据说明
  打卡记录保存在本文件夹 data\diet_manager.db（重启不丢失；删除该文件即清空数据）。
  健康建议仅供参考，不作为医学依据。

■ 文件结构（简要）
  webapp\            后端服务 + 前端页面
  diet_manager\      核心逻辑（估算/对比/记录）
  demo\  vendor\     模型代码与深度模型
  vendor\weights\    模型权重（约 4.6GB，请勿删除）
'''


def write(name, text):
    with open(os.path.join(DST, name), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    print("written", name)


if __name__ == "__main__":
    write("启动应用.bat", BAT_RUN)
    write("安装环境.bat", BAT_INSTALL)
    write("使用说明.txt", README)
