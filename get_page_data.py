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

def random_delay(min_seconds, max_seconds):
    """Helper function for random delays between actions"""
    delay = random.uniform(min_seconds, max_seconds)
    time.sleep(delay)
    return delay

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

def human_like_scroll(driver):
    """Scroll like a human with variable speed and pauses"""
    print("  Scrolling to load content...")
    
    # Scroll down in multiple steps with varying speeds
    scroll_steps = [
        (0, 300, 0.8, 1.2),   # Small initial scroll
        (300, 800, 0.5, 0.8), # Medium scroll
        (800, 1500, 0.3, 0.6), # Faster scroll
        (1500, "bottom", 1.0, 1.5) # Final scroll to bottom
    ]
    
    for start, end, min_speed, max_speed in scroll_steps:
        if end == "bottom":
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        else:
            driver.execute_script(f"window.scrollTo({start}, {end});")
        
        # Random pause between scrolls
        pause = random_delay(0.2, 0.8)
        
        # Random scroll speed variation
        scroll_delay = random_delay(min_speed, max_speed)

def copy_page_content(driver):
    """Use keyboard shortcuts to select all and copy page content with human-like timing"""
    try:
        # Clear clipboard first
        pyperclip.copy("")
        
        # Random short pause before starting
        random_delay(0.3, 0.7)
        
        # Click on body to ensure focus - with slight mouse movement simulation
        body = driver.find_element(By.TAG_NAME, "body")
        body.click()
        delay = random_delay(0.5, 1.2)
        print(f"  Focused page (waited {delay:.1f}s)")
        
        # Method 1: Select All + Copy using keyboard shortcuts
        print("  Selecting all content...")
        actions = ActionChains(driver)
        
        # Press Ctrl+A with slight delay between key actions
        actions.key_down(Keys.CONTROL)
        random_delay(0.1, 0.3)  # Tiny delay between key down and key press
        actions.send_keys('a')
        random_delay(0.1, 0.3)  # Tiny delay before key up
        actions.key_up(Keys.CONTROL)
        actions.perform()
        
        # Wait for selection to complete - variable time
        selection_delay = random_delay(0.8, 1.5)
        print(f"  Content selected (waited {selection_delay:.1f}s)")
        
        # Brief pause before copy
        random_delay(0.4, 0.9)
        
        print("  Copying to clipboard...")
        # Press Ctrl+C with slight delays
        actions = ActionChains(driver)
        actions.key_down(Keys.CONTROL)
        random_delay(0.1, 0.25)
        actions.send_keys('c')
        random_delay(0.1, 0.25)
        actions.key_up(Keys.CONTROL)
        actions.perform()
        
        # Give time for copy to complete - variable based on content size
        copy_delay = random_delay(1.2, 2.5)
        print(f"  Content copied (waited {copy_delay:.1f}s)")
        
        # Get clipboard content
        content = pyperclip.paste()
        
        if content and len(content.strip()) > 100:
            return content
        
        # Method 2: If first method fails, try alternative approach
        print("  Method 1 failed, trying alternative...")
        random_delay(1.0, 2.0)  # Longer pause before retry
        
        body.click()
        random_delay(0.3, 0.8)
        
        # Use JavaScript to select all as fallback
        driver.execute_script("document.execCommand('selectAll', false, null);")
        random_delay(0.5, 1.2)
        driver.execute_script("document.execCommand('copy', false, null);")
        random_delay(1.0, 2.0)
        
        content = pyperclip.paste()
        return content
        
    except Exception as e:
        print(f"  Error during copy: {e}")
        return ""

def main():
    print("Setting up Chrome driver...")
    setup_delay = random_delay(1.0, 3.0)  # Random setup time
    driver = setup_driver()
    
    try:
        for page_number in range(start_page, start_page + max_pages):
            url = base_url.format(page_number)
            print(f"\n--- Processing page {page_number} ---")
            print(f"URL: {url}")
            
            # Random delay before navigation
            pre_nav_delay = random_delay(0.5, 2.0)
            
            # Navigate to page
            driver.get(url)
            print("  Page loaded, waiting for content...")
            
            # Wait for page to fully load - variable time based on page complexity
            initial_load = random_delay(3.5, 7.5)
            print(f"  Initial load complete (waited {initial_load:.1f}s)")
            
            # Human-like scrolling behavior
            human_like_scroll(driver)
            
            # Random pause after scrolling
            post_scroll_delay = random_delay(0.8, 1.8)
            
            # Scroll back to top with variable speed
            print("  Returning to top...")
            scroll_top_speed = random_delay(0.5, 1.2)
            driver.execute_script("window.scrollTo(0, 0);")
            
            # Brief pause before starting copy process
            random_delay(0.5, 1.2)
            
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
            
            # Delay before next page - longer breaks sometimes
            if page_number < start_page + max_pages - 1:
                if random.random() < 0.2:  # 20% chance of longer break
                    delay = random.uniform(12, 25)
                    print(f"  Taking a longer break... ({delay:.1f}s)")
                else:
                    delay = random.uniform(6, 15)
                    print(f"  Waiting {delay:.1f} seconds before next page...")
                time.sleep(delay)
            else:
                final_delay = random_delay(3, 8)
                print(f"All pages completed! Browser will close in {final_delay:.1f} seconds...")

    except Exception as e:
        print(f"Error during scraping: {e}")
        print("Browser will remain open for debugging. Close it manually when done.")
        debug_delay = random_delay(2, 5)
        input("Press Enter to close browser...")
    
    finally:
        driver.quit()
        print("Browser closed.")

if __name__ == "__main__":
    main()
    print("🎉 Scraping completed!")