# Amazon Rating Scraper

A web scraper that extracts Amazon book reviews using ISBN numbers. Available in both Java and Python versions. The scraper extracts reviewer names, ratings, review dates, and review text for each book.

## Quick Start (Recommended - Python Version)

The Python version is easier to set up and run:

1. **Install Python 3.7+** from https://www.python.org/downloads/
   - Make sure to check "Add Python to PATH" during installation
2. **Run the setup script:**
   ```bash
   setup_python.bat
   ```
3. **Run the scraper:**
   ```bash
   run_python.bat sample_isbns.txt reviews_output.csv
   ```

## Java Version Setup

## Prerequisites

Before running this application, you need to install:

### 1. Java JDK 11 or higher
- Download from: https://adoptium.net/ or https://www.oracle.com/java/technologies/downloads/
- Verify installation: `java -version`

### 2. Maven
- Download from: https://maven.apache.org/download.cgi
- Verify installation: `mvn -version`

### 3. Google Chrome Browser
- Download from: https://www.google.com/chrome/
- The application will automatically download the appropriate ChromeDriver

## Setup Instructions

1. **Clone or download this project**
2. **Open Command Prompt/PowerShell in the project directory**
3. **Install dependencies and build the project:**
   ```bash
   mvn clean install
   ```

## Usage

### Basic Usage
```bash
java -jar target/amazon-rating-scraper-1.0.0.jar input_file.txt output_file.csv
```

### Example
```bash
java -jar target/amazon-rating-scraper-1.0.0.jar sample_isbns.txt reviews_output.csv
```

### Input File Format
Create a text file with one ISBN per line:
```
9780140283334
9780061120084
9780743273565
```

### Output Format
The application creates a CSV file with the following columns:
- ISBN
- user_names
- user_ratings
- title
- review_date
- Review

## Features

- **Headless browsing**: Runs Chrome in background mode
- **Rate limiting**: Built-in delays to avoid being blocked
- **Error handling**: Continues processing even if some ISBNs fail
- **Resume capability**: Can append to existing CSV files
- **English filter**: Only collects English reviews
- **Automatic pagination**: Collects up to 15 reviews per book

## Important Notes

⚠️ **Legal and Ethical Considerations:**
- This tool is for educational purposes only
- Respect Amazon's Terms of Service and robots.txt
- Use responsibly and don't overload their servers
- Consider the legal implications in your jurisdiction

⚠️ **Rate Limiting:**
- The application includes built-in delays (5-13 seconds between ISBNs)
- Pauses for 3-4 minutes after every 50 ISBNs
- These delays help avoid being detected as a bot

## Troubleshooting

### Common Issues:

1. **ChromeDriver not found:**
   - The application should automatically download the correct ChromeDriver
   - If issues persist, manually download ChromeDriver from: https://chromedriver.chromium.org/

2. **Java not found:**
   - Ensure Java JDK 11+ is installed and in your PATH
   - Run `java -version` to verify

3. **Maven not found:**
   - Ensure Maven is installed and in your PATH
   - Run `mvn -version` to verify

4. **Permission denied:**
   - Run Command Prompt/PowerShell as Administrator

### Getting Help:
- Check that all prerequisites are installed
- Ensure you have a stable internet connection
- Verify your input file format is correct
- Check that the output directory is writable

## Sample Output

The CSV file will contain data like:
```csv
ISBN,user_names,user_ratings,title,review_date,Review
=9780140283334,John Doe,5.0,The Great Gatsby,Reviewed in the United States on January 15, 2023,Great book!
=9780140283334,Jane Smith,4.0,The Great Gatsby,Reviewed in the United States on January 10, 2023,Really enjoyed this classic.
``` 