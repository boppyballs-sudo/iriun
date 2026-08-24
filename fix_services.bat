@echo off
echo Fixing services...

sc config DeviceInstall start=auto
sc config DsSvc start=demand
sc config TrustedInstaller start=demand

sc start DeviceInstall
sc start DsSvc
sc start TrustedInstaller

reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching" /v SearchOrderConfig /t REG_DWORD /d 1 /f
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" /v EnableLUA /t REG_DWORD /d 1 /f

echo.
echo Done! Please restart your computer.
pause
