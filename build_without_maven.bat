@echo off
echo Building Amazon Scraper without Maven
echo =====================================

REM Create lib directory
if not exist "lib" mkdir "lib"

REM Download required JAR files
echo Downloading dependencies...

REM Download Selenium
if not exist "lib\selenium-java-3.141.59.jar" (
    echo Downloading Selenium...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/seleniumhq/selenium/selenium-java/3.141.59/selenium-java-3.141.59.jar' -OutFile 'lib\selenium-java-3.141.59.jar'}"
)

REM Download Commons CSV
if not exist "lib\commons-csv-1.10.0.jar" (
    echo Downloading Commons CSV...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/apache/commons/commons-csv/1.10.0/commons-csv-1.10.0.jar' -OutFile 'lib\commons-csv-1.10.0.jar'}"
)

REM Download Selenium dependencies
if not exist "lib\selenium-api-3.141.59.jar" (
    echo Downloading Selenium API...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/seleniumhq/selenium/selenium-api/3.141.59/selenium-api-3.141.59.jar' -OutFile 'lib\selenium-api-3.141.59.jar'}"
)

if not exist "lib\selenium-chrome-driver-3.141.59.jar" (
    echo Downloading Chrome Driver...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/seleniumhq/selenium/selenium-chrome-driver/3.141.59/selenium-chrome-driver-3.141.59.jar' -OutFile 'lib\selenium-chrome-driver-3.141.59.jar'}"
)

if not exist "lib\selenium-support-3.141.59.jar" (
    echo Downloading Selenium Support...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/seleniumhq/selenium/selenium-support/3.141.59/selenium-support-3.141.59.jar' -OutFile 'lib\selenium-support-3.141.59.jar'}"
)

REM Download additional Selenium dependencies
if not exist "lib\selenium-remote-driver-3.141.59.jar" (
    echo Downloading Selenium Remote Driver...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/seleniumhq/selenium/selenium-remote-driver/3.141.59/selenium-remote-driver-3.141.59.jar' -OutFile 'lib\selenium-remote-driver-3.141.59.jar'}"
)

if not exist "lib\selenium-common-3.141.59.jar" (
    echo Downloading Selenium Common...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/seleniumhq/selenium/selenium-common/3.141.59/selenium-common-3.141.59.jar' -OutFile 'lib\selenium-common-3.141.59.jar'}"
)

REM Download other dependencies
if not exist "lib\guava-32.1.3-jre.jar" (
    echo Downloading Guava...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/com/google/guava/guava/32.1.3-jre/guava-32.1.3-jre.jar' -OutFile 'lib\guava-32.1.3-jre.jar'}"
)

if not exist "lib\okhttp-4.12.0.jar" (
    echo Downloading OkHttp...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/com/squareup/okhttp3/okhttp/4.12.0/okhttp-4.12.0.jar' -OutFile 'lib\okhttp-4.12.0.jar'}"
)

if not exist "lib\okio-3.8.0.jar" (
    echo Downloading Okio...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/com/squareup/okio/okio/3.8.0/okio-3.8.0.jar' -OutFile 'lib\okio-3.8.0.jar'}"
)

if not exist "lib\okio-jvm-3.8.0.jar" (
    echo Downloading Okio JVM...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/com/squareup/okio/okio-jvm/3.8.0/okio-jvm-3.8.0.jar' -OutFile 'lib\okio-jvm-3.8.0.jar'}"
)

if not exist "lib\kotlin-stdlib-1.9.20.jar" (
    echo Downloading Kotlin stdlib...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/jetbrains/kotlin/kotlin-stdlib/1.9.20/kotlin-stdlib-1.9.20.jar' -OutFile 'lib\kotlin-stdlib-1.9.20.jar'}"
)

if not exist "lib\annotations-24.0.1.jar" (
    echo Downloading Annotations...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/org/jetbrains/annotations/24.0.1/annotations-24.0.1.jar' -OutFile 'lib\annotations-24.0.1.jar'}"
)

REM Download additional dependencies
if not exist "lib\gson-2.10.1.jar" (
    echo Downloading Gson...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/com/google/code/gson/gson/2.10.1/gson-2.10.1.jar' -OutFile 'lib\gson-2.10.1.jar'}"
)

if not exist "lib\commons-logging-1.2.jar" (
    echo Downloading Commons Logging...
    powershell -Command "& {Invoke-WebRequest -Uri 'https://repo1.maven.org/maven2/commons-logging/commons-logging/1.2/commons-logging-1.2.jar' -OutFile 'lib\commons-logging-1.2.jar'}"
)

echo.
echo Compiling Java source...
javac -cp "lib\*" AmazonRatingScraper.java

if errorlevel 1 (
    echo ERROR: Compilation failed!
    pause
    exit /b 1
)

echo.
echo Build completed successfully!
echo You can now run: java -cp ".;lib\*" AmazonRatingScraper input_file.txt output_file.csv
pause 