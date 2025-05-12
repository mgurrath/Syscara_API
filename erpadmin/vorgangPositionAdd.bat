set work=%1
set mandant=%2
set artNr=%3
set menge=%4
set belegNr=%5

ECHO.
ECHO VorgangPositionAdd (configurell)
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -VorgangPositionAdd %artNr% /Menge:%menge% /Von:BelegNr=%belegNr% /Bis:BelegNr=%belegNr% /Mand%mandant%

ECHO.
ECHO Successfull VorgangPositionAdd
ECHO.

