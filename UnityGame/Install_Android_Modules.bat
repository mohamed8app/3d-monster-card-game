@echo off
title Unity 6000.6.7f1 - Install Android Modules
echo Installing Android Build Support, SDK, NDK, and OpenJDK...
call "C:\Users\mohamed\AppData\Local\Unity\bin\unity.exe" install-modules --editor-version 6000.6.7f1 -m android --cm --accept-eula -y --retries 3
echo.
echo Cleaning download cache to keep C: drive free...
call "C:\Users\mohamed\AppData\Local\Unity\bin\unity.exe" cache clean --yes
echo.
echo Finished! Close this window and notify the assistant.
pause
