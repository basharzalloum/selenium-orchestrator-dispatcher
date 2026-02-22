# performer.py

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
import json
import base64
import hashlib
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
import os
from config_loader import config
from orchestrator_client import OrchestratorClient


class Performer:
  
    
    def __init__(self):
        
        print("\n" + "="*70)
        print("Initializing Orchestrator client...")
        print("="*70)
        
        self.orch_client = OrchestratorClient()
        
        
        if hasattr(config, 'USE_PERSONAL_TOKEN') and config.USE_PERSONAL_TOKEN:
            if not self.orch_client.authenticate_with_token(config.PERSONAL_ACCESS_TOKEN):
                raise Exception("Token authentication failed!")
        else:
            if not self.orch_client.authenticate():
                raise Exception("OAuth authentication failed!")
        
        print("✓ Orchestrator authentication successful!")
        
        
        options = uc.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        
        if config.HEADLESS_MODE:
            options.add_argument('--headless=new')
        
        
        try:
            print("\nInitializing browser...")
            self.driver = uc.Chrome(options=options, version_main=140)
            self.wait = WebDriverWait(self.driver, config.WAIT_TIME)
            print("✓ Browser initialized successfully")
        except Exception as e:
            print(f"✗ Error initializing browser: {str(e)}")
            raise
        
        print("\n" + "="*70)
        print("PERFORMER - Ready to process queue items!")
        print("="*70)
    
    def load_queue_items(self) -> list:
        """
        Load queue items from Orchestrator
        Returns:
            List of queue items with status 'New'
        """
        print("\n" + "="*70)
        print("STEP 1: Load Queue Items from Orchestrator")
        print("="*70)
        
        try:
            items = self.orch_client.get_queue_items(
                queue_name=config.QUEUE_NAME,
                status="New",
                top=100
            )
            
            if not items:
                print("✗ No items found in queue!")
                return []
            
            print(f"\n✓ Loaded {len(items)} items from queue:")
            for i, item in enumerate(items, 1):
                ref = item.get('Reference', 'No reference')
                print(f"  {i}. {ref} (ID: {item['Id']})")
            
            return items
        
        except Exception as e:
            print(f"✗ Error loading queue items: {str(e)}")
            return []
    
    def generate_jwt_token(self, identity: dict) -> str:
        """
        Generate JWT token for identity (using local method - faster)
        Args:
            identity: Dictionary containing identity data
        Returns:
            JWT token string
        """
        try:
            # Create JWT header
            header = {
                "alg": "HS256",
                "typ": "JWT"
            }
            
            # Create JWT payload with identity data
            payload = {
                "sub": identity.get('GUID', ''),
                "name": identity.get('Name', ''),
                "email": identity.get('Email', ''),
                "phone": identity.get('Phone', ''),
                "country": identity.get('Country', ''),
                "iat": int(time.time()),
                "exp": int(time.time()) + 86400  # Expires in 24 hours
            }
            
            # Encode to base64
            header_b64 = base64.urlsafe_b64encode(
                json.dumps(header, separators=(',', ':')).encode()
            ).decode().rstrip('=')
            
            payload_b64 = base64.urlsafe_b64encode(
                json.dumps(payload, separators=(',', ':')).encode()
            ).decode().rstrip('=')
            
            # Create signature (simple hash for demo purposes)
            signature_input = f"{header_b64}.{payload_b64}.{config.JWT_SECRET_KEY}"
            signature = base64.urlsafe_b64encode(
                hashlib.sha256(signature_input.encode()).digest()
            ).decode().rstrip('=')
            
            # Combine all parts
            jwt_token = f"{header_b64}.{payload_b64}.{signature}"
            
            return jwt_token
        
        except Exception as e:
            print(f"  ✗ Error generating JWT: {str(e)}")
            return f"ERROR_{str(hash(identity.get('GUID', '')))[0:10]}"
    
    def process_queue_items(self, queue_items: list) -> list:
       
        print(f"\n{'='*70}")
        print(f"STEP 2: Process {len(queue_items)} Queue Items")
        print(f"{'='*70}")
        
        processed_items = []
        success_count = 0
        failed_count = 0
        
        for i, queue_item in enumerate(queue_items, 1):
            print(f"\n--- Processing Item {i}/{len(queue_items)} ---")
            
            try:
                # Extract identity data from SpecificContent
                identity = queue_item.get('SpecificContent', {})
                queue_item_id = queue_item['Id']
                reference = queue_item.get('Reference', 'Unknown')
                
                print(f"  Name: {identity.get('Name', 'N/A')}")
                print(f"  Queue Item ID: {queue_item_id}")
                
                # Generate JWT token
                print("  Generating JWT token...")
                jwt_token = self.generate_jwt_token(identity)
                
                if jwt_token and not jwt_token.startswith("ERROR"):
                    print(f"  JWT: {jwt_token[:50]}...")
                    
                    # Add JWT to identity data
                    identity['JWT'] = jwt_token
                    identity['_queue_item_id'] = queue_item_id
                    identity['_reference'] = reference
                    identity['Status'] = 'Success'
                    identity['ErrorMessage'] = ''
                    
                    # Mark transaction as Successful in Orchestrator
                    if self.orch_client.set_transaction_progress(
                        queue_item_id=queue_item_id,
                        status="Successful",
                        output_data={"JWT": jwt_token}
                    ):
                        success_count += 1
                        processed_items.append(identity)
                        print(f"  ✓ Success: Marked as Successful in Orchestrator")
                    else:
                        print(f"  ⚠ Warning: Could not update status in Orchestrator")
                        identity['Status'] = 'Success (Local)'
                        processed_items.append(identity)
                        success_count += 1
                else:
                    # JWT generation failed
                    error_msg = "Failed to generate JWT token"
                    identity['Status'] = 'Failed'
                    identity['ErrorMessage'] = error_msg
                    identity['JWT'] = ''
                    identity['_queue_item_id'] = queue_item_id
                    identity['_reference'] = reference
                    
                    self.orch_client.set_transaction_progress(
                        queue_item_id=queue_item_id,
                        status="Failed",
                        error_message=error_msg
                    )
                    failed_count += 1
                    processed_items.append(identity)
                    print(f"  ✗ Failed: Could not generate JWT")
                
                # Small delay between items
                time.sleep(random.uniform(1, 2))
            
            except Exception as e:
                print(f"  ✗ Error processing item: {str(e)}")
                
                # Add failed item with error details
                error_msg = str(e)
                identity = queue_item.get('SpecificContent', {})
                identity['Status'] = 'Failed'
                identity['ErrorMessage'] = error_msg
                identity['JWT'] = ''
                identity['_queue_item_id'] = queue_item.get('Id', 'Unknown')
                identity['_reference'] = queue_item.get('Reference', 'Unknown')
                
                processed_items.append(identity)
                failed_count += 1
                
                # Try to mark as Failed in Orchestrator
                try:
                    self.orch_client.set_transaction_progress(
                        queue_item_id=queue_item['Id'],
                        status="Failed",
                        error_message=error_msg
                    )
                except:
                    pass
        
        print(f"\n{'='*70}")
        print(f"Processing Complete:")
        print(f"  ✓ Successful: {success_count}/{len(queue_items)}")
        print(f"  ✗ Failed: {failed_count}/{len(queue_items)}")
        print(f"{'='*70}")
        
        return processed_items
    
    def save_to_excel(self, identities: list) -> str:
        """
        Save processed identities to Excel with Status column
        Args:
            identities: List of processed identities (including failed ones)
        Returns:
            Path to saved Excel file or None if failed
        """
        print(f"\n{'='*70}")
        print("STEP 3: Save to Excel")
        print(f"{'='*70}")
        
        try:
            # Create output folder if not exists
            if not os.path.exists(config.OUTPUT_FOLDER):
                os.makedirs(config.OUTPUT_FOLDER)
                print(f"  Created folder: {config.OUTPUT_FOLDER}")
            
            # Create workbook
            wb = Workbook()
            ws = wb.active
            ws.title = "Identities with JWT"
            
            # Define headers
            headers = [
                'Status',
                'Name', 'Email', 'Phone', 'Address', 'Birthday',
                'Mother Name', 'Gender', 'Country', 'GUID', 
                'JWT Token',
                'Error Message'
            ]
            
            # Style headers
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF", size=11)
            
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal='center', vertical='center')
            
            print(f"  Added headers: {len(headers)} columns")
            
            # Add data rows
            for row_idx, identity in enumerate(identities, 2):
                # Status column with color coding
                status = identity.get('Status', 'Unknown')
                status_cell = ws.cell(row=row_idx, column=1, value=status)
                
                # Color based on status
                if status.startswith('Success'):
                    # Green for success
                    status_cell.fill = PatternFill(start_color="90EE90", end_color="90EE90", fill_type="solid")
                    status_cell.font = Font(bold=True, color="006400")
                elif status == 'Failed':
                    # Red for failure
                    status_cell.fill = PatternFill(start_color="FFB6C1", end_color="FFB6C1", fill_type="solid")
                    status_cell.font = Font(bold=True, color="8B0000")
                
                status_cell.alignment = Alignment(horizontal='center', vertical='center')
                
                # Data columns
                ws.cell(row=row_idx, column=2, value=identity.get('Name', ''))
                ws.cell(row=row_idx, column=3, value=identity.get('Email', ''))
                ws.cell(row=row_idx, column=4, value=identity.get('Phone', ''))
                ws.cell(row=row_idx, column=5, value=identity.get('Address', ''))
                ws.cell(row=row_idx, column=6, value=identity.get('Birthday', ''))
                ws.cell(row=row_idx, column=7, value=identity.get('MotherName', ''))
                ws.cell(row=row_idx, column=8, value=identity.get('Gender', ''))
                ws.cell(row=row_idx, column=9, value=identity.get('Country', ''))
                ws.cell(row=row_idx, column=10, value=identity.get('GUID', ''))
                ws.cell(row=row_idx, column=11, value=identity.get('JWT', ''))
                ws.cell(row=row_idx, column=12, value=identity.get('ErrorMessage', ''))
                
                # Alignment for all cells
                for col in range(1, len(headers) + 1):
                    ws.cell(row=row_idx, column=col).alignment = Alignment(vertical='center')
            
            print(f"  Added {len(identities)} rows of data")
            
            # Adjust column widths
            ws.column_dimensions['A'].width = 18  # Status
            ws.column_dimensions['B'].width = 25  # Name
            ws.column_dimensions['C'].width = 30  # Email
            ws.column_dimensions['D'].width = 18  # Phone
            ws.column_dimensions['E'].width = 40  # Address
            ws.column_dimensions['F'].width = 15  # Birthday
            ws.column_dimensions['G'].width = 25  # Mother Name
            ws.column_dimensions['H'].width = 12  # Gender
            ws.column_dimensions['I'].width = 12  # Country
            ws.column_dimensions['J'].width = 38  # GUID
            ws.column_dimensions['K'].width = 60  # JWT Token
            ws.column_dimensions['L'].width = 40  # Error Message
            
            # Save file with timestamp
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"identities_with_jwt_{timestamp}.xlsx"
            filepath = os.path.join(config.OUTPUT_FOLDER, filename)
            
            wb.save(filepath)
            print(f"  ✓ Saved to: {filepath}")
            
            # Calculate file size
            file_size = os.path.getsize(filepath) / 1024  # KB
            print(f"  File size: {file_size:.2f} KB")
            
            # Print status summary
            success_count = sum(1 for item in identities if item.get('Status', '').startswith('Success'))
            failed_count = sum(1 for item in identities if item.get('Status') == 'Failed')
            print(f"\n  Status Summary in Excel:")
            print(f"    ✓ Success: {success_count}")
            print(f"    ✗ Failed: {failed_count}")
            
            return filepath
        
        except Exception as e:
            print(f"✗ Error creating Excel file: {str(e)}")
            return None
    
    def run(self):
        """Run complete Performer process"""
        try:
            print("\n" + "="*70)
            print("STARTING PERFORMER PROCESS")
            print("="*70)
            
            # Step 1: Load queue items
            queue_items = self.load_queue_items()
            
            if not queue_items:
                print("\n✗ No items to process. Run Dispatcher first!")
                return
            
            # Step 2: Process items and generate JWT
            processed_items = self.process_queue_items(queue_items)
            
            if not processed_items:
                print("\n✗ No items were processed!")
                return
            
            # Step 3: Save to Excel
            excel_file = self.save_to_excel(processed_items)
            
            if not excel_file:
                print("\n✗ Failed to create Excel file!")
                return
            
            # Calculate statistics
            success_count = sum(1 for item in processed_items if item.get('Status', '').startswith('Success'))
            failed_count = sum(1 for item in processed_items if item.get('Status') == 'Failed')
            total_count = len(processed_items)
            
            # Step 4: Send Email (if enabled)
            email_sent = False
            if hasattr(config, 'EMAIL_ENABLED') and config.EMAIL_ENABLED:
                try:
                    from email_sender import EmailSender
                    
                    sender = EmailSender()
                    email_sent = sender.send_report(
                        excel_filepath=excel_file,
                        success_count=success_count,
                        failed_count=failed_count,
                        total_count=total_count
                    )
                except Exception as e:
                    print(f"\n⚠️ Email notification failed: {str(e)}")
                    print("  (Process completed successfully, but email not sent)")
            
            # Final summary
            print("\n" + "="*70)
            print("✓✓✓ PERFORMER COMPLETED SUCCESSFULLY! ✓✓✓")
            print("="*70)
            print(f"Statistics:")
            print(f"  Queue items loaded: {len(queue_items)}")
            print(f"  Items processed: {total_count}")
            print(f"  ✓ Successful: {success_count}")
            print(f"  ✗ Failed: {failed_count}")
            print(f"  Excel file: {excel_file}")
            if email_sent:
                print(f"  ✓ Email sent to: {config.EMAIL_TO}")
            print(f"\n✓ Check Orchestrator - items should have status 'Successful' or 'Failed'")
            print(f"✓ Check Excel file - Status column shows result for each person")
            if email_sent:
                print(f"✓ Check your email inbox for the report")
            print("="*70)
            
        except KeyboardInterrupt:
            print("\n\n⚠ Process stopped by user (Ctrl+C)")
        except Exception as e:
            print(f"\n✗ Error in Performer: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            print("\nClosing browser...")
            try:
                self.driver.quit()
                print("✓ Browser closed successfully")
            except:
                pass


# Main execution
if __name__ == "__main__":
    print("="*70)
    print("PERFORMER - Queue Processing & JWT Generation")
    print("="*70)
    
    performer = Performer()
    performer.run()