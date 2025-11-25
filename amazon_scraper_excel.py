#!/usr/bin/env python3
"""
Amazon Rating Scraper - Excel Version
Scrapes Amazon book reviews using ASIN/ISBN numbers from Excel files
"""

import sys
import time
import random
import csv
import re
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException

def is_english(text):
    """Check if text contains only ASCII characters"""
    try:
        text.encode('ascii')
        return True
    except UnicodeEncodeError:
        return False

def read_asins_from_excel(excel_file):
    """Read ASINs from Excel file"""
    try:
        # Read Excel file
        df = pd.read_excel(excel_file)
        
        # Try to find ASIN/ISBN column
        asin_column = None
        possible_columns = ['ASIN', 'ISBN', 'asin', 'isbn', 'Asin', 'Isbn']
        
        for col in possible_columns:
            if col in df.columns:
                asin_column = col
                break
        
        if asin_column is None:
            # If no specific column found, try the first column
            print(f"Warning: No ASIN/ISBN column found. Using first column: {df.columns[0]}")
            asin_column = df.columns[0]
        
        # Extract ASINs
        asins = []
        for idx, value in enumerate(df[asin_column]):
            if pd.notna(value):  # Check if value is not NaN
                asin = str(value).strip()
                if asin and asin != 'nan' and 'E+' not in asin:
                    asins.append(asin)
        
        print(f"Found {len(asins)} ASINs in column '{asin_column}'")
        return asins
        
    except Exception as e:
        print(f"Error reading Excel file: {str(e)}")
        return []

def read_asins_from_txt(txt_file):
    """Read ASINs from text file"""
    try:
        with open(txt_file, 'r', encoding='utf-8') as f:
            asins = [line.strip() for line in f if line.strip() and 'E+' not in line]
        print(f"Found {len(asins)} ASINs in text file")
        return asins
    except Exception as e:
        print(f"Error reading text file: {str(e)}")
        return []

def scrape_amazon_reviews(input_file, output_file):
    """Main scraping function"""
    
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1200,800")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    # Initialize driver
    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 30)
    
    # Read ASINs based on file type
    if input_file.lower().endswith(('.xlsx', '.xls')):
        asins = read_asins_from_excel(input_file)
    else:
        asins = read_asins_from_txt(input_file)
    
    if not asins:
        print("No ASINs found in input file!")
        driver.quit()
        return
    
    # Check if output file exists to determine if we need headers
    file_exists = False
    try:
        with open(output_file, 'r', newline='', encoding='utf-8') as f:
            file_exists = True
    except FileNotFoundError:
        pass
    
    # Open CSV file for writing
    with open(output_file, 'a', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['ASIN', 'user_names', 'user_ratings', 'title', 'review_date', 'Review']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Write headers if file is new
        if not file_exists:
            writer.writeheader()
        
        for i, asin in enumerate(asins):
            print(f"Processing {i+1}/{len(asins)}: {asin}")
            title = "Not Found"
            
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
                                writer.writerow({
                                    'ASIN': asin,
                                    'user_names': reviewer,
                                    'user_ratings': rating,
                                    'title': title,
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
                        
            except Exception as e:
                print(f"Error processing {asin}: {str(e)}")
                writer.writerow({
                    'ASIN': asin,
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
            if (i + 1) % 50 == 0 and i + 1 < len(asins):
                pause = 180 + random.randint(0, 60)
                print(f"Cooling down after 50 ASINs. Waiting {pause} seconds...")
                time.sleep(pause)
            
            # Close extra tabs
            while len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
    
    driver.quit()
    print(f"✅ Scraping completed. Data saved to: {output_file}")

def main():
    if len(sys.argv) != 3:
        print("Usage: py amazon_scraper_excel.py <input_file.xlsx> <output_reviews.csv>")
        print("Example: py amazon_scraper_excel.py ASIN_List.xlsx reviews_output.csv")
        print("\nSupported input formats:")
        print("- Excel files (.xlsx, .xls)")
        print("- Text files (.txt)")
        return
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    try:
        scrape_amazon_reviews(input_file, output_file)
    except Exception as e:
        print(f"❌ Error during scraping: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 