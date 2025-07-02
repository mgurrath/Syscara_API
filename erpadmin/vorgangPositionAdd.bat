set exec_dir=%1
set mandant=%2
set artNr=%3
set menge=%4
set belegNr=%5
set msg=%6

ECHO.
ECHO VorgangPositionAdd (configurell)
ECHO.

"%exec_dir%\erpadmin\ERPAdmin.exe" -VorgangPositionAdd %artNr% /Menge:%menge% /Von:BelegNr=%belegNr% /Bis:BelegNr=%belegNr% /Mand%mandant%

"%exec_dir%\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%

ECHO.
ECHO Successfull VorgangPositionAdd
ECHO.

