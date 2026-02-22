# dispatcher.py

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
from config_loader import config
from orchestrator_client import OrchestratorClient


class Dispatcher:

    def __init__(self):

        self.orch_client = OrchestratorClient()
        
        if not self.orch_client.authenticate():
            raise Exception("Orchestrator authentication failed!")
        
        print("Connected to Orchestrator")
        
        browser_options = uc.ChromeOptions()
        browser_options.add_argument('--start-maximized')
        browser_options.add_argument('--disable-blink-features=AutomationControlled')
        browser_options.add_argument('--no-sandbox')
        browser_options.add_argument('--disable-dev-shm-usage')
        
        if config.HEADLESS_MODE:
            browser_options.add_argument('--headless=new')
        
        
        try:
            print("\nStarting browser...")
            self.driver = uc.Chrome(options=browser_options, version_main=140)
            self.wait = WebDriverWait(self.driver, config.WAIT_TIME)
            print("Browser ready")
        except Exception as error:
            print(f" Browser failed: {str(error)}")
            raise
    
    def get_random_guid_count(self) -> int:

        try:
            
            self.driver.get(config.GUID_URL)
            time.sleep(config.PAGE_LOAD_WAIT)
            
           
            count = random.randint(config.MIN_GUID_COUNT, config.MAX_GUID_COUNT)
            print(f"Selected: {count}")
            
            return count
        
        except Exception as error:
            print(f"Error: {str(error)}")
            count = random.randint(config.MIN_GUID_COUNT, config.MAX_GUID_COUNT)
            print(f"Using fallback: {count}")
            return count
    
    
    def generate_fake_identities(self, count: int) -> list:
        
        
        print("\n" + "="*70)
        print(f"STEP 2: Creating {count} Identities")
        print("="*70)
        
        all_identities = []
        successful = 0
        
        for i in range(count):
            print(f"\n--- Identity {i+1}/{count} ---")
            
            try:
                
                url = f"{config.FAKENAME_BASE_URL}/gen-{config.GENDER}-{config.NAME_SET}-{config.COUNTRY}.php"
                
                
                self.driver.get(url)
                time.sleep(5)
                
                
                try:
                    self.wait.until(EC.presence_of_element_located((By.CLASS_NAME, "address")))
                except:
                    time.sleep(3)
                
                
                identity = self.extract_identity_data()
                
                if identity:
                    
                    identity['GUID'] = self.generate_guid()
                    
                    
                    if self.orch_client.add_queue_item(
                        queue_name=config.QUEUE_NAME,
                        specific_content=identity,
                        reference=identity.get('Name', f'Identity-{i+1}'),
                        priority="Normal"
                    ):
                        successful += 1
                        all_identities.append(identity)
                        print(f" Added: {identity.get('Name', 'Unknown')}")
                    
                  
                    time.sleep(random.uniform(3, 5))
            
            except Exception as error:
                print(f" Error: {str(error)}")
                time.sleep(3)
                continue
        
        print(f"\n✓ Created: {successful}/{count}")
        return all_identities
    
    
    def extract_identity_data(self) -> dict:
        
        
        try:
            self.wait.until(EC.presence_of_element_located((By.CLASS_NAME, "address")))
            
            person = {}
            
            
            try:
                person['Name'] = self.driver.find_element(By.CSS_SELECTOR, ".address h3").text.strip()
            except:
                person['Name'] = "N/A"
            
            
            try:
                address_div = self.driver.find_element(By.CLASS_NAME, "address")
                lines = address_div.text.split('\n')
                person['Address'] = ', '.join([line for line in lines[1:] if line.strip()])[:100]
            except:
                person['Address'] = "N/A"
            
            
            try:
                person['Phone'] = self.driver.find_element(
                    By.XPATH, "//dt[contains(text(),'Phone')]/following-sibling::dd[1]"
                ).text.strip()
            except:
                person['Phone'] = "N/A"
            
           
            try:
                person['Email'] = self.driver.find_element(
                    By.XPATH, "//dt[contains(text(),'Email')]/following-sibling::dd[1]"
                ).text.strip()
            except:
                person['Email'] = "N/A"
            
            
            try:
                person['Birthday'] = self.driver.find_element(
                    By.XPATH, "//dt[contains(text(),'Birthday')]/following-sibling::dd[1]"
                ).text.strip()
            except:
                person['Birthday'] = "N/A"
            
            
            try:
                person['MotherName'] = self.driver.find_element(
                    By.XPATH, "//dt[contains(text(),'Mother')]/following-sibling::dd[1]"
                ).text.strip()
            except:
                person['MotherName'] = "N/A"
            
            
            person['Gender'] = config.GENDER
            person['Country'] = config.COUNTRY
            
            return person
        
        except:
            return None
    
    
    def generate_guid(self) -> str:
        import uuid
        return str(uuid.uuid4())
    
    
    def run(self):
        
        try:
            
            
            count = self.get_random_guid_count()
            
            
            identities = self.generate_fake_identities(count)
            
            
            print("\n" + "="*70)
            print("COMPLETED")
            print("="*70)
            print(f"Target: {count}")
            print(f"Created: {len(identities)}")
            print(f"Success: {(len(identities)/count)*100:.1f}%")
            print(f"\n✓ Check Orchestrator Queue: '{config.QUEUE_NAME}'")
            print("="*70)
            
        except KeyboardInterrupt:
            print("\n\n⚠ Stopped by user")
        except Exception as error:
            print(f"\n✗ Error: {str(error)}")
        finally:
            try:
                self.driver.quit()
            except:
                pass


# Run
if __name__ == "__main__":
    print("="*70)
    print("DISPATCHER - Identity Collector")
    print("="*70)
    
    dispatcher = Dispatcher()
    dispatcher.run()