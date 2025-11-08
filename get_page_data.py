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
from selenium.common.exceptions import NoSuchElementException

# Settings - just paste your base URL here
base_url = "https://clutch.co/logistics/manufacturing-companies?geona_id=840&industries=field_pp_if_manufacturing"
start_page = 1
OUTPUT_DIR = "clutch_pages"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_completed_pages():
    """Check which pages have already been successfully scraped"""
    completed_pages = []
    if os.path.exists(OUTPUT_DIR):
        for filename in os.listdir(OUTPUT_DIR):
            if filename.startswith("page_") and filename.endswith(".txt") and not filename.endswith("_FAILED.txt"):
                try:
                    # Extract page number from filename
                    page_num = int(filename.replace("page_", "").replace(".txt", ""))
                    file_path = os.path.join(OUTPUT_DIR, filename)
                    # Check if file has meaningful content
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if len(content.strip()) > 100:  # Has reasonable content
                            completed_pages.append(page_num)
                except (ValueError, Exception) as e:
                    continue
    return sorted(completed_pages)

def is_404_page(content):
    """Check if the page content indicates a 404/not found page"""
    if not content:
        return True
    
    # Indicators that this is a 404 page
    indicators = [
        "404 - Page not found",
        "This page gets",
        "A rare Clutch page that has 0 value",
        "Page not found",
        "404 Error",
        "The page you were looking for doesn't exist"
    ]
    
    content_lower = content.lower()
    for indicator in indicators:
        if indicator.lower() in content_lower:
            return True
    
    # Also check if content is too short (another sign of error page)
    if len(content.strip()) < 500:  # 404 pages tend to have less content
        return True
        
    return False

def get_next_pages_to_scrape(batch_size=50):
    """Get the next batch of pages to scrape, continuing from the highest completed page"""
    completed_pages = get_completed_pages()
    
    if not completed_pages:
        # If no pages completed yet, start from start_page
        next_page = start_page
    else:
        # Continue from the highest completed page + 1
        next_page = max(completed_pages) + 1
    
    return list(range(next_page, next_page + batch_size))

def random_delay(min_seconds, max_seconds):
    """Helper function for random delays between actions"""
    delay = random.uniform(min_seconds, max_seconds)
    time.sleep(delay)
    return delay

def setup_driver():
    """Setup and return Chrome driver connected to existing browser instance"""
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    # Use the existing Chrome instance with remote debugging
    driver = webdriver.Chrome(options=chrome_options)
    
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

def build_url(page_number):
    """Build the URL for a specific page number"""
    if page_number == 1:
        return base_url
    else:
        return f"{base_url}&page={page_number}"

def scrape_single_page(driver, page_number):
    """Scrape a single page using the existing browser instance"""
    print(f"--- Processing page {page_number} ---")
    
    url = build_url(page_number)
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
    
    # Check if this is a 404 page
    if is_404_page(content):
        print(f"🚫 Page {page_number} is a 404 page - reached the end!")
        return "END", content
    
    if content and len(content.strip()) > 100:
        # Save to file
        file_path = os.path.join(OUTPUT_DIR, f"page_{page_number}.txt")
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✓ Successfully saved page {page_number} ({len(content)} characters)")
        return "SUCCESS", content
    else:
        print(f"✗ Failed to copy meaningful content from page {page_number}")
        # Check if this might be a 404 due to very little content
        if len(content.strip()) < 500:
            print(f"🚫 Very little content - this might be the end.")
            return "END", content
        # Save empty file with note
        file_path = os.path.join(OUTPUT_DIR, f"page_{page_number}_FAILED.txt")
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"Failed to copy content from {url}")
        return "FAILED", content

def main():
    # Get the next batch of pages to scrape
    pages_to_scrape = get_next_pages_to_scrape(batch_size=50)
    completed_pages = get_completed_pages()
    
    print(f"\n📊 Progress Summary:")
    print(f"   Already completed: {completed_pages}")
    print(f"   Next pages to scrape: {pages_to_scrape}")
    
    if not pages_to_scrape:
        print("❌ No pages to scrape. Something might be wrong.")
        return
    
    print(f"\n🚀 Starting with page {pages_to_scrape[0]}...")
    
    # Setup driver once and reuse it for all pages
    print("Setting up browser connection...")
    driver = setup_driver()
    
    try:
        for page_number in pages_to_scrape:
            # Scrape one page at a time using the same browser
            status, content = scrape_single_page(driver, page_number)
            
            if status == "END":
                print(f"✅ Last valid page was {page_number - 1}")
                # Create a marker file to indicate we've reached the end
                end_marker_path = os.path.join(OUTPUT_DIR, "REACHED_END.txt")
                with open(end_marker_path, 'w', encoding='utf-8') as f:
                    f.write(f"Reached the end at page {page_number}. Last valid page was {page_number - 1}.\n")
                    f.write(f"Completed pages: {completed_pages}\n")
                print("🎉 All valid pages have been scraped!")
                break
            elif status == "SUCCESS":
                # Delay before next page - longer breaks sometimes
                if page_number != pages_to_scrape[-1]:  # If not the last page in this batch
                    if random.random() < 0.2:  # 20% chance of longer break
                        delay = random.uniform(12, 25)
                        print(f"  Taking a longer break... ({delay:.1f}s)")
                    else:
                        delay = random.uniform(6, 15)
                        print(f"  Waiting {delay:.1f} seconds before next page...")
                    time.sleep(delay)
                    # Browser stays on current page during the wait - no navigation to about:blank
            elif status == "ERROR":
                print(f"❌ Error scraping page {page_number}, moving to next page...")
                # Continue with next page even if this one failed
                
    except Exception as e:
        print(f"Error during scraping: {e}")
        print("Browser will remain open for debugging.")
        import traceback
        traceback.print_exc()
    finally:
        # Don't quit the driver - let the browser stay open with the last page
        print("Browser remains open with the last page.")

if __name__ == "__main__":
    # Check if we've already reached the end
    end_marker_path = os.path.join(OUTPUT_DIR, "REACHED_END.txt")
    if os.path.exists(end_marker_path):
        print("✅ Script has already reached the end of valid pages.")
        print("   Delete 'clutch_pages/REACHED_END.txt' to force restart.")
    else:
        # First, verify that Chrome is running with remote debugging
        try:
            test_driver = setup_driver()
            test_driver.get("about:blank")
            test_driver.quit()
            print("✅ Successfully connected to Chrome with remote debugging!")
            main()
        except Exception as e:
            print(f"❌ Failed to connect to Chrome with remote debugging on port 9222")
            print("Make sure you're running Chrome with:")
            print("/Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome \\")
            print("    --remote-debugging-port=9222 \\")
            print("    --user-data-dir=/tmp/chrome_debug_profile")
            exit(1)
        print("🎉 Scraping completed!")