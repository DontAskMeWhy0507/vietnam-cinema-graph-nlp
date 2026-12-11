@echo off
chcp 65001 >nul
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"
set "ROOT_DIR=%~dp0"
if "%ROOT_DIR:~-1%"=="\" set "ROOT_DIR=%ROOT_DIR:~0,-1%"
set "VENV_PY=%ROOT_DIR%\.venv\Scripts\python.exe"
set "NO_PROXY=127.0.0.1,localhost"
set "no_proxy=127.0.0.1,localhost"
set "PATH=%ROOT_DIR%\.venv\Scripts;%APPDATA%\uv\tools\google-colab-cli\Scripts;%USERPROFILE%\.local\bin;%PATH%"

echo ================================================================================
echo   NHOM 10 - UET VNU - DO AN CUOI KY PHAN TICH MANG XA HOI (SNA)
echo   CinemaPulse VN: Social Listening + GraphRAG Multi-hop + SLM Spark-X2.6-4B
echo ================================================================================
echo.

:: ---------------- 1. KIEM TRA & CHUAN BI MOI TRUONG .venv ----------------
call :ensure_venv
if errorlevel 1 (
    echo [LOI] Khong the chuan bi moi truong Python. Vui long kiem tra lai Python 3.10-3.12!
    if /I not "%~1"=="check" if /I not "%~1"=="test" pause
    exit /b 1
)

:: Ho tro tham so dong lenh nhanh:
::   demo_cuoi_ky.cmd [demo | web | test | colab | rebuild | check]
set "MODE=%~1"
if /I "%MODE%"=="check"   goto :mode_check
if /I "%MODE%"=="test"    goto :mode_test
if /I "%MODE%"=="web"     goto :mode_web_only
if /I "%MODE%"=="demo"    goto :mode_full_demo
if /I "%MODE%"=="colab"   goto :mode_colab
if /I "%MODE%"=="rebuild" goto :mode_rebuild

:: ---------------- 2. MENU LUA CHON (TU DONG DEMO SAU 5 GIAY) ----------------
echo Chon che do chay (Tu dong chon [1] Full Demo sau 5 giay...):
echo   [1] Full Demo (Kiem tra du lieu + Mo Slide PDF + Chay Web App + Mo Trinh duyet)
echo   [2] Chi chay Web App CinemaPulse VN + Mo Trinh duyet
echo   [3] Chay toan bo 230 bai kiem thu tu dong (pytest tests -q)
echo   [4] Bat SLM Spark-X2.6-4B tren Google Colab GPU (google-colab-cli)
echo   [5] Tai chay toan bo Pipeline (RSS, NER/RE, SNA, Bao cao PDF, Slide)
echo.
choice /C 12345 /T 5 /D 1 /N /M "Nhap lua chon [1-5]: "
set "PICK=%ERRORLEVEL%"

if "%PICK%"=="1" goto :mode_full_demo
if "%PICK%"=="2" goto :mode_web_only
if "%PICK%"=="3" goto :mode_test
if "%PICK%"=="4" goto :mode_colab
if "%PICK%"=="5" goto :mode_rebuild
goto :mode_full_demo

:: ============================================================================
:mode_full_demo
call :ensure_data
if errorlevel 1 exit /b 1
echo.
if exist "%ROOT_DIR%\reports\SLIDE_CUOI_KY_SNA_NHOM10.pdf" (
    echo [Demo] Dang mo Slide thuyet trinh PDF...
    start "" "%ROOT_DIR%\reports\SLIDE_CUOI_KY_SNA_NHOM10.pdf"
)
goto :start_webapp

:: ============================================================================
:mode_web_only
call :ensure_data
if errorlevel 1 exit /b 1
goto :start_webapp

:: ============================================================================
:mode_check
call :ensure_data
if errorlevel 1 exit /b 1
"%VENV_PY%" -c "import fastapi, uvicorn, sklearn, joblib, pymupdf, pptx, networkx, community; print('[OK] Tat ca thu vien cot loi da san sang trong .venv')"
if errorlevel 1 exit /b 1
echo [OK] Moi thu da san sang de Demo!
exit /b 0

:: ============================================================================
:mode_test
echo.
echo [Test] Dang chay toan bo bo kiem thu (pytest tests -q)...
"%VENV_PY%" -m pytest tests -q
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto :test_failed
echo.
echo [OK] Toan bo kiem thu da PASS 100%%!
if /I not "%~1"=="test" pause
exit /b 0

:test_failed
echo.
echo [LOI] Co test bi that bai (ma loi %RC%).
if /I not "%~1"=="test" pause
exit /b %RC%

:: ============================================================================
:mode_colab
echo.
echo [Colab SLM] Kiem tra cong cu google-colab-cli...
where colab >nul 2>&1
if errorlevel 1 (
    echo [!] Chua tim thay lenh 'colab' tren PATH.
    echo     Ban co the mo truc tiep Notebook 1-click tren trinh duyet:
    echo     %ROOT_DIR%\colab\Spark_X2_6_4B_Colab_Server.ipynb
    pause
    exit /b 1
)
echo [1] Kiem tra dang nhap Google Colab...
colab login
echo [2] Khoi tao may chu XHToken/Spark-X2.6-4B (4.1B) tren T4 GPU...
"%VENV_PY%" "%ROOT_DIR%\colab\deploy_colab_cli.py"
pause
exit /b %ERRORLEVEL%

:: ============================================================================
:mode_rebuild
echo.
echo [Pipeline] Dang chay lai toan bo quy trinh Cuoi ky SNA...
echo  1/7 Thu thap bao chi RSS ^& phan tich cam xuc...
"%VENV_PY%" "%ROOT_DIR%\src\final_news_collector.py" || goto :pipe_fail
echo  2/7 Huan luyen Hybrid NER ^& Entity Resolution...
"%VENV_PY%" "%ROOT_DIR%\src\final_ner_model.py" || goto :pipe_fail
echo  3/7 Huan luyen Supervised RE ^& xuat Do thi Tri thuc...
"%VENV_PY%" "%ROOT_DIR%\src\final_re_model.py" || goto :pipe_fail
echo  4/7 Danh gia chat luong 4 tru cot (PABAK ^& Kappa)...
"%VENV_PY%" "%ROOT_DIR%\src\final_quality_eval.py" || goto :pipe_fail
echo  5/7 Chay thuat toan SNA (Small-World, Ranking, Louvain, k-Core)...
"%VENV_PY%" "%ROOT_DIR%\src\final_sna_analysis.py" || goto :pipe_fail
echo  6/7 Xuat bieu do vector ^& bien dich Bao cao LaTeX PDF...
"%VENV_PY%" "%ROOT_DIR%\src\export_final_figures.py" || goto :pipe_fail
"%VENV_PY%" "%ROOT_DIR%\src\generate_final_latex_report.py" || goto :pipe_fail
if exist "%ROOT_DIR%\tools\tectonic\tectonic.exe" (
    "%ROOT_DIR%\tools\tectonic\tectonic.exe" -X compile "%ROOT_DIR%\reports\BAO_CAO_CUOI_KY_SNA.tex" --outdir "%ROOT_DIR%\reports" --reruns 2 || goto :pipe_fail
)
echo  7/7 Sinh Slide 20 trang PPTX + PDF...
"%VENV_PY%" "%ROOT_DIR%\src\generate_final_slides.py" || goto :pipe_fail
echo.
echo [OK] Hoan tat toan bo Pipeline!
pause
exit /b 0

:pipe_fail
echo [LOI] Pipeline gap su co tai buoc vua chay!
pause
exit /b 1

:: ============================================================================
:start_webapp
set "PORT=8010"
"%VENV_PY%" -c "import socket; chk=lambda p: (lambda s: (s.connect_ex(('127.0.0.1',p)), s.close())[0])(socket.socket()); print(next((p for p in range(8010,8026) if chk(p)!=0), 8010))" > "%TEMP%\cinemapulse_port.tmp" 2>nul
if exist "%TEMP%\cinemapulse_port.tmp" (
    set /p PORT=<"%TEMP%\cinemapulse_port.tmp"
    del /q "%TEMP%\cinemapulse_port.tmp" >nul 2>&1
)
echo.
echo [WebApp] Dang khoi dong may chu CinemaPulse VN tai http://127.0.0.1:%PORT% ...
if not defined SPARK_API_BASE goto :no_colab_url
echo [SLM] Da phat hien SPARK_API_BASE=%SPARK_API_BASE%
goto :after_slm_banner

:no_colab_url
echo [SLM] Chua bat Colab Tunnel: he thong YEU CAU ket noi ban hoan chinh Spark-X2.6-4B (KHONG tu dong Fallback khi chua xac nhan).
echo       (Hay bat Colab Notebook Spark_X2_6_4B_Colab_Server.ipynb roi dan URL vao Tab 5 Web UI; chi chay Fallback khi ban bam dong y)

:after_slm_banner
echo [Tip] Trinh duyet se TU DONG MO ngay khi may chu san sang. Nhan Ctrl+C de tat server.
echo.

:: Cho may chu tra loi 200 OK (bo qua proxy he thong) roi tu dong mo trinh duyet
if not "%CINEMAPULSE_NO_BROWSER%"=="1" start "" /B powershell -NoProfile -Command "$u='http://127.0.0.1:%PORT%'; $wc=New-Object System.Net.WebClient; $wc.Proxy=$null; for($i=0;$i -lt 70;$i++){try{$null=$wc.DownloadString($u+'/api/overview'); Start-Process $u; break}catch{Start-Sleep -Milliseconds 500}}"

"%VENV_PY%" -m uvicorn web_app:app --app-dir "%ROOT_DIR%\src" --host 127.0.0.1 --port %PORT%
exit /b %ERRORLEVEL%

:: ============================================================================
:ensure_venv
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import fastapi, uvicorn, sklearn, pymupdf, pptx" >nul 2>&1
    if not errorlevel 1 (
        echo [OK] Moi truong ao .venv san sang: %VENV_PY%
        exit /b 0
    )
    echo [Setup] .venv thieu thu vien, dang cai dat tu requirements.txt...
    "%VENV_PY%" -m pip install -r "%ROOT_DIR%\requirements.txt"
    exit /b %ERRORLEVEL%
)

echo [Setup] Chua co .venv: dang tim Python 3.10-3.12 de tao moi truong ao...
set "BASE_PY="
if exist "%APPDATA%\uv\python\cpython-3.12.13-windows-x86_64-none\python.exe" set "BASE_PY=%APPDATA%\uv\python\cpython-3.12.13-windows-x86_64-none\python.exe"
if not defined BASE_PY call :try_py_launcher -3.12
if not defined BASE_PY call :try_py_launcher -3.11
if not defined BASE_PY call :try_py_launcher -3.10
if not defined BASE_PY call :try_where_python
if not defined BASE_PY exit /b 1

echo [Setup] Dang tao .venv bang "%BASE_PY%"...
"%BASE_PY%" -m venv "%ROOT_DIR%\.venv" || exit /b 1
echo [Setup] Dang cai dat thu vien tu requirements.txt...
"%VENV_PY%" -m pip install -r "%ROOT_DIR%\requirements.txt"
exit /b %ERRORLEVEL%

:try_py_launcher
for /f "delims=" %%I in ('py %~1 -c "import sys; print(sys.executable if sys.version_info >= (3,10) else '')" 2^>nul') do (
    if not "%%~I"=="" set "BASE_PY=%%~I"
)
exit /b 0

:try_where_python
for /f "delims=" %%I in ('where python 2^>nul') do call :accept_py_path "%%~I"
exit /b 0

:accept_py_path
if defined BASE_PY exit /b 0
echo "%~1" | findstr /I "WindowsApps" >nul
if not errorlevel 1 exit /b 0
"%~1" -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if not errorlevel 1 set "BASE_PY=%~1"
exit /b 0

:: ============================================================================
:ensure_data
set "NEED_DATA=0"
if not exist "%ROOT_DIR%\data\enriched\vietnam_cinema_news.json" set "NEED_DATA=1"
if not exist "%ROOT_DIR%\data\enriched\enriched_nodes.csv" set "NEED_DATA=1"
if not exist "%ROOT_DIR%\data\enriched\enriched_edges.csv" set "NEED_DATA=1"
if not exist "%ROOT_DIR%\reports\final_sna_results.json" set "NEED_DATA=1"

if "%NEED_DATA%"=="0" (
    echo [OK] Du lieu Do thi Tri thuc lam giau ^& ket qua SNA da san sang.
    exit /b 0
)

echo [Setup] Phat hien thieu du lieu da xu ly: tu dong chay pipeline...
"%VENV_PY%" "%ROOT_DIR%\src\final_news_collector.py" || exit /b 1
"%VENV_PY%" "%ROOT_DIR%\src\final_ner_model.py" || exit /b 1
"%VENV_PY%" "%ROOT_DIR%\src\final_re_model.py" || exit /b 1
"%VENV_PY%" "%ROOT_DIR%\src\final_quality_eval.py" || exit /b 1
"%VENV_PY%" "%ROOT_DIR%\src\final_sna_analysis.py" || exit /b 1
exit /b 0
