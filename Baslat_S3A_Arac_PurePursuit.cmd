@echo off
chcp 65001 >nul
title Senaryo 3A - 100 km/h Arac (Pure Pursuit)
echo Gazebo 3B ve Canli Kamera HUD aciliyor (Senaryo 3A: Pure Pursuit)...
wsl.exe -d Ubuntu-24.04 -- /home/ahmet/final_proje/run_scenario.sh s3a --gui
echo.
echo Simulasyon sonlandi. Kapatmak icin bir tusa basin...
pause
