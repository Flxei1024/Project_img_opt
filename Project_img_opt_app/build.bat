@echo off
chcp 65001 >nul
echo ================================================
echo   一键P图 - PyInstaller 打包脚本
echo ================================================
echo.

REM 检查 PyInstaller
python -c "import PyInstaller" 2>nul
if %errorlevel% neq 0 (
    echo [安装] PyInstaller...
    pip install pyinstaller
)

echo [清理] 旧的构建文件...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [打包] 正在构建 exe...
pyinstaller ^
    --onefile ^
    --name "一键P图" ^
    --add-data "templates;templates" ^
    --add-data "static;static" ^
    --hidden-import flask ^
    --hidden-import werkzeug ^
    --hidden-import jinja2 ^
    --hidden-import PIL ^
    --hidden-import PIL.Image ^
    --hidden-import numpy ^
    --hidden-import scipy ^
    --hidden-import scipy.ndimage ^
    --collect-all flask ^
    --collect-all PIL ^
    --collect-all numpy ^
    --collect-all scipy ^
    launcher.py

if %errorlevel% equ 0 (
    echo.
    echo ================================================
    echo   [成功] 打包完成！
    echo   输出文件: dist\一键P图.exe
    echo ================================================
) else (
    echo.
    echo [失败] 打包过程出错，请检查上方日志
)

pause
