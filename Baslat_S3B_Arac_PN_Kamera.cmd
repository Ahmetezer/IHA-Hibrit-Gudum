@echo off
chcp 65001 >nul
title Senaryo 3B - 100 km/h Arac (PN + Kamera)
echo Gazebo 3B ve Canli Kamera HUD aciliyor (Senaryo 3B: PN + Kamera)...
wsl.exe -d Ubuntu-24.04 -- /home/ahmet/final_proje/run_scenario.sh s3b --gui
echo.
echo Simulasyon sonlandi. Kapatmak icin bir tusa basin...
pause
