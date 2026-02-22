# performer.py
"""
Performer - Process identities, generate JWT tokens, save to Excel, and send email
"""
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import config
from queue_manager import QueueManager

class Performer:
    """Process identities and generate JWT tokens"""
    
    def __init__(self):
        """Initialize Performer"""
        print("\n" + "="*70)
        print("Starting Performer Initialization")
        print("="*70)
        
        # Setup Chrome options
        options = uc.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        
        if config.HEADLESS_MODE:
            options.add_argument('--headless=new')
        
        # Create browser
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
        print("Performer ready!\n")
    
    def load_identities(self) -> list:
        """Load identities from queue file"""
        print("\n" + "="*70)
        print("Loading identities from queue")
        print("="*70)
        
        count = self.queue_manager.load_from_file()
        
        if count == 0:
            print("No identities found in queue!")
            return []
        
        identities = self.queue_manager.get_all_items()
        print(f"Loaded {len(identities)} identities successfully")
        
        return identities
    
    def generate_jwt_for_identity(self, identity: dict) -> str:
        """
        Generate JWT token for an identity using website
        Args:
            identity: Dictionary containing identity data
        Returns:
            JWT token string
        """
        print(f"  Generating JWT for: {identity.get('Name', 'Unknown')}")
        
        try:
            # Open JWT website
            self.driver.get(config.JWT_URL)
            time.sleep(3)
            
            # Wait for page to load
            self.wait.until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Fill in the claims/payload
            # The JWT builder site has input fields for claims
            
            # Try to find and fill name field
            try:
                # Look for input fields - the site structure may vary
                # We'll add the identity data to the payload
                
                # Find the payload textarea (usually called 'payload' or similar)
                payload_area = None
                try:
                    payload_area = self.driver.find_element(By.ID, "payload")
                except:
                    try:
                        payload_area = self.driver.find_element(By.NAME, "payload")
                    except:
                        try:
                            payload_area = self.driver.find_element(By.CSS_SELECTOR, "textarea")
                        except:
                            pass
                
                if payload_area:
                    # Create payload JSON
                    import json
                    payload_data = {
                        "name": identity.get('Name', ''),
                        "email": identity.get('Email', ''),
                        "phone": identity.get('Phone', ''),
                        "country": identity.get('Country', ''),
                        "guid": identity.get('GUID', '')
                    }
                    
                    # Clear and fill payload
                    payload_area.clear()
                    payload_area.send_keys(json.dumps(payload_data, indent=2))
                    print("    Filled payload data")
                    time.sleep(1)
                
                # Find and click generate/submit button
                try:
                    # Look for button with text like "Generate", "Create", "Submit"
                    buttons = self.driver.find_elements(By.TAG_NAME, "button")
                    for button in buttons:
                        if any(word in button.text.lower() for word in ['generate', 'create', 'submit', 'build']):
                            button.click()
                            print("    Clicked generate button")
                            time.sleep(2)
                            break
                except:
                    print("    Could not find generate button")
                
                # Try to extract JWT token from result
                try:
                    # Look for output textarea or result area
                    result_area = None
                    try:
                        result_area = self.driver.find_element(By.ID, "token")
                    except:
                        try:
                            result_area = self.driver.find_element(By.ID, "result")
                        except:
                            try:
                                # Find textarea that's not the payload
                                textareas = self.driver.find_elements(By.TAG_NAME, "textarea")
                                if len(textareas) > 1:
                                    result_area = textareas[1]  # Usually second textarea
                            except:
                                pass
                    
                    if result_area:
                        jwt_token = result_area.get_attribute("value")
                        if jwt_token and len(jwt_token) > 50:
                            print(f"    Generated JWT: {jwt_token[:50]}...")
                            return jwt_token
                except:
                    pass
                
                # If we couldn't extract from site, generate a sample JWT
                print("    Could not extract JWT from site, generating sample")
                return self.generate_sample_jwt(identity)
                
            except Exception as e:
                print(f"    Error filling form: {str(e)}")
                return self.generate_sample_jwt(identity)
        
        except Exception as e:
            print(f"    Error: {str(e)}")
            return self.generate_sample_jwt(identity)
    
    def generate_sample_jwt(self, identity: dict) -> str:
        """Generate a sample JWT token locally"""
        import base64
        import json
        
        # Create JWT header
        header = {
            "alg": "HS256",
            "typ": "JWT"
        }
        
        # Create JWT payload with identity data
        payload = {
            "name": identity.get('Name', ''),
            "email": identity.get('Email', ''),
            "guid": identity.get('GUID', ''),
            "iat": int(time.time())
        }
        
        # Encode to base64
        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip('=')
        payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=')
        
        # Create sample signature
        signature = "sample_signature_" + str(hash(identity.get('GUID', '')))[-10:]
        
        jwt_token = f"{header_b64}.{payload_b64}.{signature}"
        
        return jwt_token
    
    def process_identities(self, identities: list) -> list:
        """Process all identities and generate JWT for each"""
        print("\n" + "="*70)
        print(f"Processing {len(identities)} identities")
        print("="*70)
        
        processed_identities = []
        
        for i, identity in enumerate(identities, 1):
            print(f"\nProcessing identity {i}/{len(identities)}")
            
            try:
                # Generate JWT
                jwt_token = self.generate_jwt_for_identity(identity)
                
                # Add JWT to identity
                identity['JWT'] = jwt_token
                
                # Add to processed list
                processed_identities.append(identity)
                
                print(f"  Success: {identity.get('Name', 'Unknown')}")
                
                # Wait between requests
                time.sleep(random.uniform(2, 4))
                
            except Exception as e:
                print(f"  Error: {str(e)}")
                # Add with empty JWT
                identity['JWT'] = "ERROR_GENERATING_JWT"
                processed_identities.append(identity)
        
        print("\n" + "="*70)
        print(f"Processed {len(processed_identities)} identities")
        print("="*70)
        
        return processed_identities
    
    def save_to_excel(self, identities: list) -> str:
        """
        Save identities to Excel file
        Args:
            identities: List of processed identities with JWT
        Returns:
            Path to created Excel file
        """
        print("\n" + "="*70)
        print("Creating Excel file")
        print("="*70)
        
        try:
            # Create output folder if not exists
            if not os.path.exists(config.OUTPUT_FOLDER):
                os.makedirs(config.OUTPUT_FOLDER)
                print(f"  Created folder: {config.OUTPUT_FOLDER}")
            
            # Create workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Identities"
            
            # Define headers
            headers = [
                'Name',
                'Address',
                'Phone',
                'Email',
                'Birthday',
                'Mother Name',
                'Gender',
                'Country',
                'GUID',
                'JWT'
            ]
            
            # Write headers
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal='center')
            
            print(f"  Added headers: {len(headers)} columns")
            
            # Write data
            for row_idx, identity in enumerate(identities, 2):
                ws.cell(row=row_idx, column=1, value=identity.get('Name', ''))
                ws.cell(row=row_idx, column=2, value=identity.get('Address', ''))
                ws.cell(row=row_idx, column=3, value=identity.get('Phone', ''))
                ws.cell(row=row_idx, column=4, value=identity.get('Email', ''))
                ws.cell(row=row_idx, column=5, value=identity.get('Birthday', ''))
                ws.cell(row=row_idx, column=6, value=identity.get('MotherName', ''))
                ws.cell(row=row_idx, column=7, value=identity.get('Gender', ''))
                ws.cell(row=row_idx, column=8, value=identity.get('Country', ''))
                ws.cell(row=row_idx, column=9, value=identity.get('GUID', ''))
                ws.cell(row=row_idx, column=10, value=identity.get('JWT', ''))
            
            print(f"  Added {len(identities)} rows of data")
            
            # Adjust column widths
            for col in range(1, len(headers) + 1):
                ws.column_dimensions[chr(64 + col)].width = 20
            
            # Save file
            wb.save(config.OUTPUT_FILE)
            print(f"  Saved to: {config.OUTPUT_FILE}")
            
            return config.OUTPUT_FILE
        
        except Exception as e:
            print(f"Error creating Excel file: {str(e)}")
            return None
    
    def send_email(self, excel_file: str) -> bool:
        """
        Send Excel file via email
        Args:
            excel_file: Path to Excel file
        Returns:
            True if email sent successfully
        """
        print("\n" + "="*70)
        print("Sending email with attachment")
        print("="*70)
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = config.EMAIL_FROM
            msg['To'] = config.EMAIL_TO
            msg['Subject'] = "Fake Identities with JWT Tokens - Generated Report"
            
            # Email body
            body = f"""
Hello,

Please find attached the generated identities report.

Summary:
- Total Identities: {self.queue_manager.get_count()}
- File: {os.path.basename(excel_file)}
- Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}

Best regards,
Automation System
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach Excel file
            attachment = open(excel_file, "rb")
            
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header('Content-Disposition', f"attachment; filename= {os.path.basename(excel_file)}")
            
            msg.attach(part)
            attachment.close()
            
            print(f"  From: {config.EMAIL_FROM}")
            print(f"  To: {config.EMAIL_TO}")
            print(f"  Attachment: {os.path.basename(excel_file)}")
            
            # Send email
            server = smtplib.SMTP('smtp.gmail.com', 587)
            server.starttls()
            server.login(config.EMAIL_FROM, config.EMAIL_PASSWORD)
            
            text = msg.as_string()
            server.sendmail(config.EMAIL_FROM, config.EMAIL_TO, text)
            server.quit()
            
            print("  Email sent successfully!")
            
            return True
        
        except Exception as e:
            print(f"Error sending email: {str(e)}")
            print("Note: Make sure to use Gmail App Password, not regular password")
            return False
    
    def run(self):
        """Run complete Performer"""
        try:
            print("\n" + "="*70)
            print("Starting Performer Process")
            print("="*70)
            
            # Step 1: Load identities from queue
            identities = self.load_identities()
            
            if not identities:
                print("No identities to process!")
                return
            
            # Step 2: Process identities and generate JWT
            processed_identities = self.process_identities(identities)
            
            # Step 3: Save to Excel
            excel_file = self.save_to_excel(processed_identities)
            
            if not excel_file:
                print("Failed to create Excel file!")
                return
            
            # Step 4: Send email
            email_sent = self.send_email(excel_file)
            
            print("\n" + "="*70)
            print("Performer Completed!")
            print(f"Statistics:")
            print(f"   - Processed: {len(processed_identities)} identities")
            print(f"   - Excel file: {excel_file}")
            print(f"   - Email sent: {'Yes' if email_sent else 'No'}")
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
    performer = Performer()
    performer.run()