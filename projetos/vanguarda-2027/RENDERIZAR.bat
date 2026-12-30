@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Vanguarda 2027 - render
cd /d "%~dp0"

rem ---------------------------------------------------------------- acha o Blender
set "BL="
if defined BLENDER if exist "%BLENDER%" set "BL=%BLENDER%"
if not defined BL for %%V in (5.3 5.4 5.5) do if not defined BL if exist "%ProgramFiles%\Blender Foundation\Blender %%V\blender.exe" set "BL=%ProgramFiles%\Blender Foundation\Blender %%V\blender.exe"
if not defined BL if exist "%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe" set "BL=%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe"
if not defined BL (
  echo Nao achei o Blender 5.3. Baixe em https://www.blender.org/download/
  echo Se ele estiver em outra pasta, arraste o blender.exe para esta janela e aperte Enter.
  set /p "BL=blender.exe: "
  set "BL=!BL:"=!"
)
if not exist "%BL%" ( echo Caminho invalido: %BL% & pause & exit /b 1 )

if not exist "material\fontes\ITCAvantGardeStd-Bold.ttf" (
  echo.
  echo Falta a fonte: copie ITCAvantGardeStd-Bold.ttf e ITCAvantGardeStd-Demi.ttf para
  echo   %cd%\material\fontes\
  echo e rode de novo. As fontes sao comerciais, por isso nao vao no repositorio.
  pause & exit /b 1
)

:menu
echo.
echo  ============  VANGUARDA 2027  ============
echo   1  Previa rapida    960x540
echo   2  Final Full HD    1920x1080
echo   3  Final 4K         3840x2160
echo   4  Baixar HDRIs e texturas CC0 (uma vez so)
echo   5  So montar os MP4 do que ja foi renderizado
echo   0  Sair
set "OP="
set /p "OP=Opcao: "
if "%OP%"=="0" exit /b 0
if "%OP%"=="4" ( "%BL%" -b --python-exit-code 1 -P producao\baixar_recursos.py & goto menu )
set "PERFIL="
if "%OP%"=="1" set "PERFIL=previa_hd"
if "%OP%"=="2" set "PERFIL=final"
if "%OP%"=="3" set "PERFIL=final4k"
if "%OP%"=="5" ( set /p "PERFIL=Qual perfil (previa_hd, final ou final4k): " & goto montar )
if not defined PERFIL goto menu

echo.
echo  Numero da vinheta (01 a 20) ou "todas". Pode parar e continuar: quadros prontos nao sao refeitos.
set "CENA=todas"
set /p "CENA=Vinheta [todas]: "
set "LISTA=%CENA%"
if /i "%CENA%"=="todas" set "LISTA=01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20"
rem um Blender novo por vinheta: a memoria da placa volta a zero a cada uma
for %%N in (%LISTA%) do (
  "%BL%" -b --python-exit-code 1 -P producao\render.py -- --cena %%N --perfil %PERFIL% --disp AUTO
  if errorlevel 1 ( echo. & echo A vinheta %%N parou com erro. A mensagem esta logo acima. & pause & goto menu )
)

:montar
if not defined CENA set "CENA=todas"
"%BL%" -b --python-exit-code 1 -P producao\montar.py -- --cena %CENA% --perfil %PERFIL%
echo.
echo  Videos em %cd%\build\videos\%PERFIL%
if exist "build\videos\%PERFIL%" start "" "build\videos\%PERFIL%"
goto menu
