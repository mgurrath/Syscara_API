set env_dir=%1
set exec_dir=%2
set mandant=%3
set filename=%4
set layout=%5
set msg=%6
set flag1=%7
set flag2=%8
set flag3=%9

ECHO.
ECHO %msg%
ECHO.

"%exec_dir%\erpadmin\ERPAdmin.exe" -Import "%exec_dir%\erpadmin\layouts\%layout%" "%env_dir%\import\%filename%.csv" %flag1% %flag2% %flag3% /Mand%mandant%

"%exec_dir%\erpadmin\ERPAdmin.exe" -SendAtOnce %msg%
