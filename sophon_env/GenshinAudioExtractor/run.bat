@echo off
set JAVA_HOME=C:\Java\jdk-21
set PATH=%JAVA_HOME%\bin;%PATH%
java -version
"extract.cmd" "../output_audio/GenshinImpact_Data/StreamingAssets/AudioAssets/Chinese/" "../../dataset/10_raw_decrypted/"
pause