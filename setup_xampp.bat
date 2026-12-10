@echo off
setlocal
cd /d "%~dp0"

if not exist "C:\xampp\mysql\bin\mysql.exe" (
  echo XAMPP was not found at C:\xampp.
  exit /b 1
)

call C:\xampp\mysql_start.bat
call C:\xampp\apache_start.bat

echo Creating FuelStation database...
"C:\xampp\mysql\bin\mysql.exe" -u root -e "CREATE DATABASE IF NOT EXISTS fuelstation CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
"C:\xampp\mysql\bin\mysql.exe" -u root fuelstation < "%~dp0schema.sql"
"C:\xampp\mysql\bin\mysql.exe" -u root fuelstation < "%~dp0seed.sql"

echo Configure Apache to include the project config, then restart Apache.
set APACHE_CONF=C:\xampp\apache\conf\httpd.conf
powershell -NoProfile -Command "(Get-Content '%APACHE_CONF%') -replace '^#LoadModule proxy_http_module', 'LoadModule proxy_http_module' | Set-Content '%APACHE_CONF%'"
findstr /C:"Include \"%~dp0xampp_apache.conf\"" "%APACHE_CONF%" >nul
if errorlevel 1 (
  echo Include "%~dp0xampp_apache.conf" >> "%APACHE_CONF%"
)

call C:\xampp\apache_stop.bat
call C:\xampp\apache_start.bat

echo Setup complete. Start the Python website with start_local.bat.
endlocal
pause
