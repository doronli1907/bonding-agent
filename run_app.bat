@echo off
cd /d "%~dp0"
for %%D in ("%USERPROFILE%\anaconda3" "%USERPROFILE%\miniconda3" "%LOCALAPPDATA%\anaconda3" "%PROGRAMDATA%\anaconda3" "%PROGRAMDATA%\miniconda3") do (
  if exist "%%~D\Scripts\activate.bat" (
    call "%%~D\Scripts\activate.bat"
    goto run
  )
)
:run
python --version || (echo Python was not found. Install Anaconda and try again. & pause & exit /b 1)
python -m pip install -q -r requirements.txt
start "" cmd /c "timeout /t 6 >nul & start http://localhost:8501"
python -m streamlit run app.py --server.headless true --server.port 8501 --browser.gatherUsageStats false
pause
