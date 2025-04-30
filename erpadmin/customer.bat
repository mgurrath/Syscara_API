
set work=%1
set mandant=%2

ECHO.
ECHO Import von Kunden-Daten
ECHO.

ERPAdmin -Import "%work%\Layouts\_syscara_Adressen.BPL" "%work%\import\customer_data_import.csv" /NoFileNotExistError /NoLockError /Mand%mandant%

ECHO Sync abgeschlossen