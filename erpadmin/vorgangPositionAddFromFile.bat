set env_dir=%1
set exec_dir=%2
set mandant=%3
set filename=%4
set directory=%5
set msg=%6
set flag1=%7
set flag2=%8
set flag3=%9

ECHO.
ECHO VorgangPositionAddFromFile (configurell)
ECHO.

"%exec_dir%\erpadmin\ERPAdmin.exe" -VorgangPositionAddFromFile  "%env_dir%\%directory%\%filename%.csv" %flag1% %flag2% %flag3% /Mand%mandant%

"%exec_dir%\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%

ECHO.
ECHO Successfull VorgangPositionAdd
ECHO.

