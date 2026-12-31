@echo off
chcp 65001 >nul
title Senaryo 2 - Bina Cephe Hedefi (155 m)
echo Gazebo 3B ve Canli Kamera HUD aciliyor (Senaryo 2: Bina)...
wsl.exe -d Ubuntu-24.04 -- /home/ahmet/final_proje/run_scenario.sh s2 --gui
echo.
echo Simulasyon sonlandi. Kapatmak icin bir tusa basin...
pause
