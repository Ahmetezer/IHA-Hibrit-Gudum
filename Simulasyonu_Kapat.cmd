@echo off
chcp 65001 >nul
title Simulasyonu Kapat
echo Acik olan tum PX4 ve Gazebo surecleri kapatiliyor...
wsl.exe -d Ubuntu-24.04 -- pkill -x px4
wsl.exe -d Ubuntu-24.04 -- pkill -f "gz sim --verbose"
wsl.exe -d Ubuntu-24.04 -- pkill -f "gz sim -g"
echo Tamamlandi.
timeout /t 2 >nul
