
set work=%1
set mandant =%2
set filename=%3

ECHO.
ECHO Import von Fahrzeug-Daten
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -Import "%work%\layouts\_syscara_Fahrzeugliste_api.BPL" "%work%\import\%filename%.csv" /NoOKEMail /Mand%mandant% /NoLockError

"%work%\erpadmin\ERPAdmin.exe" -SendAtOnce "Import Syscara Fahrzeuge"

:END
ECHO.
ECHO SUCCESSFUL - syscara_get_vehicles
ECHO.