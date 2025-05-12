
set work=%1
set mandant =%2
set filename=%3

ECHO.
ECHO Import von Order-Daten
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -Import "%work%\layouts\_syscara_API_Vorgang.BPL" "%work%\import\%filename%.csv" /NoOKEMail /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -SendAtOnce "Import Syscara Orders"

:END
ECHO.
ECHO SUCCESSFUL - syscara_get_orders
ECHO.