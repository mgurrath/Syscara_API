
set work=%1
set mandant =%2

ECHO.
ECHO Import von Fahrzeug-Daten
ECHO.

ERPAdmin -Import "%work%\layouts\_syscara_Fahrzeugliste_api.BPL" "%work%\import\vehicle_data_import.csv" /NoOKEMail /Mand%mandant% /NoLockError

ERPAdmin -SendAtOnce "Import Syscara Fahrzeuge"

:END
ECHO.
ECHO SUCCESSFUL - syscara_get_vehicles
ECHO.