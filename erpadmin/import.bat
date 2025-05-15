set work=%1
set mandant =%2
set filename=%3
set layout=%4
set msg=%5
set flag1=%6
set flag2=%7
set flag3=%8

ECHO.
ECHO %msg%
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -Import "%work%\layouts\%layout%" "%work%\import\%filename%.csv" %flag1% %flag2% %flag3% /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%

:END
ECHO.
ECHO SUCCESSFUL - syscara_get_orders
ECHO.