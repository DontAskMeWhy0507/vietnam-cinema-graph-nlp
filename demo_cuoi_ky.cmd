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
echo   NHOM 10 - UET VNU - DEMO LIVE CINEMAPULSE VN (KET NOI TOAN BO TRUOC KHI MO WEB)
echo   Do thi Tri thuc + GraphRAG Multi-hop + Local SLM Spark-X2.6-1.7B (RTX 5060)
echo ================================================================================
echo.

:: Tham so tuy chon cho dev/test:
::   demo_cuoi_ky.cmd             -> Mac dinh: Kiem tra san sang -> Ket noi Colab SLM -> Xac minh -> Mo Web
::   demo_cuoi_ky.cmd check       -> Kiem tra moi truong & du lieu co san
::   demo_cuoi_ky.cmd test        -> Chay toan bo bo kiem thu pytest
::   demo_cuoi_ky.cmd colab       -> Chi ket noi/bat Live SLM tren Google Colab
::   demo_cuoi_ky.cmd web         -> Chay nhanh WebApp (khong tu goi Colab)
::   demo_cuoi_ky.cmd rebuild     -> Thu cong: chay lai pipeline du lieu, bao cao PDF & slide
set "MODE=%~1"
if /I "%MODE%"=="test"    goto :mode_test
if /I "%MODE%"=="check"   goto :mode_check
if /I "%MODE%"=="colab"   goto :mode_colab
if /I "%MODE%"=="web"     goto :mode_web_only
if /I "%MODE%"=="rebuild" goto :mode_rebuild

:: ============================================================================
:: LUONG MAC DINH: KET NOI MOI THU TRUOC KHI MO WEB (KHONG MO/SINH SLIDE)
:: ============================================================================
echo [Buoc 1/4] Kiem tra moi truong ao .venv...
call :ensure_venv
if errorlevel 1 goto :venv_fail
goto :venv_ok
:venv_fail
echo [LOI] Khong the chuan bi moi truong Python (.venv).
pause
exit /b 1
:venv_ok

echo.
echo [Buoc 2/4] Kiem tra du lieu Do thi Tri thuc ^& mo hinh co san (khong sinh lai slide/bao cao)...
call :verify_prebuilt_assets
if errorlevel 1 (
    echo [LOI] Thieu du lieu da build san. Hay khoi phuc du lieu hoac chay: demo_cuoi_ky.cmd rebuild
    pause
    exit /b 1
)

echo.
echo [Buoc 3/4] Ket noi ^& xac minh Live SLM cuc bo (Spark-X2.6-1.7B tren GPU RTX 5060)...
set "ALLOW_NO_SLM=0"
:slm_connect_loop
"%VENV_PY%" "%ROOT_DIR%\src\local_slm_runner.py" --ensure-running
if not errorlevel 1 goto :slm_ready

echo.
echo [CANH BAO] Chua bat duoc Local SLM (RTX 5060).
echo     Chon cach xu ly (KHONG tu dong Fallback khi chua co xac nhan):
echo       [1] Chuyen sang ket noi Google Colab GPU (XHToken/Spark-X2.6-4B)
echo       [2] Dan URL SLM thu cong (http://127.0.0.1:8001 hoac https://...trycloudflare.com)
echo       [3] Toi dong y mo WebApp tam khi chua co SLM (tren Web van chan Fallback)
echo       [4] Thoat
choice /C 1234 /N /M "Nhap lua chon [1-4]: "
set "ERR_PICK=%ERRORLEVEL%"

if "%ERR_PICK%"=="1" goto :try_colab_fallback_slm
if "%ERR_PICK%"=="2" goto :prompt_manual_url
if "%ERR_PICK%"=="3" goto :confirm_no_slm
echo [Thoat] Da huy mo Web theo yeu cau.
exit /b 1

:try_colab_fallback_slm
"%VENV_PY%" "%ROOT_DIR%\colab\deploy_colab_cli.py" --ensure-live
if not errorlevel 1 goto :slm_ready
goto :slm_connect_loop

:confirm_no_slm
echo [Xac nhan] Nguoi dung da dong y mo WebApp o che do chua ket noi SLM.
set "ALLOW_NO_SLM=1"
goto :start_webapp

:prompt_manual_url
set "MANUAL_URL="
set /p "MANUAL_URL=Dan URL SLM (vi du http://127.0.0.1:8001 hoac https://xxx.trycloudflare.com): "
if not defined MANUAL_URL goto :slm_connect_loop
"%VENV_PY%" "%ROOT_DIR%\colab\deploy_colab_cli.py" --verify-url "!MANUAL_URL!"
if not errorlevel 1 goto :slm_ready
goto :slm_connect_loop

:slm_ready
echo [OK] Live SLM da san sang va duoc luu cau hinh tu dong cho WebApp.

echo.
echo [Buoc 4/4] Khoi dong may chu WebApp CinemaPulse VN ^& xac minh tat ca API truoc khi mo trinh duyet...
goto :start_webapp

:: ============================================================================
:mode_check
call :ensure_venv || exit /b 1
call :verify_prebuilt_assets || exit /b 1
"%VENV_PY%" -c "import fastapi, uvicorn, sklearn, joblib, pymupdf, pptx, networkx, community; print('[OK] Tat ca thu vien cot loi da san sang trong .venv')"
if errorlevel 1 exit /b 1
echo [OK] Moi thu da san sang de chay Demo!
exit /b 0

:: ============================================================================
:mode_test
call :ensure_venv || exit /b 1
echo.
echo [Test] Dang chay toan bo bo kiem thu (pytest tests -q)...
"%VENV_PY%" -m pytest tests -q
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto :test_failed
echo.
echo [OK] Toan bo kiem thu da PASS 100%%!
exit /b 0

:test_failed
echo.
echo [LOI] Co test bi that bai (ma loi %RC%).
exit /b %RC%

:: ============================================================================
:mode_colab
call :ensure_venv || exit /b 1
"%VENV_PY%" "%ROOT_DIR%\colab\deploy_colab_cli.py" --ensure-live
set "RC=%ERRORLEVEL%"
if not "%~2"=="nopause" if not "%CINEMAPULSE_NO_BROWSER%"=="1" pause
exit /b %RC%

:: ============================================================================
:mode_web_only
call :ensure_venv || exit /b 1
call :verify_prebuilt_assets || exit /b 1
set "ALLOW_NO_SLM=1"
goto :start_webapp

:: ============================================================================
:mode_rebuild
call :ensure_venv || exit /b 1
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
echo  7/7 Sinh Slide 21 trang PPTX + PDF...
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

echo [WebApp] Dang khoi dong may chu CinemaPulse VN tai http://127.0.0.1:%PORT% ...
if "%ALLOW_NO_SLM%"=="1" goto :banner_no_slm
echo [SLM] Da xac minh Live SLM GPU san sang ket noi!
goto :after_slm_banner
:banner_no_slm
echo [SLM] Che do tam chua co Colab Live SLM (da co xac nhan; he thong van chan Fallback khi chua bam dong y).
:after_slm_banner
echo [Tip] Trinh duyet chi mo SAU KHI API he thong tra loi 200 OK. Nhan Ctrl+C de tat server.
echo.

:: Cho may chu xac nhan /api/overview (va /api/slm/status neu che do day du) roi moi mo trinh duyet
if "%CINEMAPULSE_NO_BROWSER%"=="1" goto :run_uvicorn
start "" /B powershell -NoProfile -Command "$u='http://127.0.0.1:%PORT%'; $allowNoSlm='%ALLOW_NO_SLM%'; $wc=New-Object System.Net.WebClient; $wc.Proxy=$null; for($i=0;$i -lt 90;$i++){try{$ov=$wc.DownloadString($u+'/api/overview'); $st=$wc.DownloadString($u+'/api/slm/status'); if(($allowNoSlm -eq '1') -or ($st -match '\"connected\"\s*:\s*true')){Start-Process $u; break}}catch{}; Start-Sleep -Milliseconds 500}"

:run_uvicorn
"%VENV_PY%" -m uvicorn web_app:app --app-dir "%ROOT_DIR%\src" --host 127.0.0.1 --port %PORT%
exit /b %ERRORLEVEL%

:: ============================================================================
:ensure_venv
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import fastapi, uvicorn, sklearn, pymupdf, pptx, httpx" >nul 2>&1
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
:verify_prebuilt_assets
set "MISSING_ASSET=0"
for %%F in (
    "data\enriched\vietnam_cinema_news.json"
    "data\enriched\enriched_nodes.csv"
    "data\enriched\enriched_edges.csv"
    "data\enriched\knowledge_graph_triples.jsonl"
    "reports\final_sna_results.json"
    "reports\final_quality_evaluation.json"
    "data\enriched\ner_model.joblib"
    "data\enriched\re_model.joblib"
) do (
    if not exist "%ROOT_DIR%\%%~F" (
        echo [THIEU] %%~F
        set "MISSING_ASSET=1"
    )
)
if "%MISSING_ASSET%"=="1" exit /b 1
echo [OK] Du lieu Do thi Tri thuc, mo hinh NER/RE ^& ket qua SNA da co san (khong can generate lai).
exit /b 0
