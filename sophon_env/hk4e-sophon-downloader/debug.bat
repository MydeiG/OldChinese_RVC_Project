@REM @echo off
@REM cd /d "Z:\Users\haruaki\Documents\_coding\_code_playground\OldChinese_RVC_Project\sophon_env\hk4e-sophon-downloader"
@REM Sophon.Downloader.exe --help
@REM pause

@echo off
setlocal

set DOTNET_ROOT=%ProgramFiles%\dotnet
set PATH=%DOTNET_ROOT%;%PATH%

echo === dotnet location ===
where dotnet

echo === runtimes ===
dotnet --list-runtimes

echo === info ===
dotnet --info

pause
