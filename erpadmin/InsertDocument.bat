setlocal enabledelayedexpansion

set env_dir=%1
set exec_dir=%2
set mandant=%3
set doc_id=%4
set domain=%5
set flag1=%6
set flag2=%7
set flag3=%8
set filepath=%9
set filepath=%filepath:"=%

ECHO.
ECHO Import von Datei %doc_id%_%filename% zu %identifier% %doc_id%
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -InsertDocument %domain% %doc_id% "%work%\%filepath%" /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -DokumentDoublettenCheck %domain% %flag1% %flag2% %flag3% /Mand%mandant%

endlocal