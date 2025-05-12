set work=%1
set mandant=%2
set table_name=%3
set input_column=%4
set buero_table_column=%5
set filename=%6
set directory=%7

ECHO.
ECHO Bestimmte Datensätze aus büro+ löschen
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -DeleteDataFromFile %table_name% %input_column% %buero_table_column% /Datei:"%work%\%directory%\%filename%.csv" /Mand%mandant%

ECHO.
ECHO Successfull DeleteDataFromFile
ECHO.