@echo off
title Android Emulator (Pixel_10)
set ANDROID_HOME=F:\Android\sdk
set ANDROID_SDK_ROOT=F:\Android\sdk
set ANDROID_AVD_HOME=F:\Android\avd

echo =========================================
echo   Starting Android Emulator (Pixel_10)   
echo =========================================
echo.

cd /d "F:\Android\sdk\emulator"
emulator.exe -avd Pixel_10 -window-pos 300,100
pause
