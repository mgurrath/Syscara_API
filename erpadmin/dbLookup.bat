set work=%1
set mandant=%2
set result_column=%3
set table_name=%4
set search_index=%5
set input_column=%6
set buero_table_column=%7
set filename=%8
set directory=%9

ECHO.
ECHO Download von Daten aus BueroPlus (DBLookup)
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -CSVKonverter "%work%\%directory%\%filename%.csv" DBLookUp %result_column% %table_name% %search_index% %input_column% %buero_table_column% /Header /Mand%mandant%