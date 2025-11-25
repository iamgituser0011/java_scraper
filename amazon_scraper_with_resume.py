#!/usr/bin/env python3
"""
Amazon Rating Scraper - With Resume Functionality
Scrapes Amazon book reviews using ASIN/ISBN numbers from Excel files
Continues from where it left off if interrupted
"""

import sys
import time
import random
import csv
import re
import pandas as pd
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException

def isbn13_to_isbn10(isbn13):
    """Convert ISBN13 to ISBN10"""
    if len(isbn13) != 13 or not isbn13.isdigit():
        return isbn13
    
    # Remove the first 3 digits (978) and last digit (check digit)
    isbn10_base = isbn13[3:12]
    
    # Calculate check digit for ISBN10
    total = 0
    for i in range(9):
        total += int(isbn10_base[i]) * (10 - i)
    
    check_digit = (11 - (total % 11)) % 11
    if check_digit == 10:
        check_digit = 'X'
    
    return isbn10_base + str(check_digit)

def is_english(text):
    """Check if text contains only ASCII characters"""
    try:
        text.encode('ascii')
        return True
    except UnicodeEncodeError:
        return False

def read_asins_from_excel(excel_file):
    """Read ASINs from Excel file and maintain sequence"""
    try:
        # Read Excel file
        df = pd.read_excel(excel_file)
        
        # Try to find ASIN/ISBN column
        asin_column = None
        possible_columns = ['ASIN', 'ISBN', 'asin', 'isbn', 'Asin', 'Isbn', 'ISBN10', 'isbn10', 'Isbn10']
        
        for col in possible_columns:
            if col in df.columns:
                asin_column = col
                break
        
        if asin_column is None:
            # If no specific column found, try the first column
            print(f"Warning: No ASIN/ISBN column found. Using first column: {df.columns[0]}")
            asin_column = df.columns[0]
        
        # Extract ASINs maintaining sequence
        asins = []
        for idx, value in enumerate(df[asin_column]):
            if pd.notna(value):  # Check if value is not NaN
                asin = str(value).strip()
                if asin and asin != 'nan' and 'E+' not in asin:
                    asins.append(asin)
                else:
                    asins.append("")  # Keep empty for missing values
            else:
                asins.append("")  # Keep empty for NaN values
        
        print(f"Found {len([a for a in asins if a])} valid ASINs in column '{asin_column}'")
        return asins
        
    except Exception as e:
        print(f"Error reading Excel file: {str(e)}")
        return []

def get_last_processed_index(output_file):
    """Get the last processed index from output file"""
    if not os.path.exists(output_file):
        return 0
    
    try:
        with open(output_file, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            processed_isbns = set()
            for row in reader:
                if row.get('ISBN10') and row['ISBN10'] not in ['', 'Error', 'No Reviews', 'Driver Error']:
                    processed_isbns.add(row['ISBN10'])
            return len(processed_isbns)
    except Exception as e:
        print(f"Error reading existing output file: {str(e)}")
        return 0

def create_driver():
    """Create and return a new Chrome driver with options"""
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1200,800")
    chrome_options.add_argument("--disable-web-security")
    chrome_options.add_argument("--disable-features=VizDisplayCompositor")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    return webdriver.Chrome(options=chrome_options)

def scrape_amazon_reviews(input_file, output_file):
    """Main scraping function with resume capability"""
    
    # Read ASINs based on file type
    if input_file.lower().endswith(('.xlsx', '.xls')):
        all_asins = read_asins_from_excel(input_file)
    else:
        with open(input_file, 'r', encoding='utf-8') as f:
            all_asins = [line.strip() for line in f if line.strip() and 'E+' not in line]
    
    if not all_asins:
        print("No ASINs found in input file!")
        return
    
    # Get the last processed index
    last_processed = get_last_processed_index(output_file)
    print(f"Found {last_processed} already processed ISBNs")
    print(f"Starting from ISBN #{last_processed + 1}")
    print(f"Remaining ISBNs to process: {len(all_asins) - last_processed}")
    
    # Check if output file exists to determine if we need headers
    file_exists = os.path.exists(output_file)
    
    # Open CSV file for writing (append mode for resume functionality)
    with open(output_file, 'a', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['ISBN10', 'user_names', 'user_ratings', 'title', 'review_date', 'Review']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Write headers if file is new
        if not file_exists:
            writer.writeheader()
        
        driver = None
        for i in range(last_processed, len(all_asins)):
            asin = all_asins[i]
            print(f"Processing {i+1}/{len(all_asins)}: {asin}")
            
            # Skip empty ASINs but write empty row to maintain sequence
            if not asin:
                writer.writerow({
                    'ISBN10': '',
                    'user_names': '',
                    'user_ratings': '',
                    'title': '',
                    'review_date': '',
                    'Review': ''
                })
                continue
            
            # Convert ISBN13 to ISBN10
            isbn10 = isbn13_to_isbn10(asin)
            title = "Not Found"
            
            # Create new driver if needed
            if driver is None:
                try:
                    driver = create_driver()
                    wait = WebDriverWait(driver, 30)
                except Exception as e:
                    print(f"Error creating driver: {str(e)}")
                    writer.writerow({
                        'ISBN10': isbn10,
                        'user_names': 'Driver Error',
                        'user_ratings': '',
                        'title': 'Error',
                        'review_date': '',
                        'Review': ''
                    })
                    continue
            
            try:
                # Search for the book using ASIN
                driver.get(f"https://www.amazon.com/dp/{asin}")
                wait.until(EC.presence_of_element_located((By.ID, "productTitle")))
                
                # Get book title
                try:
                    title = driver.find_element(By.ID, "productTitle").text.strip()
                except NoSuchElementException:
                    pass
                
                # Find review link
                review_links = driver.find_elements(By.CSS_SELECTOR, "a[data-hook='see-all-reviews-link-foot'], a[href*='customerReviews']")
                if not review_links:
                    print(f"No review link for: {asin}")
                    writer.writerow({
                        'ISBN10': isbn10,
                        'user_names': 'No Reviews',
                        'user_ratings': '',
                        'title': title,
                        'review_date': '',
                        'Review': ''
                    })
                    continue
                
                # Click on review link
                review_link = review_links[0]
                driver.execute_script("arguments[0].scrollIntoView(true);", review_link)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", review_link)
                time.sleep(2)
                
                # Switch to review tab
                tabs = driver.window_handles
                driver.switch_to.window(tabs[-1])
                
                # Collect reviews
                collected = 0
                reviews_data = []
                
                while collected < 15:
                    time.sleep(2)
                    review_blocks = driver.find_elements(By.XPATH, "//div[contains(@id,'customer_review')]")
                    
                    for block in review_blocks:
                        if collected >= 15:
                            break
                        
                        try:
                            reviewer = block.find_element(By.CSS_SELECTOR, "span.a-profile-name").text.strip()
                            review_date = block.find_element(By.CSS_SELECTOR, "span[data-hook='review-date']").text.strip()
                            review_text = block.find_element(By.CSS_SELECTOR, "span[data-hook='review-body'], div[data-hook='review-collapsed']").text.strip()
                            
                            # Extract review title (not book title)
                            review_title = "No Title"
                            try:
                                title_element = block.find_element(By.CSS_SELECTOR, "a[data-hook='review-title'], span[data-hook='review-title']")
                                review_title = title_element.text.strip()
                            except NoSuchElementException:
                                pass
                            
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
                            
                            # Only collect English reviews
                            if is_english(reviewer) and is_english(review_text):
                                reviews_data.append({
                                    'ISBN10': isbn10,
                                    'user_names': reviewer,
                                    'user_ratings': rating,
                                    'title': review_title,  # Use review title instead of book title
                                    'review_date': review_date,
                                    'Review': review_text
                                })
                                collected += 1
                                print(f"  Collected review {collected}/15")
                                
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
                
                # Write all collected reviews
                if reviews_data:
                    for review in reviews_data:
                        writer.writerow(review)
                else:
                    # Write empty row if no reviews collected
                    writer.writerow({
                        'ISBN10': isbn10,
                        'user_names': 'No Reviews',
                        'user_ratings': '',
                        'title': 'No Review Title',
                        'review_date': '',
                        'Review': ''
                    })
                        
            except WebDriverException as e:
                print(f"WebDriver error for {asin}: {str(e)}")
                # Close driver and create new one
                try:
                    driver.quit()
                except:
                    pass
                driver = None
                writer.writerow({
                    'ISBN10': isbn10,
                    'user_names': 'WebDriver Error',
                    'user_ratings': '',
                    'title': 'Error',
                    'review_date': '',
                    'Review': ''
                })
                continue
            except Exception as e:
                print(f"Error processing {asin}: {str(e)}")
                writer.writerow({
                    'ISBN10': isbn10,
                    'user_names': 'Error',
                    'user_ratings': '',
                    'title': 'Error',
                    'review_date': '',
                    'Review': ''
                })
            
            # Random delay between ASINs (5-13 seconds)
            delay = 5 + random.randint(0, 8)
            print(f"Waiting {delay} seconds...")
            time.sleep(delay)
            
            # Longer pause after every 50 ASINs (3-4 minutes)
            if (i + 1) % 50 == 0 and i + 1 < len(all_asins):
                pause = 180 + random.randint(0, 60)
                print(f"Cooling down after 50 ASINs. Waiting {pause} seconds...")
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
    
    print(f"✅ Scraping completed. Data saved to: {output_file}")

def main():
    if len(sys.argv) != 3:
        print("Usage: py amazon_scraper_with_resume.py <input_file.xlsx> <output_reviews.csv>")
        print("Example: py amazon_scraper_with_resume.py myDataIn_excel _isbn10_hehe.xlsx reviews_with_resume.csv")
        print("\nThis version:")
        print("- Automatically resumes from where it left off")
        print("- Extracts review titles (not book titles)")
        print("- Maintains exact sequence from input file")
        print("- Safe to stop and restart anytime")
        return
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    try:
        scrape_amazon_reviews(input_file, output_file)
    except KeyboardInterrupt:
        print("\n⚠️ Scraping interrupted by user. Progress has been saved.")
        print("You can restart the script to continue from where it left off.")
    except Exception as e:
        print(f"❌ Error during scraping: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 