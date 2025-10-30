set env_dir=%1
set exec_dir=%2
set mandant=%3
set table_name=%4
set search_index=%5
set filename=%6
set directory=%7
set msg=%8

ECHO.
ECHO WriteDataFromFile (configurell)
ECHO.

".\erpadmin\ERPAdmin.exe" -WriteDataFromFile %table_name% %search_index% /Datei:"%env_dir%\%directory%\%filename%" /Mand%mandant%

".\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%

ECHO.
ECHO Successfull WriteDataFromFile
ECHO.
