@echo off
cd /d "%~dp0"
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Vanguarda 2027 - render

if not exist "producao\render.py" (
  echo Nao achei a pasta producao. Extraia o ZIP inteiro e abra o RENDERIZAR.bat de dentro da pasta extraida.
  pause
  exit /b 1
)
if not exist "material\fontes" mkdir "material\fontes"
if not exist "material\trilhas" mkdir "material\trilhas"

rem ---------------------------------------------------------------- acha o Blender
rem variavel BLENDER, caminho guardado da ultima vez, instalador, Steam e por fim o PATH
rem (caminhos sempre com exclamacao: com porcento, um parenteses no nome da pasta quebra o bloco)
set "BL="
if defined BLENDER if exist "!BLENDER!" set "BL=!BLENDER!"
if not defined BL if exist "material\blender.txt" set /p BL=<"material\blender.txt"
if defined BL if not exist "!BL!" set "BL="
for %%V in (5.3 5.4 5.5) do if not defined BL if exist "!ProgramFiles!\Blender Foundation\Blender %%V\blender.exe" set "BL=!ProgramFiles!\Blender Foundation\Blender %%V\blender.exe"
set "STEAM=!ProgramFiles(x86)!\Steam\steamapps\common\Blender\blender.exe"
if not defined BL if exist "!STEAM!" set "BL=!STEAM!"
if not defined BL for /f "delims=" %%P in ('where blender.exe 2^>nul') do if not defined BL set "BL=%%P"

:pede_blender
if defined BL goto fontes
echo.
echo Nao achei o Blender 5.3. Baixe em https://www.blender.org/download/ e instale.
echo Se ele ja estiver em outra pasta, arraste o blender.exe para esta janela e aperte Enter.
set "BL="
set /p "BL=blender.exe: "
if not defined BL exit /b 1
set "BL=!BL:"=!"
if not exist "!BL!" (
  echo Esse arquivo nao existe: !BL!
  set "BL="
  goto pede_blender
)
>"material\blender.txt" echo !BL!

:fontes
if exist "material\fontes\*Bold*.?tf" if exist "material\fontes\*Demi*.?tf" goto menu
echo.
echo Faltam as fontes. Copie as duas para a pasta que vai abrir agora:
echo   ITCAvantGardeStd-Bold.ttf
echo   ITCAvantGardeStd-Demi.ttf
echo Elas sao comerciais, por isso nao vao no repositorio.
start "" "material\fontes"
pause
goto fontes

:menu
echo.
echo  ============  VANGUARDA 2027  ============
echo   1  Previa rapida    960x540
echo   2  Final Full HD    1920x1080
echo   3  Final 4K         3840x2160
echo   4  Baixar HDRIs e texturas CC0, uma vez so
echo   5  So montar os MP4, depois de trocar as trilhas
echo   0  Sair
set "OP="
set /p "OP=Opcao: "
if "!OP!"=="0" exit /b 0
if "!OP!"=="4" goto recursos
set "PERFIL="
set "CENA=todas"
if "!OP!"=="1" set "PERFIL=previa_hd"
if "!OP!"=="2" set "PERFIL=final"
if "!OP!"=="3" set "PERFIL=final4k"
if "!OP!"=="5" goto so_montar
if not defined PERFIL goto menu

echo.
echo  Numero da vinheta de 01 a 20, varias separadas por espaco, ou todas.
echo  Pode fechar no meio: os quadros prontos nao sao refeitos.
set /p "CENA=Vinheta [todas]: "
set "LISTA=!CENA!"
if /i "!CENA!"=="todas" set "LISTA=01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 17 18 19 20"
rem um Blender novo por vinheta: a memoria da placa volta a zero a cada uma
set "PAROU="
for %%N in (%LISTA%) do call :uma %%N
if defined PAROU (
  echo.
  echo A vinheta !PAROU! parou com erro. A mensagem esta logo acima.
  pause
  goto menu
)
goto montar

:uma
if defined PAROU exit /b 0
"!BL!" -b --python-exit-code 1 -P producao\render.py -- --cena %1 --perfil !PERFIL! --disp AUTO
if errorlevel 1 set "PAROU=%1"
exit /b 0

:recursos
"!BL!" -b --python-exit-code 1 -P producao\baixar_recursos.py
goto menu

:so_montar
set "Q="
echo   1  previa    2  Full HD    3  4K
set /p "Q=Qual delas [2]: "
set "PERFIL=final"
if "!Q!"=="1" set "PERFIL=previa_hd"
if "!Q!"=="3" set "PERFIL=final4k"

:montar
"!BL!" -b --python-exit-code 1 -P producao\montar.py -- --cena !CENA! --perfil !PERFIL!
echo.
echo  Videos em !cd!\build\videos\!PERFIL!
if exist "build\videos\!PERFIL!" start "" "build\videos\!PERFIL!"
goto menu
