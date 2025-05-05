setlocal enabledelayedexpansion

set vehicle_id=%1
set filename=%2
set mandant=%3
set work=%4

ECHO.
ECHO Import von Datei %vehicle_id%_%filename% zu Fahrzeug %vehicle_id%
ECHO.

REM "%work%\erpadmin\ERPAdmin.exe" -InsertDocument Artikel %vehicle_id% "%work%\files\%filename%" /Mand%mandant%

REM "%work%\erpadmin\ERPAdmin.exe" -DokumentDoublettenCheck Artikel /Von:Nr=%VEHICLES_PreArtNr%!vehicle_id! /Bis:Nr=%VEHICLES_PreArtNr%!vehicle_id! /DELETE /Mand%mandant%

endlocal