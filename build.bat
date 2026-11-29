@echo off
setlocal
echo [1/2] installing deps...
python -m pip install -r requirements.txt --quiet || goto :err
echo [2/2] building single-file exe...
python -m PyInstaller --noconfirm --onefile --name six-views ^
  --hidden-import assimp_py views.py || goto :err
echo.
echo Done: dist\six-views.exe
goto :eof

:err
echo Build failed.
exit /b 1
