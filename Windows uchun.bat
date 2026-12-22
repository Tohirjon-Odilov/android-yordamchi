@echo off
chcp 65001 >nul
title Android Yordamchi
where py >nul 2>nul && (py -3 "%~dp0dastur\server.py" & goto end)
where python >nul 2>nul && (python "%~dp0dastur\server.py" & goto end)
echo Python topilmadi. python.org saytidan ornating va qayta oching.
:end
pause
