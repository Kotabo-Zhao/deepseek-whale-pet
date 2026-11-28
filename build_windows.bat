@echo off
chcp 65001 >nul
echo ====================================================
echo  DeepSeek 鲸鱼娘 Windows 11 桌面宠物 - 一键打包脚本
echo ====================================================

python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller

pyinstaller --noconfirm --clean deepseek_whale_pet.spec

if exist "dist\DeepSeekWhalePet.exe" (
    echo.
    echo [成功] 已生成 Windows 11 可执行文件: dist\DeepSeekWhalePet.exe
) else (
    echo.
    echo [失败] 未找到输出文件，请检查上方构建日志。
    exit /b 1
)
pause
