from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

def test_connection():
    print("🔧 Testing Chrome connection...")
    
    chrome_options = Options()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        print("✅ Successfully connected to Chrome!")
        
        # Test navigation
        driver.get("https://www.google.com")
        print("✅ Successfully navigated to Google!")
        
        print(f"✅ Current URL: {driver.current_url}")
        print("✅ Chrome connection test PASSED!")
        
        return driver
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return None

if __name__ == "__main__":
    test_connection()