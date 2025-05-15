set work=%1
set mandant=%2
set table_name=%3
set search_index=$4
set filename=%5
set directory=%6
set msg=%7

ECHO.
ECHO WriteDataFromFile (configurell)
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -WriteDataFromFile %table_name% %search_index% /Datei:"%work%\%directory%\%filename%.csv" /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%

ECHO.
ECHO Successfull WriteDataFromFile
ECHO.
