# dispatcher.py
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
import os
import shutil
import config
from queue_manager import QueueManager

class Dispatcher:
    """Data Collector - Gathers identities from websites"""
    
    def __init__(self):
        """Initialize Dispatcher"""
        print("\n" + "="*70)
        print("Starting Dispatcher Initialization")
        print("="*70)
        
        # Setup Chrome options WITHOUT user profile
        # This avoids the freeze issue
        options = uc.ChromeOptions()
        
        # Basic options that work reliably
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        
        # DON'T use user-data-dir - it causes freeze
        # Instead, we'll use a fresh profile each time
        
        if config.HEADLESS_MODE:
            options.add_argument('--headless=new')
        
        # Create browser with fresh profile
        try:
            print("  Creating browser instance...")
            self.driver = uc.Chrome(options=options, version_main=140)
            self.wait = WebDriverWait(self.driver, config.WAIT_TIME)
            print("Browser initialized successfully")
        except Exception as e:
            print(f"Error initializing browser: {str(e)}")
            raise
        
        # Initialize Queue Manager
        self.queue_manager = QueueManager(config.QUEUE_FILE)
        print("Dispatcher ready!\n")
    
    def wait_for_page_load(self, timeout: int = 10) -> bool:
        """Wait for page to load"""
        try:
            time.sleep(2)
            
            # Wait for body element
            self.wait.until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Check page has content
            page_source = self.driver.page_source
            if len(page_source) > 1000:
                return True
            
            return False
        except:
            return False
    
    def get_random_guid_count(self) -> int:
        """Step 1: Get random number from GUID site"""
        print("\n" + "="*70)
        print("Step 1: Generate random number from GUID Generator")
        print("="*70)
        
        try:
            print(f"  Opening: {config.GUID_URL}")
            self.driver.get(config.GUID_URL)
            time.sleep(config.PAGE_LOAD_WAIT)
            
            # Generate random number
            random_count = random.randint(config.MIN_GUID_COUNT, config.MAX_GUID_COUNT)
            print(f"  Generated random number: {random_count}")
            
            # Try to interact with page
            try:
                input_field = None
                
                # Find input field
                try:
                    input_field = self.driver.find_element(By.NAME, "number")
                except:
                    try:
                        input_field = self.driver.find_element(By.CSS_SELECTOR, "input[type='text']")
                    except:
                        pass
                
                if input_field:
                    input_field.clear()
                    time.sleep(0.5)
                    input_field.send_keys(str(random_count))
                    print(f"  Entered number: {random_count}")
                    time.sleep(1)
                    
                    # Click Generate button
                    try:
                        generate_button = self.driver.find_element(
                            By.CSS_SELECTOR, 
                            "input[value*='Generate']"
                        )
                        generate_button.click()
                        print("  Clicked Generate button")
                        time.sleep(2)
                        
                        # Extract results
                        try:
                            results_area = self.driver.find_element(By.NAME, "guids")
                            guids_text = results_area.get_attribute("value")
                            actual_count = len([g for g in guids_text.split('\n') if g.strip()])
                            print(f"  Generated {actual_count} GUIDs")
                        except:
                            pass
                    except:
                        print("  Could not click Generate button")
                else:
                    print("  Could not find input field")
            except Exception as e:
                print(f"  Interaction error: {str(e)}")
            
            print(f"\nFinal count: {random_count} identities")
            return random_count
        
        except Exception as e:
            print(f"Error: {str(e)}")
            random_count = random.randint(config.MIN_GUID_COUNT, config.MAX_GUID_COUNT)
            print(f"Using fallback: {random_count}")
            return random_count
    
    def generate_fake_identities(self, count: int) -> list:
        """Step 2: Generate fake identities"""
        print("\n" + "="*70)
        print(f"Step 2: Generate {count} fake identities")
        print("="*70)
        
        identities = []
        
        for i in range(count):
            print(f"\nIdentity {i+1}/{count}")
            
            try:
                # Build URL
                url = f"{config.FAKENAME_BASE_URL}/gen-{config.GENDER}-{config.NAME_SET}-{config.COUNTRY}.php"
                print(f"  Opening: {url}")
                
                # Navigate to URL
                self.driver.get(url)
                
                # Wait for page load
                print("  Waiting for page load...")
                time.sleep(5)  # Wait 5 seconds for any Cloudflare
                
                # Check if page loaded
                try:
                    self.wait.until(
                        EC.presence_of_element_located((By.CLASS_NAME, "address"))
                    )
                    print("  Page loaded successfully")
                except:
                    print("  Warning: Page might not be fully loaded")
                    time.sleep(3)  # Extra wait
                
                # Extract data
                identity = self.extract_identity_data()
                
                if identity:
                    # Add GUID
                    identity['GUID'] = self.generate_guid()
                    
                    # Add to list and queue
                    identities.append(identity)
                    self.queue_manager.add_item(identity)
                    
                    print(f"  Success: {identity.get('Name', 'Unknown')}")
                    
                    # Random wait between requests
                    wait_time = random.uniform(3, 5)
                    print(f"  Waiting {wait_time:.1f}s...")
                    time.sleep(wait_time)
                else:
                    print(f"  Failed to extract data")
                    time.sleep(2)
            
            except Exception as e:
                print(f"  Error: {str(e)}")
                time.sleep(3)
                continue
        
        print("\n" + "="*70)
        print(f"Generated {len(identities)} identities successfully")
        print("="*70)
        
        return identities
    
    def extract_identity_data(self) -> dict:
        """Extract identity data from page"""
        try:
            # Wait for address element
            self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, "address"))
            )
            
            identity = {}
            
            # Extract name
            try:
                name_elem = self.driver.find_element(By.CSS_SELECTOR, ".address h3")
                identity['Name'] = name_elem.text.strip()
            except:
                identity['Name'] = "N/A"
            
            # Extract address
            try:
                address_div = self.driver.find_element(By.CLASS_NAME, "address")
                lines = address_div.text.split('\n')
                identity['Address'] = ', '.join([l for l in lines[1:] if l.strip()])[:100]
            except:
                identity['Address'] = "N/A"
            
            # Extract phone
            try:
                phone = self.driver.find_element(
                    By.XPATH, 
                    "//dt[contains(text(),'Phone')]/following-sibling::dd[1]"
                ).text.strip()
                identity['Phone'] = phone
            except:
                identity['Phone'] = "N/A"
            
            # Extract email
            try:
                email = self.driver.find_element(
                    By.XPATH,
                    "//dt[contains(text(),'Email')]/following-sibling::dd[1]"
                ).text.strip()
                identity['Email'] = email
            except:
                identity['Email'] = "N/A"
            
            # Extract birthday
            try:
                birthday = self.driver.find_element(
                    By.XPATH,
                    "//dt[contains(text(),'Birthday')]/following-sibling::dd[1]"
                ).text.strip()
                identity['Birthday'] = birthday
            except:
                identity['Birthday'] = "N/A"
            
            # Extract mother's name
            try:
                mother = self.driver.find_element(
                    By.XPATH,
                    "//dt[contains(text(),'Mother')]/following-sibling::dd[1]"
                ).text.strip()
                identity['MotherName'] = mother
            except:
                identity['MotherName'] = "N/A"
            
            # Add metadata
            identity['Gender'] = config.GENDER
            identity['Country'] = config.COUNTRY
            
            return identity
        
        except Exception as e:
            print(f"  Extract error: {str(e)}")
            return None
    
    def generate_guid(self) -> str:
        """Generate GUID locally"""
        import uuid
        return str(uuid.uuid4())
    
    def run(self):
        """Run complete Dispatcher"""
        try:
            print("\n" + "="*70)
            print("Starting Dispatcher Process")
            print("="*70)
            
            # Step 1: Get random count
            count = self.get_random_guid_count()
            
            # Step 2: Generate identities
            identities = self.generate_fake_identities(count)
            
            # Save Queue
            self.queue_manager.save_to_file()
            
            print("\n" + "="*70)
            print("Dispatcher Completed!")
            print(f"Statistics:")
            print(f"   - Required: {count}")
            print(f"   - Generated: {len(identities)}")
            print(f"   - Success rate: {(len(identities)/count)*100:.1f}%")
            print(f"   - Saved to: {config.QUEUE_FILE}")
            print("="*70)
            
        except KeyboardInterrupt:
            print("\n\nStopped by user")
        except Exception as e:
            print(f"\nError: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            print("\nClosing browser...")
            try:
                self.driver.quit()
                print("Browser closed successfully")
            except:
                pass

# Main execution
if __name__ == "__main__":
    dispatcher = Dispatcher()
    dispatcher.run()