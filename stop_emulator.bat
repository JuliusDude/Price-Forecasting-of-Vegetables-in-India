@echo off
echo Stopping Android Emulator...
"F:\Android\sdk\platform-tools\adb.exe" emu kill 2>NUL
taskkill /F /IM emulator.exe 2>NUL
taskkill /F /IM qemu-system-x86_64.exe 2>NUL
echo Emulator stopped successfully!
