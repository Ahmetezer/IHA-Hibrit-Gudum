@echo off
chcp 65001 >nul
title Senaryo 4 - Karsidan Yaklasan IHA (Cift PX4)
echo Gazebo 3B ve Canli Kamera HUD aciliyor (Senaryo 4: Yaklasan IHA)...
wsl.exe -d Ubuntu-24.04 -- /home/ahmet/final_proje/run_scenario.sh s4 --gui
echo.
echo Simulasyon sonlandi. Kapatmak icin bir tusa basin...
pause
