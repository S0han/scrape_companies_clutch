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

def setup_driver():
    """Setup and return Chrome driver connected to existing browser"""
    chrome_options = Options()
    
    # Connect to existing Chrome instance on port 9222
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    # REMOVED problematic options that cause compatibility issues
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        print("✅ Successfully connected to existing Chrome browser!")
        
        # Disable scrolling and new windows via JavaScript instead of Chrome options
        driver.execute_script("""
            window.open = function() { return window; };
            window.scrollTo = function() {};
            window.scrollBy = function() {};
            document.addEventListener('wheel', function(e) { e.preventDefault(); }, { passive: false });
        """)
        return driver
    except Exception as e:
        print(f"❌ Could not connect to existing browser: {e}")
        print("💡 Make sure Chrome is running with remote debugging:")
        print("   On macOS: /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222")
        print("   Then run this script again.")
        exit(1)

def ensure_single_tab(driver):
    """ENSURE SINGLE TAB: Close any new tabs and return to original tab"""
    try:
        if len(driver.window_handles) > 1:
            print(f"  ⚠️  Found {len(driver.window_handles)} tabs, closing extras...")
            
            # Switch to the first/original tab
            original_tab = driver.window_handles[0]
            driver.switch_to.window(original_tab)
            
            # Close all other tabs
            for handle in driver.window_handles[1:]:
                driver.switch_to.window(handle)
                driver.close()
            
            # Switch back to original tab
            driver.switch_to.window(original_tab)
            print(f"  ✅ Closed extra tabs, back to original tab: {driver.current_url}")
            
            return True
        return False
    except Exception as e:
        print(f"  ⚠️  Error managing tabs: {e}")
        # Try to recover by switching to first tab
        try:
            driver.switch_to.window(driver.window_handles[0])
            return True
        except:
            return False

def prevent_scrolling_and_redirects(driver):
    """PREVENT SCROLLING AND REDIRECTS on LinkedIn pages"""
    try:
        # Inject JavaScript to prevent scrolling and redirects
        driver.execute_script("""
            // Prevent all scrolling
            window.scrollTo = function() {};
            window.scrollBy = function() {};
            window.scroll = function() {};
            
            // Prevent wheel/touch scrolling
            document.addEventListener('wheel', function(e) { e.preventDefault(); }, { passive: false });
            document.addEventListener('touchmove', function(e) { e.preventDefault(); }, { passive: false });
            
            // Prevent link clicks that might redirect
            document.addEventListener('click', function(e) {
                if (e.target.tagName === 'A' || e.target.closest('a')) {
                    e.preventDefault();
                    e.stopPropagation();
                }
            }, true);
            
            // Prevent form submissions
            document.addEventListener('submit', function(e) {
                e.preventDefault();
                e.stopPropagation();
            }, true);
            
            console.log('Scrolling and redirects prevented');
        """)
        print("  🔒 Scrolling and redirects prevented on current page")
    except Exception as e:
        print(f"  ⚠️  Could not prevent scrolling/redirects: {e}")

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

def copy_page_content_robust(driver):
    """ULTRA-ROBUST COPY: Multiple backup methods to ensure copy always works"""
    content = ""
    max_attempts = 4
    
    for attempt in range(max_attempts):
        try:
            print(f"  📋 Copy attempt {attempt + 1}/{max_attempts}...")
            
            # Clear clipboard first
            pyperclip.copy("")
            
            # Click on body to ensure focus (without scrolling)
            body = driver.find_element(By.TAG_NAME, "body")
            driver.execute_script("arguments[0].click();", body)
            random_delay(0.5, 1.0)
            
            if attempt == 0:
                # METHOD 1: ActionChains with precise timing (most reliable)
                print("    Trying ActionChains method...")
                actions = ActionChains(driver)
                
                # Ctrl+A with delays
                actions.key_down(Keys.CONTROL)
                random_delay(0.1, 0.2)
                actions.send_keys('a')
                random_delay(0.1, 0.2)
                actions.key_up(Keys.CONTROL)
                actions.perform()
                
                random_delay(0.8, 1.2)
                
                # Ctrl+C with delays
                actions = ActionChains(driver)
                actions.key_down(Keys.CONTROL)
                random_delay(0.1, 0.2)
                actions.send_keys('c')
                random_delay(0.1, 0.2)
                actions.key_up(Keys.CONTROL)
                actions.perform()
                
                random_delay(1.0, 1.5)
                
            elif attempt == 1:
                # METHOD 2: Direct keyboard shortcuts
                print("    Trying direct keyboard method...")
                body.send_keys(Keys.CONTROL + 'a')
                random_delay(0.8, 1.2)
                body.send_keys(Keys.CONTROL + 'c')
                random_delay(1.0, 1.5)
                
            elif attempt == 2:
                # METHOD 3: JavaScript execCommand (fallback)
                print("    Trying JavaScript execCommand method...")
                driver.execute_script("document.execCommand('selectAll', false, null);")
                random_delay(0.8, 1.2)
                driver.execute_script("document.execCommand('copy', false, null);")
                random_delay(1.0, 1.5)
                
            else:
                # METHOD 4: Hybrid approach - click different elements first
                print("    Trying hybrid method...")
                # Try clicking different elements to ensure focus (without scrolling)
                try:
                    main_content = driver.find_element(By.TAG_NAME, "main")
                    driver.execute_script("arguments[0].click();", main_content)
                except:
                    try:
                        div_content = driver.find_element(By.TAG_NAME, "div")
                        driver.execute_script("arguments[0].click();", div_content)
                    except:
                        driver.execute_script("arguments[0].click();", body)
                
                random_delay(0.5, 1.0)
                
                # Use ActionChains again but with different timing
                actions = ActionChains(driver)
                actions.key_down(Keys.CONTROL).send_keys('a').key_up(Keys.CONTROL)
                actions.perform()
                random_delay(1.0, 1.5)
                
                actions = ActionChains(driver)
                actions.key_down(Keys.CONTROL).send_keys('c').key_up(Keys.CONTROL)
                actions.perform()
                random_delay(1.0, 1.5)
            
            # Get clipboard content
            content = pyperclip.paste()
            
            # Validate content
            if content and len(content.strip()) > 100:
                print(f"    ✅ Method {attempt + 1} successful! Got {len(content)} characters")
                return content
            else:
                print(f"    ❌ Method {attempt + 1} failed - clipboard empty or too short")
                if content:
                    print(f"    Content preview: {content[:100]}...")
                
                # Additional wait before next attempt
                if attempt < max_attempts - 1:
                    retry_delay = random_delay(1.0, 2.0)
                    print(f"    Retrying in {retry_delay:.1f}s...")
                    
        except Exception as e:
            print(f"    ❌ Method {attempt + 1} error: {e}")
            if attempt < max_attempts - 1:
                retry_delay = random_delay(1.0, 2.0)
                print(f"    Retrying in {retry_delay:.1f}s...")
    
    # If all methods failed, try one last desperate attempt
    print("  🚨 All methods failed, trying emergency fallback...")
    try:
        # Emergency method: Select via JavaScript and try multiple copy approaches
        driver.execute_script("""
            var range = document.createRange();
            range.selectNode(document.body);
            window.getSelection().removeAllRanges();
            window.getSelection().addRange(range);
        """)
        random_delay(0.5, 1.0)
        
        # Try both copy methods
        driver.execute_script("document.execCommand('copy');")
        random_delay(0.5, 1.0)
        
        # Also try keyboard
        body = driver.find_element(By.TAG_NAME, "body")
        actions = ActionChains(driver)
        actions.key_down(Keys.CONTROL).send_keys('c').key_up(Keys.CONTROL)
        actions.perform()
        random_delay(1.0, 1.5)
        
        content = pyperclip.paste()
        if content and len(content.strip()) > 100:
            print("    ✅ Emergency method worked!")
            return content
    except Exception as e:
        print(f"    ❌ Emergency method also failed: {e}")
    
    return content

def copy_salesql_contacts(driver, company_name):
    """ROBUST VERSION: Uses multiple backup methods to ensure copy works"""
    try:
        print(f"  📂 Processing {company_name}...")
        
        # Run the Go automation script
        automation_success = run_salesql_automation()
        
        if not automation_success:
            print("  ❌ SalesQL automation failed")
            return ""
        
        # Wait for data to load
        print("  ⏳ Waiting for data to load...")
        time.sleep(3)
        
        # Get current URL
        current_url = driver.current_url
        print(f"  📍 Current URL: {current_url}")
        
        # Use the robust copy method
        content = copy_page_content_robust(driver)
        
        if content:
            content_with_url = f"URL: {current_url}\n" + "="*50 + "\n" + content
            print(f"  ✅ Successfully copied {len(content)} characters")
            return content_with_url
        else:
            print("  ❌ All copy methods failed - no content was copied")
            return ""
        
    except Exception as e:
        print(f"  ❌ Error during SalesQL copy: {e}")
        return ""

def search_google_for_executive(driver, company_name, title):
    """ENHANCED Google search - prevents new tabs, scrolling, and redirects"""
    search_query = f'"{company_name}" {title} LinkedIn'
    
    print(f"  🔍 Searching: {search_query}")
    
    try:
        # STEP 1: Navigate to Google in the SAME tab
        print("  🌐 Step 1: Going to Google...")
        driver.get("https://www.google.com")
        time.sleep(2)
        
        # Accept cookies if present (quick attempt)
        try:
            cookie_buttons = driver.find_elements(By.XPATH, "//button[contains(., 'Accept') or contains(., 'I agree')]")
            for button in cookie_buttons:
                if button.is_displayed():
                    button.click()
                    time.sleep(1)
                    break
        except:
            pass
        
        # Find search box and search
        search_box = driver.find_element(By.NAME, "q")
        search_box.clear()
        search_box.send_keys(search_query)
        time.sleep(1)
        search_box.send_keys(Keys.RETURN)
        time.sleep(3)
        
        # Look for LinkedIn results
        linkedin_links = driver.find_elements(By.XPATH, "//a[contains(@href, 'linkedin.com/in/') or contains(@href, 'linkedin.com/pub/')]")
        
        if linkedin_links:
            print(f"  🔗 Step 2: Found {len(linkedin_links)} LinkedIn results")
            
            # Extract URL and navigate directly instead of clicking
            linkedin_url = linkedin_links[0].get_attribute("href")
            print(f"  🌐 Step 3: Navigating to LinkedIn contact page...")
            
            # Navigate directly to avoid new tabs
            driver.get(linkedin_url)
            time.sleep(3)
            
            # STEP 4: PREVENT SCROLLING AND REDIRECTS on LinkedIn
            prevent_scrolling_and_redirects(driver)
            
            # Check for any new tabs that might have opened anyway and close them
            ensure_single_tab(driver)
            
            return True
        else:
            print("  ❌ No LinkedIn results found")
            return False
            
    except Exception as e:
        print(f"  ❌ Error during Google search: {e}")
        return False

def main():
    print("Setting up Chrome driver...")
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
        
        for company_name in companies_to_process:
            print(f"\n--- Processing {company_name} ({companies_to_process.index(company_name) + 1}/{len(companies_to_process)}) ---")
            
            # SAFETY CHECK: Ensure we're in single tab mode before starting
            ensure_single_tab(driver)
            
            # Update progress to show we're working on this company
            update_current_company(company_name, progress_data)
            
            # EXACT WORKFLOW: Google search -> LinkedIn contact page -> SalesQL -> Save data
            success = search_google_for_executive(driver, company_name, TITLE_TO_SEARCH)
            
            if success:
                # STEP 5: Run SalesQL automation and copy data
                contacts_content = copy_salesql_contacts(driver, company_name)
                
                # STEP 6: Save data to file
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
                        print(f"✅ Step 7: Successfully saved contacts for {company_name}")
                        print(f"  📁 File: {filename} ({len(contacts_content)} characters)")
                        mark_company_complete(company_name, progress_data)
                    else:
                        f.write("NO CONTENT COPIED - All copy methods failed\n")
                        print(f"❌ Failed to copy content for {company_name}")
                        mark_company_failed(company_name, progress_data, "All copy methods failed")
                
            else:
                print(f"❌ Could not find LinkedIn profile for {company_name}")
                mark_company_failed(company_name, progress_data, "Could not find LinkedIn profile")
            
            # FINAL SAFETY CHECK: Before next company, ensure single tab
            ensure_single_tab(driver)
            
            # Check if we've reached MAX_RUNS
            if MAX_RUNS > 0 and progress_data.get("run_count", 0) >= MAX_RUNS:
                print(f"🎯 Reached maximum run limit of {MAX_RUNS}. Stopping.")
                break
            
            # Simple delay before next company
            if company_name != companies_to_process[-1]:
                delay = 5
                print(f"  ⏳ Waiting {delay} seconds before next company...")
                time.sleep(delay)

    except Exception as e:
        print(f"❌ Error during scraping: {e}")
        print("💡 Progress has been saved. You can restart the script to resume where you left off.")
    
    finally:
        # FINAL cleanup: Ensure we leave browser in single tab state
        ensure_single_tab(driver)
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