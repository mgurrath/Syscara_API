setlocal enabledelayedexpansion

set work=%1
set mandant=%2
set doc_id=%3
set domain=%4
set flag1=%5
set flag2=%6
set flag3=%7
set identifier=%8
set filename=%9
set dirname=%10

ECHO.
ECHO Import von Datei %doc_id%_%filename% zu %identifier% %doc_id%
ECHO.

"%work%\erpadmin\ERPAdmin.exe" -InsertDocument %domain% %doc_id% "%work%\%dirname%\%filename%" /Mand%mandant%

"%work%\erpadmin\ERPAdmin.exe" -DokumentDoublettenCheck %domain% %flag1% %flag2% %flag3% /Mand%mandant%

endlocal