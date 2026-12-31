@echo off
chcp 65001 >nul
title Senaryo 1 - Duba (140 m, EH GPS-Jamming)
echo Gazebo 3B ve Canli Kamera HUD aciliyor (Senaryo 1: Duba)...
wsl.exe -d Ubuntu-24.04 -- /home/ahmet/final_proje/run_scenario.sh s1 --gui
echo.
echo Simulasyon sonlandi. Kapatmak icin bir tusa basin...
pause
