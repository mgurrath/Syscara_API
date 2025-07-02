set env_dir=%1
set exec_dir=%2
set mandant=%3
set table_name=%4
set input_column=%5
set buero_table_column=%6
set filename=%7
set directory=%8

ECHO.
ECHO Bestimmte Datensätze aus büro+ löschen
ECHO.

"%exec_dir%\erpadmin\ERPAdmin.exe" -DeleteDataFromFile %table_name% %input_column% %buero_table_column% /Datei:"%env_dir%\%directory%\%filename%.csv" /Mand%mandant%

ECHO.
ECHO Successfull DeleteDataFromFile
ECHO.