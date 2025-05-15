setlocal enabledelayedexpansion

set vehicle_id=%1
set filename=%2
set mandant=%3
set work=%4

ECHO.
ECHO Import von Datei %vehicle_id%_%filename% zu Fahrzeug %vehicle_id%
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -InsertDocument Artikel %vehicle_id% "%work%\files\%filename%" /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -DokumentDoublettenCheck Artikel /Von:Nr=%vehicle_id% /Bis:Nr=%vehicle_id% /DELETE /Mand%mandant%

endlocal