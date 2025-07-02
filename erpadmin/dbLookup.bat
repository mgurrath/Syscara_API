set exec_dir=%1
set env_dir=%2
set mandant=%3
set result_column=%4
set table_name=%5
set search_index=%6
set input_column=%7
set buero_table_column=%8
set filepath=%9
set filepath=%filepath:"=%

ECHO.
ECHO Download von Daten aus BueroPlus (DBLookup)
ECHO.

"%exec_dir%\erpadmin\ERPAdmin.exe" -CSVKonverter "%env_dir%\%filepath%.csv" DBLookUp %result_column% %table_name% %search_index% %input_column% %buero_table_column% /Header /Mand%mandant%