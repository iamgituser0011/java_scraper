#!/usr/bin/env python3
"""
Amazon Rating Scraper - Python Version
Scrapes Amazon book reviews using ISBN numbers
"""

import sys
import time
import random
import csv
import re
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
    
    # Read ISBNs from input file
    with open(input_file, 'r', encoding='utf-8') as f:
        isbns = [line.strip() for line in f if line.strip() and 'E+' not in line]
    
    print(f"Found {len(isbns)} ISBNs to process")
    
    # Check if output file exists to determine if we need headers
    file_exists = False
    try:
        with open(output_file, 'r', newline='', encoding='utf-8') as f:
            file_exists = True
    except FileNotFoundError:
        pass
    
    # Open CSV file for writing
    with open(output_file, 'a', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['ISBN', 'user_names', 'user_ratings', 'title', 'review_date', 'Review']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # Write headers if file is new
        if not file_exists:
            writer.writeheader()
        
        for i, isbn in enumerate(isbns):
            print(f"Processing {i+1}/{len(isbns)}: {isbn}")
            title = "Not Found"
            
            try:
                # Search for the book
                driver.get(f"https://www.amazon.com/s?k={isbn}")
                wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.s-main-slot")))
                
                # Try to click on the first product
                try:
                    product_link = driver.find_element(By.CSS_SELECTOR, "span[data-component-type='s-product-image'] a")
                    product_link.click()
                except NoSuchElementException:
                    # Fallback: try to find any search result
                    results = driver.find_elements(By.CSS_SELECTOR, "div[data-component-type='s-search-result']")
                    if results:
                        results[0].find_element(By.CSS_SELECTOR, "h2 a").click()
                    else:
                        print(f"Skipped: ISBN not found -> {isbn}")
                        continue
                
                # Switch to new tab
                tabs = driver.window_handles
                driver.switch_to.window(tabs[-1])
                wait.until(EC.presence_of_element_located((By.ID, "productTitle")))
                
                # Get book title
                try:
                    title = driver.find_element(By.ID, "productTitle").text.strip()
                except NoSuchElementException:
                    pass
                
                # Find review link
                review_links = driver.find_elements(By.CSS_SELECTOR, "a[data-hook='see-all-reviews-link-foot'], a[href*='customerReviews']")
                if not review_links:
                    print(f"No review link for: {isbn}")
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
                                    'ISBN': f"={isbn}",
                                    'user_names': reviewer,
                                    'user_ratings': rating,
                                    'title': title,
                                    'review_date': review_date,
                                    'Review': review_text
                                })
                                collected += 1
                                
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
                print(f"Error processing {isbn}: {str(e)}")
                writer.writerow({
                    'ISBN': f"={isbn}",
                    'user_names': 'Error',
                    'user_ratings': '',
                    'title': 'Error',
                    'review_date': '',
                    'Review': ''
                })
            
            # Random delay between ISBNs (5-13 seconds)
            delay = 5 + random.randint(0, 8)
            print(f"Waiting {delay} seconds...")
            time.sleep(delay)
            
            # Longer pause after every 50 ISBNs (3-4 minutes)
            if (i + 1) % 50 == 0 and i + 1 < len(isbns):
                pause = 180 + random.randint(0, 60)
                print(f"Cooling down after 50 ISBNs. Waiting {pause} seconds...")
                time.sleep(pause)
            
            # Close extra tabs
            while len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
    
    driver.quit()
    print(f"✅ Scraping completed. Data saved to: {output_file}")

def main():
    if len(sys.argv) != 3:
        print("Usage: python amazon_scraper.py <input_isbn_file.txt> <output_reviews.csv>")
        print("Example: python amazon_scraper.py sample_isbns.txt reviews_output.csv")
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