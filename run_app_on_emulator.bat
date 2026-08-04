@echo off
title AgriForecast App Launcher
set ANDROID_HOME=F:\Android\sdk
set ANDROID_SDK_ROOT=F:\Android\sdk
set ANDROID_AVD_HOME=F:\Android\avd

echo =========================================
echo   Starting Emulator and Launching App    
echo =========================================
echo.

start "" "F:\Android\sdk\emulator\emulator.exe" -avd Pixel_10 -window-pos 300,100

echo Waiting for emulator connection...
"F:\Android\sdk\platform-tools\adb.exe" wait-for-device

echo Installing latest APK...
"F:\Android\sdk\platform-tools\adb.exe" install -r -g "F:\Project\TNAU\app\frontend\android\app\build\outputs\apk\debug\app-debug.apk"

echo Launching AgriForecast App...
"F:\Android\sdk\platform-tools\adb.exe" shell am start -n com.agriforecast.app/com.agriforecast.app.MainActivity

echo.
echo =========================================
echo   SUCCESS! App launched on Emulator!     
echo =========================================
echo.
pause
