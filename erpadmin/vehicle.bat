
set work=%1
set mandant =%2

ECHO.
ECHO Import von Fahrzeug-Daten
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -Import "%work%\layouts\_syscara_Fahrzeugliste_api.BPL" "%work%\import\vehicle_data_import.csv" /NoOKEMail /Mand%mandant% /NoLockError

"%work%\erpadmin\ERPAdmin.exe" -SendAtOnce "Import Syscara Fahrzeuge"

:END
ECHO.
ECHO SUCCESSFUL - syscara_get_vehicles
ECHO.