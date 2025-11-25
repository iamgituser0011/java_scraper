# Amazon ISBN Rating Scraper

This tool scrapes Amazon book reviews using ISBN numbers from your Excel file.

## 📁 Files Overview

- `myDataIn_excel _isbn10_hehe.xlsx` - Your input file with 5 lakh ISBNs
- `isbn_scraper_optimized.py` - Main Python scraper script
- `run_isbn_scraper_complete.bat` - **RECOMMENDED** - Complete setup and run script
- `run_isbn_scraper.bat` - Simple run script
- `run_optimized_isbn_scraper.bat` - Alternative run script
- `requirements.txt` - Python dependencies

## 🚀 Quick Start

### Option 1: Complete Setup (Recommended)
1. Double-click `run_isbn_scraper_complete.bat`
2. The script will:
   - Check if your Excel file exists
   - Verify Python installation
   - Install required packages if needed
   - Check Chrome browser
   - Start the scraper

### Option 2: Manual Setup
1. Install Python from https://python.org
2. Install dependencies: `pip install -r requirements.txt`
3. Install Google Chrome browser
4. Run: `py isbn_scraper_optimized.py "myDataIn_excel _isbn10_hehe.xlsx" isbn_reviews_output.csv`

## 📊 Output Files

- `isbn_reviews_output.csv` - Main results file with reviews
- `scraping_progress.log` - Detailed progress log
- `asin_reviews_output_resume.csv` - Alternative output (if using original script)

## 🔄 Resume Functionality

The scraper automatically saves progress and can resume from where it left off:
- If you stop the program (Ctrl+C), it will save current progress
- When you restart, it will skip already processed ISBNs
- Check `scraping_progress.log` for detailed status

## ⏱️ Estimated Time

For 5 lakh ISBNs:
- **Processing time**: Several hours to days
- **Delays**: 5-13 seconds between ISBNs, 3-4 minutes every 50 ISBNs
- **Reviews per book**: Up to 15 reviews per ISBN

## 📋 CSV Output Format

| Column | Description |
|--------|-------------|
| ASIN | ISBN number |
| user_names | Reviewer name |
| user_ratings | Star rating (1.0-5.0) |
| title | Review title |
| review_date | Review date |
| Review | Review text |

## 🛠️ Troubleshooting

### Common Issues:

1. **"Chrome not found"**
   - Install Google Chrome browser

2. **"Python not found"**
   - Install Python from https://python.org
   - Make sure to check "Add to PATH" during installation

3. **"Missing packages"**
   - Run: `pip install -r requirements.txt`

4. **"Excel file not found"**
   - Make sure `myDataIn_excel _isbn10_hehe.xlsx` is in the same folder

5. **Scraper stops unexpectedly**
   - Check `scraping_progress.log` for error details
   - Restart the script - it will resume automatically

### Performance Tips:

- Close other browser windows
- Ensure stable internet connection
- Don't interrupt the scraper unnecessarily
- The scraper includes delays to avoid being blocked

## 📝 Progress Monitoring

- **Real-time**: Watch the console output
- **Log file**: Check `scraping_progress.log`
- **Results**: Check `isbn_reviews_output.csv` for partial results

## 🔧 Advanced Usage

### Custom Output File:
```bash
py isbn_scraper_optimized.py "myDataIn_excel _isbn10_hehe.xlsx" my_custom_output.csv
```

### Using Original Script:
```bash
py amazon_scraper_excel_resume.py "myDataIn_excel _isbn10_hehe.xlsx" asin_reviews_output_resume.csv
```

## ⚠️ Important Notes

- The scraper uses headless Chrome browser
- It includes random delays to avoid detection
- Only English reviews are collected
- Progress is saved after each ISBN
- You can safely stop and restart at any time

## 📞 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review `scraping_progress.log` for error details
3. Ensure all dependencies are installed
4. Verify your Excel file format 