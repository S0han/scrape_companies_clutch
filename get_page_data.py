import time
import random
import os
import pyperclip
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys

# Settings
base_url = "https://clutch.co/logistics/manufacturing-companies?page={}&related_services=field_pp_sl_product_design"
start_page = 2
max_pages = 10
OUTPUT_DIR = "clutch_pages"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def setup_driver():
    """Setup and return Chrome driver with visible browser"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1200,800")
    # Remove automation flags to avoid detection
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    # Mask automation
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def copy_page_content(driver):
    """Use keyboard shortcuts to select all and copy page content"""
    try:
        # Clear clipboard first
        pyperclip.copy("")
        
        # Click on body to ensure focus
        body = driver.find_element(By.TAG_NAME, "body")
        body.click()
        time.sleep(1)
        
        # Method 1: Select All + Copy using keyboard shortcuts
        print("  Selecting all content...")
        actions = ActionChains(driver)
        actions.key_down(Keys.CONTROL).send_keys('a').key_up(Keys.CONTROL).perform()
        time.sleep(1)
        
        print("  Copying to clipboard...")
        actions.key_down(Keys.CONTROL).send_keys('c').key_up(Keys.CONTROL).perform()
        time.sleep(2)  # Give time for copy to complete
        
        # Get clipboard content
        content = pyperclip.paste()
        
        if content and len(content.strip()) > 100:
            return content
        
        # Method 2: If first method fails, try alternative approach
        print("  Method 1 failed, trying alternative...")
        body.click()
        time.sleep(0.5)
        
        # Use JavaScript to select all as fallback
        driver.execute_script("document.execCommand('selectAll', false, null);")
        time.sleep(1)
        driver.execute_script("document.execCommand('copy', false, null);")
        time.sleep(2)
        
        content = pyperclip.paste()
        return content
        
    except Exception as e:
        print(f"  Error during copy: {e}")
        return ""

def main():
    print("Setting up Chrome driver...")
    driver = setup_driver()
    
    try:
        for page_number in range(start_page, start_page + max_pages):
            url = base_url.format(page_number)
            print(f"\n--- Processing page {page_number} ---")
            print(f"URL: {url}")
            
            # Navigate to page
            driver.get(url)
            print("  Page loaded, waiting for content...")
            
            # Wait for page to fully load
            time.sleep(random.uniform(4, 6))
            
            # Scroll to trigger any lazy loading
            print("  Scrolling to load all content...")
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            # Scroll back to top to ensure we're at the beginning
            driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(1)
            
            # Use keyboard copy method
            content = copy_page_content(driver)
            
            if content and len(content.strip()) > 100:
                # Save to file
                file_path = os.path.join(OUTPUT_DIR, f"page_{page_number}.txt")
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"✓ Successfully saved page {page_number} ({len(content)} characters)")
            else:
                print(f"✗ Failed to copy meaningful content from page {page_number}")
                # Save empty file with note
                file_path = os.path.join(OUTPUT_DIR, f"page_{page_number}_FAILED.txt")
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"Failed to copy content from {url}")
            
            # Delay before next page
            if page_number < start_page + max_pages - 1:
                delay = random.uniform(5, 10)
                print(f"Waiting {delay:.1f} seconds before next page...")
                time.sleep(delay)
            else:
                print("All pages completed! Browser will close in 5 seconds...")
                time.sleep(5)

    except Exception as e:
        print(f"Error during scraping: {e}")
        print("Browser will remain open for debugging. Close it manually when done.")
        input("Press Enter to close browser...")
    
    finally:
        driver.quit()
        print("Browser closed.")

if __name__ == "__main__":
    main()
    print("🎉 Scraping completed!")