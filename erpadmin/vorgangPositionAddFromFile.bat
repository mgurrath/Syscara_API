set work=%1
set mandant=%2
set filename=%3
set directory=%4
set msg=%5
set flag1=%6
set flag2=%7
set flag3=%8

ECHO.
ECHO VorgangPositionAddFromFile (configurell)
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -VorgangPositionAddFromFile  "%work%\%directory%\%filename%.csv" %flag1% %flag2% %flag3% /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%

ECHO.
ECHO Successfull VorgangPositionAdd
ECHO.

