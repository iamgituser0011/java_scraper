#!/usr/bin/env python3
"""
Amazon Rating Scraper - Optimized for Large ISBN Datasets
Scrapes Amazon book reviews using ISBN numbers from Excel files with enhanced resume functionality
"""

import sys
import time
import random
import csv
import re
import pandas as pd
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_condit_ions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException

def is_english(text):
    """Check if text contains only ASCII characters"""
    try:
        text.encode('ascii')
        return True
    except UnicodeEncodeError:
        return False

def read_isbns_from_excel(excel_file):
    """Read ISBNs from Excel file with enhanced error handling"""
    try:
        print(f"Reading ISBNs from: {excel_file}")
        
        # Read Excel file
        df = pd.read_excel(excel_file)
        print(f"Excel file loaded. Shape: {df.shape}")
        print(f"Columns found: {list(df.columns)}")
        
        # Try to find ISBN column
        isbn_column = None
        possible_columns = ['ISBN', 'isbn', 'Isbn', 'ISBN10', 'isbn10', 'Isbn10', 'ASIN', 'asin', 'Asin']
        
        for col in possible_columns:
            if col in df.columns:
                isbn_column = col
                break
        
        if isbn_column is None:
            # If no specific column found, try the first column
            print(f"Warning: No ISBN column found. Using first column: {df.columns[0]}")
            isbn_column = df.columns[0]
        
        # Extract ISBNs with better filtering
        isbns = []
        for idx, value in enumerate(df[isbn_column]):
            if pd.notna(value):  # Check if value is not NaN
                isbn = str(value).strip()
                # Filter out invalid values
                if (isbn and 
                    isbn != 'nan' and 
                    'E+' not in isbn and 
                    len(isbn) >= 10 and  # Minimum ISBN length
                    not isbn.startswith('0') * 10):  # Avoid all-zero ISBNs
                    isbns.append(isbn)
        
        print(f"Found {len(isbns)} valid ISBNs in column '{isbn_column}'")
        
        # Show sample ISBNs
        if isbns:
            print(f"Sample ISBNs: {isbns[:5]}")
        
        return isbns
        
    except Exception as e:
        print(f"Error reading Excel file: {str(e)}")
        import traceback
        traceback.print_exc()
        return []

def get_processed_isbns(output_file):
    """Get list of already processed ISBNs from output file"""
    processed = set()
    if os.path.exists(output_file):
        try:
            with open(output_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row.get('ASIN'):  # Using ASIN field for ISBN
                        processed.add(row['ASIN'])
            print(f"Found {len(processed)} already processed ISBNs")
        except Exception as e:
            print(f"Error reading existing output file: {str(e)}")
    return processed

def create_driver():
    """Create and return a new Chrome driver with optimized options"""
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1200,800")
    chrome_options.add_argument("--disable-web-security")
    chrome_options.add_argument("--disable-features=VizDisplayCompositor")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-plugins")
    chrome_options.add_argument("--disable-images")  # Faster loading
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    return webdriver.Chrome(options=chrome_options)

def save_progress_log(isbn, status, output_file):
    """Save progress to a log file"""
    log_file = "scraping_progress.log"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"{timestamp} - {isbn} - {status}\n")

def scrape_amazon_reviews(input_file, output_file):
    """Main scraping function with enhanced resume capability"""
    
    print(f"Starting ISBN scraper at: {datetime.now()}")
    print(f"Input file: {input_file}")
    print(f"Output file: {output_file}")
    
    # Read ISBNs
    all_isbns = read_isbns_from_excel(input_file)
    
    if not all_isbns:
        print("No valid ISBNs found in input file!")
        return
    
    # Get already processed ISBNs
    processed_isbns = get_processed_isbns(output_file)
    
    # Filter out already processed ISBNs
    remaining_isbns = [isbn for isbn in all_isbns if isbn not in processed_isbns]
    
    if not remaining_isbns:
        print("All ISBNs have already been processed!")
        return
    
    print(f"Processing {len(remaining_isbns)} remaining ISBNs out of {len(all_isbns)} total")
    print(f"Progress: {len(processed_isbns)}/{len(all_isbns)} completed ({len(processed_isbns)/len(all_isbns)*100:.1f}%)")
    
    # Check if output file exists to determine if we need headers
    file_exists = os.path.exists(output_file)
    
    # Open CSV file for writing
    with open(output_file, 'a', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['ASIN', 'user_names', 'user_ratings', 'title', 'review_date', 'Review']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Write headers if file is new
        if not file_exists:
            writer.writeheader()
        
        driver = None
        consecutive_errors = 0
        max_consecutive_errors = 5
        
        for i, isbn in enumerate(remaining_isbns):
            current_progress = len(processed_isbns) + i + 1
            print(f"\n[{current_progress}/{len(all_isbns)}] Processing ISBN: {isbn}")
            print(f"Progress: {current_progress/len(all_isbns)*100:.1f}%")
            
            title = "Not Found"
            
            # Create new driver if needed
            if driver is None:
                try:
                    driver = create_driver()
                    wait = WebDriverWait(driver, 30)
                    print("New Chrome driver created")
                except Exception as e:
                    print(f"Error creating driver: {str(e)}")
                    save_progress_log(isbn, f"Driver Error: {str(e)}", output_file)
                    continue
            
            try:
                # Search for the book using ISBN
                driver.get(f"https://www.amazon.com/dp/{isbn}")
                
                # Wait for page to load
                try:
                    wait.until(EC.presence_of_element_located((By.ID, "productTitle")))
                except TimeoutException:
                    print(f"Timeout waiting for product page: {isbn}")
                    save_progress_log(isbn, "Timeout - Product page", output_file)
                    writer.writerow({
                        'ASIN': isbn,
                        'user_names': 'Timeout',
                        'user_ratings': '',
                        'title': 'No Title',
                        'review_date': '',
                        'Review': ''
                    })
                    consecutive_errors += 1
                    continue
                
                # Get book title
                try:
                    title = driver.find_element(By.ID, "productTitle").text.strip()
                    print(f"Book title: {title[:50]}...")
                except NoSuchElementException:
                    pass
                
                # Find review link
                review_links = driver.find_elements(By.CSS_SELECTOR, "a[data-hook='see-all-reviews-link-foot'], a[href*='customerReviews']")
                if not review_links:
                    print(f"No review link found for: {isbn}")
                    save_progress_log(isbn, "No review link", output_file)
                    writer.writerow({
                        'ASIN': isbn,
                        'user_names': 'No Reviews',
                        'user_ratings': '',
                        'title': title,
                        'review_date': '',
                        'Review': ''
                    })
                    consecutive_errors += 1
                    continue
                
                # Click on review link
                review_link = review_links[0]
                driver.execute_script("arguments[0].scrollIntoView(true);", review_link)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", review_link)
                time.sleep(2)
                
                # Switch to review tab
                tabs = driver.window_handles
                if len(tabs) > 1:
                    driver.switch_to.window(tabs[-1])
                
                # Collect reviews
                collected = 0
                max_reviews = 15
                
                while collected < max_reviews:
                    time.sleep(2)
                    review_blocks = driver.find_elements(By.XPATH, "//div[contains(@id,'customer_review')]")
                    
                    if not review_blocks:
                        print("No review blocks found on this page")
                        break
                    
                    for block in review_blocks:
                        if collected >= max_reviews:
                            break
                        
                        try:
                            reviewer = block.find_element(By.CSS_SELECTOR, "span.a-profile-name").text.strip()
                            review_date = block.find_element(By.CSS_SELECTOR, "span[data-hook='review-date']").text.strip()
                            review_text = block.find_element(By.CSS_SELECTOR, "span[data-hook='review-body'], div[data-hook='review-collapsed']").text.strip()
                            
                            # Extract rating
                            rating = "N/A"
                            try:
                                rating_icon = block.find_element(By.CSS_SELECTOR, "i.a-icon-star")
                                class_attr = rating_icon.get_attribute("class")
                                if class_attr and "a-star-" in class_attr:
                                    rating_match = re.search(r'a-star-(\d(?:-\d)?)', class_attr)
                                    if rating_match:
                                        rating = rating_match.group(1).replace("-", ".")
                            except NoSuchElementException:
                                pass
                            
                            # Extract review title
                            review_title = "No Title"
                            try:
                                title_element = block.find_element(By.CSS_SELECTOR, "a[data-hook='review-title'], span[data-hook='review-title']")
                                review_title = title_element.text.strip()
                            except NoSuchElementException:
                                pass
                            
                            # Only collect English reviews
                            if is_english(reviewer) and is_english(review_text):
                                writer.writerow({
                                    'ASIN': isbn,
                                    'user_names': reviewer,
                                    'user_ratings': rating,
                                    'title': review_title,
                                    'review_date': review_date,
                                    'Review': review_text
                                })
                                collected += 1
                                print(f"  Collected review {collected}/{max_reviews}")
                                
                        except Exception as e:
                            continue
                    
                    # Try to go to next page
                    try:
                        next_button = driver.find_element(By.CSS_SELECTOR, "li.a-last a")
                        driver.execute_script("arguments[0].scrollIntoView(true);", next_button)
                        time.sleep(1)
                        next_button.click()
                        time.sleep(2)
                    except NoSuchElementException:
                        break
                
                print(f"Successfully collected {collected} reviews for {isbn}")
                save_progress_log(isbn, f"Success - {collected} reviews", output_file)
                consecutive_errors = 0  # Reset error counter on success
                        
            except WebDriverException as e:
                print(f"WebDriver error for {isbn}: {str(e)}")
                save_progress_log(isbn, f"WebDriver Error: {str(e)}", output_file)
                # Close driver and create new one
                try:
                    driver.quit()
                except:
                    pass
                driver = None
                writer.writerow({
                    'ASIN': isbn,
                    'user_names': 'WebDriver Error',
                    'user_ratings': '',
                    'title': 'No Title',
                    'review_date': '',
                    'Review': ''
                })
                consecutive_errors += 1
                continue
            except Exception as e:
                print(f"Error processing {isbn}: {str(e)}")
                save_progress_log(isbn, f"General Error: {str(e)}", output_file)
                writer.writerow({
                    'ASIN': isbn,
                    'user_names': 'Error',
                    'user_ratings': '',
                    'title': 'No Title',
                    'review_date': '',
                    'Review': ''
                })
                consecutive_errors += 1
            
            # Check for too many consecutive errors
            if consecutive_errors >= max_consecutive_errors:
                print(f"Too many consecutive errors ({consecutive_errors}). Taking a longer break...")
                time.sleep(300)  # 5 minute break
                consecutive_errors = 0
            
            # Random delay between ISBNs (5-13 seconds)
            delay = 5 + random.randint(0, 8)
            print(f"Waiting {delay} seconds...")
            time.sleep(delay)
            
            # Longer pause after every 50 ISBNs (3-4 minutes)
            if current_progress % 50 == 0 and i + 1 < len(remaining_isbns):
                pause = 180 + random.randint(0, 60)
                print(f"Cooling down after 50 ISBNs. Waiting {pause} seconds...")
                time.sleep(pause)
            
            # Close extra tabs
            try:
                while len(driver.window_handles) > 1:
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])
            except:
                pass
    
    # Clean up
    if driver:
        try:
            driver.quit()
        except:
            pass
    
    print(f"\n✅ Scraping completed at: {datetime.now()}")
    print(f"Data saved to: {output_file}")
    print(f"Progress log saved to: scraping_progress.log")

def main():
    if len(sys.argv) != 3:
        print("Usage: py isbn_scraper_optimized.py <input_file.xlsx> <output_reviews.csv>")
        print("Example: py isbn_scraper_optimized.py myDataIn_excel _isbn10_hehe.xlsx isbn_reviews_output.csv")
        print("\nThis optimized version includes:")
        print("- Enhanced error handling and recovery")
        print("- Progress tracking and logging")
        print("- Automatic resume functionality")
        print("- Better handling of large datasets")
        return
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    try:
        scrape_amazon_reviews(input_file, output_file)
    except KeyboardInterrupt:
        print("\n⚠️ Scraping interrupted by user. Progress has been saved.")
        print("You can restart the script to continue from where it left off.")
        print("Check scraping_progress.log for detailed progress information.")
    except Exception as e:
        print(f"❌ Error during scraping: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 