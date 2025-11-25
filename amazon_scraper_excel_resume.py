#!/usr/bin/env python3
"""
Amazon Rating Scraper - Excel Version with Resume Functionality
Scrapes Amazon book reviews using ASIN/ISBN numbers from Excel files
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
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException

def is_english(text):
    """Check if text contains only ASCII characters"""
    try:
        text.encode('ascii')
        return True
    except UnicodeEncodeError:
        return False

def read_asins_from_excel(excel_file):
    """Read ISBNs from Excel file with enhanced ISBN support"""
    try:
        print(f"Reading ISBNs from: {excel_file}")
        
        # Read Excel file
        df = pd.read_excel(excel_file)
        print(f"Excel file loaded. Shape: {df.shape}")
        print(f"Columns found: {list(df.columns)}")
        
        # Try to find ISBN column with more comprehensive search
        asin_column = None
        possible_columns = ['ISBN', 'isbn', 'Isbn', 'ISBN10', 'isbn10', 'Isbn10', 'ASIN', 'asin', 'Asin']
        
        for col in possible_columns:
            if col in df.columns:
                asin_column = col
                break
        
        if asin_column is None:
            # If no specific column found, try the first column
            print(f"Warning: No ISBN column found. Using first column: {df.columns[0]}")
            asin_column = df.columns[0]
        
        # Extract ISBNs with better filtering for large datasets
        asins = []
        for idx, value in enumerate(df[asin_column]):
            if pd.notna(value):  # Check if value is not NaN
                asin = str(value).strip()
                # Enhanced filtering for ISBN format
                if (asin and 
                    asin != 'nan' and 
                    'E+' not in asin and 
                    len(asin) >= 10 and  # Minimum ISBN length
                    not asin.startswith('0') * 10):  # Avoid all-zero ISBNs
                    asins.append(asin)
        
        print(f"Found {len(asins)} valid ISBNs in column '{asin_column}'")
        
        # Show sample ISBNs for verification
        if asins:
            print(f"Sample ISBNs: {asins[:5]}")
        
        return asins
        
    except Exception as e:
        print(f"Error reading Excel file: {str(e)}")
        return []

def get_processed_asins(output_file):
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
    else:
        # Check multiple possible output files for resume
        possible_files = ["asin_reviews_output.csv", "isbn_reviews_output.csv", "asin_reviews_output_resume.csv"]
        for old_file in possible_files:
            if os.path.exists(old_file):
                try:
                    with open(old_file, 'r', newline='', encoding='utf-8') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            if row.get('ASIN'):
                                processed.add(row['ASIN'])
                    print(f"Found {len(processed)} already processed ISBNs from {old_file}")
                    break
                except Exception as e:
                    print(f"Error reading {old_file}: {str(e)}")
    return processed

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
    """Main scraping function with resume capability for large ISBN datasets"""
    
    print(f"Starting ISBN scraper at: {datetime.now()}")
    print(f"Input file: {input_file}")
    print(f"Output file: {output_file}")
    
    # Read ISBNs based on file type
    if input_file.lower().endswith(('.xlsx', '.xls')):
        all_asins = read_asins_from_excel(input_file)
    else:
        with open(input_file, 'r', encoding='utf-8') as f:
            all_asins = [line.strip() for line in f if line.strip() and 'E+' not in line]
    
    if not all_asins:
        print("No valid ISBNs found in input file!")
        return
    
    # Get already processed ISBNs
    processed_asins = get_processed_asins(output_file)
    
    # Filter out already processed ISBNs
    remaining_asins = [asin for asin in all_asins if asin not in processed_asins]
    
    if not remaining_asins:
        print("All ISBNs have already been processed!")
        return
    
    print(f"Processing {len(remaining_asins)} remaining ISBNs out of {len(all_asins)} total")
    print(f"Progress: {len(processed_asins)}/{len(all_asins)} completed ({len(processed_asins)/len(all_asins)*100:.1f}%)")
    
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
        for i, asin in enumerate(remaining_asins):
            current_progress = len(processed_asins) + i + 1
            print(f"\n[{current_progress}/{len(all_asins)}] Processing ISBN: {asin}")
            print(f"Progress: {current_progress/len(all_asins)*100:.1f}%")
            title = "Not Found"
            
            # Create new driver if needed
            if driver is None:
                try:
                    driver = create_driver()
                    wait = WebDriverWait(driver, 30)
                except Exception as e:
                    print(f"Error creating driver: {str(e)}")
                    continue
            
            try:
                # Search for the book using ASIN
                driver.get(f"https://www.amazon.com/dp/{asin}")
                wait.until(EC.presence_of_element_located((By.ID, "productTitle")))
                
                # Get book title
                try:
                    title = driver.find_element(By.ID, "productTitle").text.strip()
                    print(f"Book title: {title[:50]}...")
                except NoSuchElementException:
                    pass
                
                # Find review link
                review_links = driver.find_elements(By.CSS_SELECTOR, "a[data-hook='see-all-reviews-link-foot'], a[href*='customerReviews']")
                if not review_links:
                    print(f"No review link found for: {asin}")
                    writer.writerow({
                        'ASIN': asin,
                        'user_names': 'No Reviews',
                        'user_ratings': '',
                        'title': title,
                        'review_date': '',
                        'Review': ''
                    })
                    continue
                
                # Click on review link
                review_link = review_links[0]
                print(f"  Found review link: {review_link.get_attribute('href')}")
                driver.execute_script("arguments[0].scrollIntoView(true);", review_link)
                time.sleep(1)
                driver.execute_script("arguments[0].click();", review_link)
                time.sleep(3)
                
                # Switch to review tab
                tabs = driver.window_handles
                if len(tabs) > 1:
                    driver.switch_to.window(tabs[-1])
                    print(f"  Switched to review tab. URL: {driver.current_url}")
                else:
                    print(f"  No new tab opened, staying on current page. URL: {driver.current_url}")
                
                # Collect reviews with enhanced debugging
                collected = 0
                max_reviews = 15
                
                print(f"  Starting to collect reviews...")
                
                while collected < max_reviews:
                    time.sleep(3)  # Wait longer for page to load
                    
                    # Scroll down to trigger dynamic loading
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(2)
                    driver.execute_script("window.scrollTo(0, 0);")
                    time.sleep(2)
                    
                    # Try multiple selectors for review blocks
                    review_blocks = []
                    selectors = [
                        "//div[contains(@id,'customer_review')]",
                        "//div[@data-hook='review']",
                        "//div[contains(@class,'review')]",
                        "//div[@id='cm_cr-review_list']//div[contains(@class,'review')]"
                    ]
                    
                    for selector in selectors:
                        review_blocks = driver.find_elements(By.XPATH, selector)
                        if review_blocks:
                            print(f"  Found {len(review_blocks)} review blocks using selector: {selector}")
                            break
                    
                    if not review_blocks:
                        print(f"  No review blocks found. Current URL: {driver.current_url}")
                        # Try to find any review-related elements
                        try:
                            page_text = driver.find_element(By.TAG_NAME, "body").text
                            if "review" in page_text.lower():
                                print(f"  Page contains 'review' text, but no review blocks found")
                            else:
                                print(f"  Page doesn't seem to be a review page")
                        except:
                            pass
                        break
                    
                    # Wait for review content to load
                    time.sleep(3)
                    
                    # Try to scroll through reviews to trigger loading
                    for i, block in enumerate(review_blocks[:5]):  # Check first 5 reviews
                        try:
                            driver.execute_script("arguments[0].scrollIntoView(true);", block)
                            time.sleep(1)
                        except:
                            pass
                    
                    for block in review_blocks:
                        if collected >= max_reviews:
                            break
                        
                        try:
                            # Try multiple selectors for reviewer name
                            reviewer = ""
                            reviewer_selectors = [
                                "span.a-profile-name",
                                ".a-profile-name",
                                "[data-hook='reviewer']",
                                ".reviewer-name"
                            ]
                            for sel in reviewer_selectors:
                                try:
                                    reviewer = block.find_element(By.CSS_SELECTOR, sel).text.strip()
                                    if reviewer:
                                        break
                                except:
                                    continue
                            
                            # Try multiple selectors for review date
                            review_date = ""
                            date_selectors = [
                                "span[data-hook='review-date']",
                                ".review-date",
                                "[data-hook='review-date']"
                            ]
                            for sel in date_selectors:
                                try:
                                    review_date = block.find_element(By.CSS_SELECTOR, sel).text.strip()
                                    if review_date:
                                        break
                                except:
                                    continue
                            
                            # Try multiple selectors for review text
                            review_text = ""
                            text_selectors = [
                                "span[data-hook='review-body']",
                                "div[data-hook='review-collapsed']",
                                ".review-text",
                                "[data-hook='review-body']"
                            ]
                            for sel in text_selectors:
                                try:
                                    review_text = block.find_element(By.CSS_SELECTOR, sel).text.strip()
                                    if review_text:
                                        break
                                except:
                                    continue
                            
                            # Extract rating
                            rating = "N/A"
                            rating_selectors = [
                                "i.a-icon-star",
                                ".a-icon-star",
                                "[data-hook='review-star-rating'] i"
                            ]
                            for sel in rating_selectors:
                                try:
                                    rating_icon = block.find_element(By.CSS_SELECTOR, sel)
                                    class_attr = rating_icon.get_attribute("class")
                                    if class_attr and "a-star-" in class_attr:
                                        rating_match = re.search(r'a-star-(\d(?:-\d)?)', class_attr)
                                        if rating_match:
                                            rating = rating_match.group(1).replace("-", ".")
                                            break
                                except:
                                    continue
                            
                            # Extract review title
                            review_title = "No Title"
                            title_selectors = [
                                "a[data-hook='review-title']",
                                "span[data-hook='review-title']",
                                ".review-title"
                            ]
                            for sel in title_selectors:
                                try:
                                    title_element = block.find_element(By.CSS_SELECTOR, sel)
                                    review_title = title_element.text.strip()
                                    if review_title:
                                        break
                                except:
                                    continue
                            
                            # Only collect reviews with valid data
                            if reviewer and review_text and len(review_text) > 10:
                                # Only collect English reviews
                                if is_english(reviewer) and is_english(review_text):
                                    writer.writerow({
                                        'ASIN': asin,
                                        'user_names': reviewer,
                                        'user_ratings': rating,
                                        'title': review_title,
                                        'review_date': review_date,
                                        'Review': review_text
                                    })
                                    collected += 1
                                    print(f"  Collected review {collected}/{max_reviews} from {reviewer}")
                                else:
                                    print(f"  Skipping non-English review from {reviewer}")
                            else:
                                print(f"  Skipping incomplete review (reviewer: '{reviewer}', text length: {len(review_text)})")
                                if review_text:
                                    print(f"    Text preview: {review_text[:50]}...")
                                
                        except Exception as e:
                            print(f"  Error processing review block: {str(e)}")
                            continue
                    
                    # Try to go to next page
                    try:
                        next_selectors = [
                            "li.a-last a",
                            ".a-pagination .a-last a",
                            "[data-hook='pagination-bar'] .a-last a"
                        ]
                        next_button = None
                        for sel in next_selectors:
                            try:
                                next_button = driver.find_element(By.CSS_SELECTOR, sel)
                                break
                            except:
                                continue
                        
                        if next_button:
                            driver.execute_script("arguments[0].scrollIntoView(true);", next_button)
                            time.sleep(1)
                            next_button.click()
                            time.sleep(3)
                            print(f"  Moving to next page...")
                        else:
                            print(f"  No next page button found")
                            break
                    except NoSuchElementException:
                        print(f"  No more pages available")
                        break
                
                print(f"Successfully collected {collected} reviews for {asin}")
                        
            except WebDriverException as e:
                print(f"WebDriver error for {asin}: {str(e)}")
                # Close driver and create new one
                try:
                    driver.quit()
                except:
                    pass
                driver = None
                writer.writerow({
                    'ASIN': asin,
                    'user_names': 'WebDriver Error',
                    'user_ratings': '',
                    'title': 'No Title',
                    'review_date': '',
                    'Review': ''
                })
                continue
            except Exception as e:
                print(f"Error processing {asin}: {str(e)}")
                writer.writerow({
                    'ASIN': asin,
                    'user_names': 'Error',
                    'user_ratings': '',
                    'title': 'No Title',
                    'review_date': '',
                    'Review': ''
                })
            
            # Random delay between ASINs (5-13 seconds)
            delay = 5 + random.randint(0, 8)
            print(f"Waiting {delay} seconds...")
            time.sleep(delay)
            
            # Longer pause after every 50 ISBNs (3-4 minutes)
            if current_progress % 50 == 0 and i + 1 < len(remaining_asins):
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

def main():
    if len(sys.argv) != 3:
        print("Usage: py amazon_scraper_excel_resume.py <input_file.xlsx> <output_reviews.csv>")
        print("Example: py amazon_scraper_excel_resume.py myDataIn_excel _isbn10_hehe.xlsx isbn_reviews_output.csv")
        print("\nSupported input formats:")
        print("- Excel files (.xlsx, .xls)")
        print("- Text files (.txt)")
        print("\nThis version will resume from where it left off if interrupted.")
        print("Optimized for large ISBN datasets (5 lakh+ ISBNs)")
        return
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    try:
        scrape_amazon_reviews(input_file, output_file)
    except KeyboardInterrupt:
        print("\n⚠️ Scraping interrupted by user. Progress has been saved.")
        print("You can restart the script to continue from where it left off.")
        print("Check the output file for partial results.")
    except Exception as e:
        print(f"❌ Error during scraping: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 