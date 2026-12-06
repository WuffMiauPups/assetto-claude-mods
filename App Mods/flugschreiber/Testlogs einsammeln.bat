@echo off
rem Sammelt neue Flugschreiber-Dateien ein, legt sie unter Testlogs\ ab, committet und pusht.
cd /d "%~dp0tools"
set /p NAME=Kurzer Name fuer den Test (z. B. T1 Stufe 1): 
set /p NOTIZ=Beobachtung (optional, Enter zum Ueberspringen): 
py -3.11 sammeln.py --name "%NAME%" --notiz "%NOTIZ%" --push
pause
