@echo off
REM Rebuilds CTSE_A2_Technical_Report.docx with screenshots from docs/screenshots/.
REM Close the docx in Word first if it is open.

set SHOTS_DIR=G:\My Drive\ctse_assignemnt_2_templete\docs\screenshots
set OUT=G:\My Drive\ctse_assignemnt_2_templete\docs\CTSE_A2_Technical_Report.docx
node "C:\Users\ravin\AppData\Local\Temp\docx_build\build_report.js" "%OUT%"
echo.
echo Done. Open: %OUT%
