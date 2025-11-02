import time
import random
import os
import json
import pyperclip
import subprocess
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ===== CONFIGURABLE SETTINGS =====
COMPANIES_FILE = "company_names/companies.txt"
TITLE_TO_SEARCH = "CEO"  # Change this to "CFO", "CTO", etc.
MAX_RUNS = 0  # Set to 0 for unlimited, or any number to limit runs (e.g., 25)
OUTPUT_DIR = "contacts"
PROGRESS_FILE = os.path.join(OUTPUT_DIR, "progress_tracker.json")
# =================================

os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_progress():
    """Load progress from JSON file"""
    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    
    # Initialize with current title
    return {
        "completed_companies": [],
        "failed_companies": [],
        "current_company": None,
        "start_time": None,
        "total_companies": 0,
        "current_title": TITLE_TO_SEARCH,
        "run_count": 0
    }

def save_progress(progress_data):
    """Save progress to JSON file"""
    progress_data["current_title"] = TITLE_TO_SEARCH  # Always update to current title
    with open(PROGRESS_FILE, 'w', encoding='utf-8') as f:
        json.dump(progress_data, f, indent=2)

def get_completed_companies():
    """Check which companies have already been successfully scraped for CURRENT title"""
    progress = load_progress()
    
    # If title changed, reset completed companies for this new title
    if progress.get("current_title") != TITLE_TO_SEARCH:
        print(f"🔄 Title changed from '{progress.get('current_title')}' to '{TITLE_TO_SEARCH}'. Resetting progress for new title.")
        progress["completed_companies"] = []
        progress["failed_companies"] = []
        progress["current_company"] = None
        progress["current_title"] = TITLE_TO_SEARCH
        progress["run_count"] = 0
        save_progress(progress)
    
    return progress.get("completed_companies", [])

def get_companies_to_process():
    """Get list of companies that haven't been processed yet for current title"""
    try:
        with open(COMPANIES_FILE, 'r', encoding='utf-8') as f:
            all_companies = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"❌ Companies file '{COMPANIES_FILE}' not found!")
        print(f"💡 Looking for: {os.path.abspath(COMPANIES_FILE)}")
        return []
    
    progress = load_progress()
    completed_companies = progress.get("completed_companies", [])
    failed_companies = progress.get("failed_companies", [])
    
    # Companies to process are those not completed and not permanently failed
    companies_to_process = [c for c in all_companies if c not in completed_companies and c not in failed_companies]
    
    # Apply MAX_RUNS limit if set
    if MAX_RUNS > 0:
        companies_to_process = companies_to_process[:MAX_RUNS]
    
    return companies_to_process, completed_companies, failed_companies, progress

def mark_company_complete(company_name, progress_data):
    """Mark a company as successfully completed"""
    if company_name not in progress_data["completed_companies"]:
        progress_data["completed_companies"].append(company_name)
    
    # Remove from failed if it was there (in case of retry success)
    if company_name in progress_data["failed_companies"]:
        progress_data["failed_companies"].remove(company_name)
    
    # Clear current company
    progress_data["current_company"] = None
    
    # Increment run count
    progress_data["run_count"] = progress_data.get("run_count", 0) + 1
    
    save_progress(progress_data)

def mark_company_failed(company_name, progress_data, reason=""):
    """Mark a company as failed (won't be retried)"""
    if company_name not in progress_data["failed_companies"]:
        progress_data["failed_companies"].append(company_name)
    
    # Clear current company
    progress_data["current_company"] = None
    
    # Increment run count
    progress_data["run_count"] = progress_data.get("run_count", 0) + 1
    
    save_progress(progress_data)
    
    # Also save failure reason to a separate file
    safe_company_name = company_name.replace(' ', '_').replace('/', '_')
    fail_file = os.path.join(OUTPUT_DIR, f"{safe_company_name}_{TITLE_TO_SEARCH}_FAILED.txt")
    with open(fail_file, 'w', encoding='utf-8') as f:
        f.write(f"Failed: {company_name}\n")
        f.write(f"Title: {TITLE_TO_SEARCH}\n")
        f.write(f"Reason: {reason}\n")
        f.write(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")

def update_current_company(company_name, progress_data):
    """Update the current company being processed"""
    progress_data["current_company"] = company_name
    save_progress(progress_data)

def random_delay(min_seconds, max_seconds):
    """Helper function for random delays between actions"""
    delay = random.uniform(min_seconds, max_seconds)
    time.sleep(delay)
    return delay

def human_like_mouse_movement(driver, element):
    """Simulate human-like mouse movement to element"""
    try:
        actions = ActionChains(driver)
        
        # Move to element with slight offset and variation
        actions.move_to_element_with_offset(element, 
                                          random.randint(-5, 5), 
                                          random.randint(-5, 5))
        random_delay(0.1, 0.3)
        actions.perform()
        
        # Small pause before click
        random_delay(0.2, 0.5)
        
    except Exception as e:
        print(f"  Mouse movement simulation failed: {e}")

def setup_driver():
    """Setup and return Chrome driver connected to existing browser"""
    chrome_options = Options()
    
    # Connect to existing Chrome instance on port 9222
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        print("✅ Successfully connected to existing Chrome browser!")
        return driver
    except Exception as e:
        print(f"❌ Could not connect to existing browser: {e}")
        print("💡 Make sure Chrome is running with remote debugging:")
        print("   On macOS: /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222")
        print("   Then run this script again.")
        exit(1)

def human_like_scroll(driver):
    """Scroll like a human with variable speed and pauses"""
    print("  Scrolling to load content...")
    
    scroll_steps = [
        (0, 300, 0.8, 1.2),
        (300, 800, 0.5, 0.8),
        (800, 1500, 0.3, 0.6),
        (1500, "bottom", 1.0, 1.5)
    ]
    
    for start, end, min_speed, max_speed in scroll_steps:
        if end == "bottom":
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        else:
            driver.execute_script(f"window.scrollTo({start}, {end});")
        
        random_delay(0.2, 0.8)
        random_delay(min_speed, max_speed)

def handle_human_verification(driver):
    """Check for human verification and only wait if it's actually blocking progress"""
    print("  🔍 Checking for human verification...")
    
    # Common verification indicators that actually block progress
    blocking_verification_indicators = [
        "//*[contains(text(), 'verify you are human')]",
        "//*[contains(text(), 'confirm you are not a robot')]",
        "//*[contains(text(), 'security check')]",
        "//iframe[contains(@src, 'recaptcha')]",
        "//div[@id='captcha']",
        "//*[contains(text(), 'Turing')]"
    ]
    
    # Check if we're actually blocked by verification
    is_blocked = False
    for indicator in blocking_verification_indicators:
        try:
            elements = driver.find_elements(By.XPATH, indicator)
            if elements and any(element.is_displayed() for element in elements):
                is_blocked = True
                print("  🛑 BLOCKING VERIFICATION DETECTED!")
                break
        except:
            continue
    
    if is_blocked:
        print("  ⏳ Please complete the verification in the browser...")
        print("  📝 The script will wait for you to pass the verification")
        
        # Wait for human to complete verification (up to 3 minutes)
        max_wait_time = 180  # 3 minutes
        start_time = time.time()
        last_status_time = start_time
        
        while time.time() - start_time < max_wait_time:
            # Check if verification is still present
            verification_still_present = False
            for indicator in blocking_verification_indicators:
                try:
                    elements = driver.find_elements(By.XPATH, indicator)
                    if elements and any(element.is_displayed() for element in elements):
                        verification_still_present = True
                        break
                except:
                    continue
            
            if not verification_still_present:
                print("  ✅ Verification passed! Continuing...")
                random_delay(2, 4)
                return True
            
            # Only print status every 30 seconds to avoid spam
            if time.time() - last_status_time > 30:
                elapsed = int(time.time() - start_time)
                print(f"  ⏰ Still waiting for verification... ({elapsed}s elapsed)")
                last_status_time = time.time()
            
            time.sleep(5)
        
        print("  ❌ Verification timeout reached. Continuing anyway...")
        return True  # Continue anyway after timeout
    
    # If no blocking verification found, just continue
    print("  ✅ No blocking verification detected")
    return True

def run_salesql_automation():
    """Run the Go automation script to click SalesQL tab and Reveal button"""
    try:
        print("  🚀 Running SalesQL automation script...")
        
        # Path to your compiled Go executable
        go_script_path = "./salesql_click_tab"
        
        # Check if the Go executable exists, if not build it
        if not os.path.exists(go_script_path):
            print("  🔨 Go executable not found, building...")
            result = subprocess.run(["go", "build", "salesql_click_tab.go"], capture_output=True, text=True)
            if result.returncode != 0:
                print(f"  ❌ Failed to build Go executable: {result.stderr}")
                return False
            print("  ✅ Go executable built successfully!")
        
        # Run the Go script
        print("  🖱️  Executing Go clicker...")
        result = subprocess.run([go_script_path], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("  ✅ SalesQL automation completed successfully!")
            if result.stdout:
                print(f"  📝 Output: {result.stdout}")
            return True
        else:
            print(f"  ❌ SalesQL automation failed with error: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"  ❌ Error running SalesQL automation: {e}")
        return False

def copy_salesql_contacts(driver):
    """Let Go automation handle SalesQL completely, then copy ALL page content"""
    try:
        pyperclip.copy("")  # Clear clipboard first
        
        print("  📂 Starting SalesQL automation...")
        
        # Run the Go automation script - let it handle everything
        automation_success = run_salesql_automation()
        
        if not automation_success:
            print("  ❌ SalesQL automation failed")
            return ""
        
        # Wait longer for everything to fully load after Go automation
        print("  ⏳ Waiting for data to fully load...")
        random_delay(4, 8)  # Increased wait time
        
        # Get current URL before copying
        current_url = driver.current_url
        print(f"  📍 Current URL: {current_url}")
        
        # Now select ALL page content (including SalesQL if open)
        print("  📋 Selecting ALL page content...")
        
        # Method 1: Try JavaScript approach first (more reliable)
        try:
            print("  🔧 Using JavaScript method to select and copy content...")
            content = driver.execute_script("""
                // Select all content
                document.execCommand('selectAll');
                
                // Copy to clipboard
                var success = document.execCommand('copy');
                
                if (success) {
                    // Get the selected text
                    var selection = window.getSelection();
                    return selection.toString();
                } else {
                    return "";
                }
            """)
            
            if content:
                content_with_url = f"URL: {current_url}\n" + "="*50 + "\n" + content
                print(f"  ✅ Successfully copied {len(content)} characters using JavaScript")
                return content_with_url
        except Exception as js_error:
            print(f"  ⚠️  JavaScript method failed: {js_error}")
        
        # Method 2: Fallback to traditional Ctrl+A/Ctrl+C
        print("  🔧 Falling back to keyboard method...")
        
        # Click on body to ensure focus
        body = driver.find_element(By.TAG_NAME, "body")
        human_like_mouse_movement(driver, body)
        body.click()
        random_delay(0.5, 1.2)
        
        # Ctrl+A (Select All entire page)
        print("  ⌨️  Pressing Ctrl+A...")
        actions = ActionChains(driver)
        actions.key_down(Keys.CONTROL)
        actions.send_keys('a')
        actions.key_up(Keys.CONTROL)
        actions.perform()
        
        selection_delay = random_delay(0.8, 1.5)
        print(f"  Page content selected (waited {selection_delay:.1f}s)")
        
        # Brief pause before copy
        random_delay(0.4, 0.9)
        
        # Ctrl+C (Copy everything)
        print("  ⌨️  Pressing Ctrl+C...")
        actions = ActionChains(driver)
        actions.key_down(Keys.CONTROL)
        actions.send_keys('c')
        actions.key_up(Keys.CONTROL)
        actions.perform()
        
        copy_delay = random_delay(1.2, 2.5)
        print(f"  Content copied (waited {copy_delay:.1f}s)")
        
        # Get everything that was copied
        content = pyperclip.paste()
        
        # ALWAYS save whatever content we got (NO VALIDATION)
        if content:
            # Add URL to the content
            content_with_url = f"URL: {current_url}\n" + "="*50 + "\n" + content
            print(f"  ✅ Successfully copied {len(content)} characters + URL")
            return content_with_url
        else:
            print("  ❌ Clipboard is empty - no content was copied")
            # Try one more method - get page source
            print("  🔧 Trying page source method...")
            page_source = driver.page_source
            if page_source and len(page_source) > 100:
                content_with_url = f"URL: {current_url}\n" + "="*50 + "\n" + "PAGE SOURCE:\n" + page_source
                print(f"  ✅ Successfully copied page source ({len(page_source)} characters)")
                return content_with_url
            else:
                print("  ❌ All copy methods failed")
                return ""
        
    except Exception as e:
        print(f"  ❌ Error during SalesQL copy: {e}")
        return ""

def search_google_for_executive(driver, company_name, title):
    """Perform Google search for company executive with human-like behavior"""
    search_query = f'"{company_name}" {title} LinkedIn'
    
    print(f"  🔍 Searching: {search_query}")
    
    try:
        # Navigate to Google with random delay
        driver.get("https://www.google.com")
        random_delay(2, 5)  # Variable page load time
        
        # Check if we're already logged in by looking for profile pic
        try:
            profile_elements = driver.find_elements(By.XPATH, "//img[contains(@src, 'googleusercontent.com')]")
            if profile_elements:
                print("  ✅ Already logged into Google account")
        except:
            print("  ⚠️  Not logged into Google - LinkedIn may show limited data")
        
        # Check for human verification immediately (but don't block if no auth needed)
        handle_human_verification(driver)  # Just check, don't block
        
        # Accept cookies if present
        try:
            cookie_buttons = driver.find_elements(By.XPATH, "//button[contains(., 'Accept') or contains(., 'I agree')]")
            for button in cookie_buttons:
                if button.is_displayed():
                    print("  Accepting cookies...")
                    human_like_mouse_movement(driver, button)
                    button.click()
                    random_delay(1, 3)  # Variable delay after cookie acceptance
                    break
        except:
            pass
        
        # Find search box
        search_box = driver.find_element(By.NAME, "q")
        
        # Human-like typing with variable speed
        print("  ⌨️  Typing search query...")
        for char in search_query:
            search_box.send_keys(char)
            # Variable typing speed - sometimes faster, sometimes slower
            if random.random() < 0.1:  # 10% chance of longer pause
                random_delay(0.2, 0.4)
            else:
                random_delay(0.05, 0.15)
        
        # Random pause before submitting (like human thinking)
        thinking_delay = random_delay(0.8, 2.5)
        print(f"  💭 Submitting search (thought for {thinking_delay:.1f}s)...")
        
        # Press enter
        search_box.send_keys(Keys.RETURN)
        
        # Wait for results with variable time
        results_delay = random_delay(3, 8)
        print(f"  ⏳ Waiting for results (waited {results_delay:.1f}s)")
        
        # Check for human verification after search (but don't block)
        handle_human_verification(driver)  # Just check, don't block
        
        # Human-like scroll through results
        human_like_scroll(driver)
        
        # Look for LinkedIn results
        linkedin_links = driver.find_elements(By.XPATH, "//a[contains(@href, 'linkedin.com/in/') or contains(@href, 'linkedin.com/pub/')]")
        
        if linkedin_links:
            print(f"  🔗 Found {len(linkedin_links)} LinkedIn results")
            
            # Click the first relevant LinkedIn result with human-like behavior
            for link in linkedin_links[:3]:
                try:
                    link_text = link.text.lower() if link.text else ""
                    href = link.get_attribute('href').lower() if link.get_attribute('href') else ""
                    if company_name.lower() in link_text or company_name.lower() in href or title.lower() in link_text:
                        print("  🖱️  Clicking relevant LinkedIn profile...")
                        human_like_mouse_movement(driver, link)
                        random_delay(0.5, 1.2)  # Human hesitation before click
                        link.click()
                        return True
                except:
                    continue
            
            # If no specific match, click the first LinkedIn result
            print("  🖱️  Clicking first LinkedIn result...")
            human_like_mouse_movement(driver, linkedin_links[0])
            random_delay(0.3, 1.0)  # Human hesitation
            linkedin_links[0].click()
            return True
        else:
            print("  ❌ No LinkedIn results found")
            return False
            
    except Exception as e:
        print(f"  ❌ Error during Google search: {e}")
        return False

def main():
    print("Setting up Chrome driver...")
    setup_delay = random_delay(1.0, 3.0)
    driver = setup_driver()
    
    try:
        # Get companies to process with progress tracking
        companies_to_process, completed_companies, failed_companies, progress_data = get_companies_to_process()
        
        # Initialize progress data if first run
        if not progress_data.get("start_time"):
            progress_data["start_time"] = time.strftime('%Y-%m-%d %H:%M:%S')
            progress_data["total_companies"] = len(companies_to_process) + len(completed_companies) + len(failed_companies)
            progress_data["current_title"] = TITLE_TO_SEARCH
            save_progress(progress_data)
        
        print(f"\n📊 Progress Summary:")
        print(f"   Title to search: {TITLE_TO_SEARCH}")
        print(f"   Max Runs: {'Unlimited' if MAX_RUNS == 0 else MAX_RUNS}")
        print(f"   Completed: {len(completed_companies)} companies")
        print(f"   Failed: {len(failed_companies)} companies")
        print(f"   Remaining: {len(companies_to_process)} companies")
        print(f"   Total: {progress_data['total_companies']} companies")
        
        # Check if there's a current company that was being processed (interrupted run)
        current_company = progress_data.get("current_company")
        if current_company and current_company in companies_to_process:
            print(f"🔄 Resuming from interrupted run: {current_company}")
            # Move current company to front of queue
            companies_to_process.remove(current_company)
            companies_to_process.insert(0, current_company)
        
        if not companies_to_process:
            print("✅ All companies have been processed!")
            print(f"   Completed: {len(completed_companies)}")
            print(f"   Failed: {len(failed_companies)}")
            return
        
        # Apply MAX_RUNS limit to the processing loop
        if MAX_RUNS > 0:
            remaining_runs = MAX_RUNS - progress_data.get("run_count", 0)
            if remaining_runs <= 0:
                print(f"✅ Reached maximum run limit of {MAX_RUNS}")
                return
            companies_to_process = companies_to_process[:remaining_runs]
            print(f"🎯 Processing {len(companies_to_process)} companies (limited by MAX_RUNS={MAX_RUNS})")
        
        print(f"\n🚀 Starting with {companies_to_process[0]}...")
        random_delay(1, 2)
        
        for company_name in companies_to_process:
            print(f"\n--- Processing {company_name} ({companies_to_process.index(company_name) + 1}/{len(companies_to_process)}) ---")
            
            # Update progress to show we're working on this company
            update_current_company(company_name, progress_data)
            
            # Search Google for executive
            success = search_google_for_executive(driver, company_name, TITLE_TO_SEARCH)
            
            if success:
                # Check for human verification on LinkedIn (but don't block)
                handle_human_verification(driver)  # Just check, don't block
                
                # Wait for LinkedIn page to load with variable time
                linkedin_delay = random_delay(4, 10)
                print(f"  LinkedIn page loaded (waited {linkedin_delay:.1f}s)")
                
                # Human-like scroll on LinkedIn page
                human_like_scroll(driver)
                
                # Copy SalesQL contacts (entire page content)
                contacts_content = copy_salesql_contacts(driver)
                
                # ALWAYS save whatever content we got (even if empty)
                # Save to file with title in filename
                safe_company_name = company_name.replace(' ', '_').replace('/', '_')
                filename = f"{safe_company_name}_{TITLE_TO_SEARCH}_contacts.txt"
                file_path = os.path.join(OUTPUT_DIR, filename)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(f"Company: {company_name}\n")
                    f.write(f"Title: {TITLE_TO_SEARCH}\n")
                    f.write(f"Scraped: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write("=" * 60 + "\n")
                    if contacts_content:
                        f.write(contacts_content)
                        print(f"✅ Successfully saved contacts for {company_name} ({TITLE_TO_SEARCH})")
                        print(f"  📁 File: {filename} ({len(contacts_content)} characters)")
                    else:
                        f.write("NO CONTENT COPIED - All copy methods failed\n")
                        print(f"⚠️  Saved empty file for {company_name} - no content was copied")
                
                # ALWAYS mark as completed regardless of content
                mark_company_complete(company_name, progress_data)
                
            else:
                print(f"❌ Could not find LinkedIn profile for {company_name}")
                # Mark as failed
                mark_company_failed(company_name, progress_data, "Could not find LinkedIn profile")
            
            # Check if we've reached MAX_RUNS
            if MAX_RUNS > 0 and progress_data.get("run_count", 0) >= MAX_RUNS:
                print(f"🎯 Reached maximum run limit of {MAX_RUNS}. Stopping.")
                break
            
            # Delay before next company - more human-like variation
            if company_name != companies_to_process[-1]:
                if random.random() < 0.15:  # 15% chance of much longer break
                    delay = random.uniform(25, 45)
                    print(f"  ☕ Taking an extended break... ({delay:.1f}s)")
                elif random.random() < 0.3:  # 30% chance of longer break
                    delay = random.uniform(15, 30)
                    print(f"  ☕ Taking a longer break... ({delay:.1f}s)")
                else:
                    delay = random.uniform(8, 20)
                    print(f"  ⏳ Waiting {delay:.1f} seconds before next company...")
                time.sleep(delay)
            else:
                final_delay = random_delay(3, 8)
                print(f"All companies completed! Browser will close in {final_delay:.1f} seconds...")

    except Exception as e:
        print(f"❌ Error during scraping: {e}")
        print("💡 Progress has been saved. You can restart the script to resume where you left off.")
        print("Browser will remain open for debugging. Close it manually when done.")
        input("Press Enter to close browser...")
    
    finally:
        print("Script finished. Your browser remains open.")

if __name__ == "__main__":
    # Check if companies file exists
    if not os.path.exists(COMPANIES_FILE):
        print(f"❌ Companies file '{COMPANIES_FILE}' not found!")
        print(f"💡 Current directory: {os.getcwd()}")
        print(f"💡 Looking for: {os.path.abspath(COMPANIES_FILE)}")
        print("\nYour folder structure should be:")
        print(".")
        print("├── company_names/")
        print("│   └── companies.txt  ← This file should exist")
        print("├── contacts/")
        print("└── get_contact_info.py  ← This script")
    else:
        main()
        print("🎉 Contact scraping completed!")
        # Show final summary
        progress = load_progress()
        print(f"\n📈 Final Summary:")
        print(f"   Title: {TITLE_TO_SEARCH}")
        print(f"   Completed: {len(progress.get('completed_companies', []))}")
        print(f"   Failed: {len(progress.get('failed_companies', []))}")
        print(f"   Total Runs: {progress.get('run_count', 0)}")
        print(f"   Total Companies: {progress.get('total_companies', 0)}")