set work=%1
set mandant=%2
set filename=%3
set directory=%4
set msg=%5

ECHO.
ECHO VorgangPositionAddFromFile (configurell)
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -VorgangPositionAddFromFile  "%work%\%directory%\%filename%.csv" /NoSort /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%

ECHO.
ECHO Successfull VorgangPositionAdd
ECHO.

