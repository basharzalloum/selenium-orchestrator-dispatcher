# orchestrator_client.py
import requests
import json
import time
from typing import List, Dict, Optional

class OrchestratorClient:
    
    def __init__(self, url: str = None, tenant: str = None, 
                 client_id: str = None, client_secret: str = None, 
                 folder: str = None):
        from config_loader import config
        
        self.base_url = (url or config.ORCHESTRATOR_URL).rstrip('/')
        self.tenant = tenant or config.ORCHESTRATOR_TENANT
        self.client_id = client_id or config.ORCHESTRATOR_CLIENT_ID
        self.client_secret = client_secret or config.ORCHESTRATOR_CLIENT_SECRET
        self.folder = folder or config.ORCHESTRATOR_FOLDER
        
        self.access_token = None
        self.token_expiry = 0
        self.folder_id = None
        
        if not all([self.base_url, self.tenant]):
            raise ValueError("Missing Orchestrator")
        
        print("\n" + "="*70)
        print("Orchestrator Client Initialized")
        print("="*70)
        print(f"URL: {self.base_url}")
        print(f"Tenant: {self.tenant}")
        if self.client_id:
            print(f"Client ID: {self.client_id[:8]}***")
        print(f"Folder: {self.folder}")
        print("="*70)
    
    def authenticate(self) -> bool:
        
        if not self.client_id or not self.client_secret:
            print(" Missing Client ID or Client Secret!")
            return False
        
        try:
            if 'cloud.uipath.com' in self.base_url:
                token_url = "https://cloud.uipath.com/identity_/connect/token"
            else:
                token_url = f"{self.base_url}/identity_/connect/token"
            
            print(f"  Token URL: {token_url}")
            print(f"  Tenant: {self.tenant}")
            
            payload = {
                'grant_type': 'client_credentials',
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'scope': 'OR.Execution OR.Folders OR.Queues OR.Jobs'
            }
            
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-UIPATH-TenantName': self.tenant
            }
            
            print("  Sending authentication request...")
            response = requests.post(token_url, data=payload, headers=headers, timeout=30)
            
            print(f"  Response Status: {response.status_code}")
            print(f"  Response Length: {len(response.text)} characters")
            
            if response.status_code == 200:
                if not response.text or len(response.text) < 10:
                    print(f"Empty response!")
                    return False
                
                try:
                    token_data = response.json()
                    self.access_token = token_data.get('access_token')
                    
                    if not self.access_token:
                        print(f" No access_token!")
                        return False
                    
                    expires_in = token_data.get('expires_in', 3600)
                    self.token_expiry = time.time() + expires_in
                    
                    print(f" Authentication successful!")
                    print(f"  Token: {self.access_token[:20]}...")
                    print(f"  Expires in: {expires_in} seconds ({expires_in/60:.1f} minutes)")
                    
                    self._get_folder_id()
                    return True
                
                except json.JSONDecodeError:
                    print(f" Invalid JSON response!")
                    return False
            else:
                print(f" Authentication failed! Status: {response.status_code}")
                return False
        
        except Exception as e:
            print(f" Authentication error: {str(e)}")
            return False
    
    def authenticate_with_token(self, token: str) -> bool:
        
        print("\nUsing Personal Access Token...")
        
        if not token or len(token) < 20:
            print(" Invalid token!")
            return False
        
        self.access_token = token
        self.token_expiry = time.time() + 86400
        
        print(f" Token loaded successfully")
        print(f"  Token: {token[:20]}...")
        
        try:
            self._get_folder_id()
            print(" Token validation successful!")
            return True
        except:
            print(" Token validation failed")
            return False
    
    def ensure_authenticated(self):
        
        if not self.access_token or time.time() >= self.token_expiry - 60:
            self.authenticate()
    
    def _get_folder_id(self) -> Optional[str]:
       
        try:
            url = f"{self.base_url}/odata/Folders"
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json',
                'X-UIPATH-TenantName': self.tenant
            }
            
            params = {'$filter': f"DisplayName eq '{self.folder}'"}
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                folders = data.get('value', [])
                if folders:
                    self.folder_id = str(folders[0]['Id'])
                    print(f"  Folder ID: {self.folder_id}")
                    return self.folder_id
            return None
        except:
            return None
    
    def get_headers(self) -> dict:
        """Get authenticated headers"""
        self.ensure_authenticated()
        
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'X-UIPATH-TenantName': self.tenant
        }
        
        if self.folder_id:
            headers['X-UIPATH-OrganizationUnitId'] = self.folder_id
        
        return headers
    
    def add_queue_item(self, queue_name: str, specific_content: dict, 
                       reference: str = None, priority: str = "Normal") -> bool:
        """Add item to queue"""
        try:
            url = f"{self.base_url}/odata/Queues/UiPathODataSvc.AddQueueItem"
            
            payload = {
                "itemData": {
                    "Name": queue_name,
                    "Priority": priority,
                    "SpecificContent": specific_content
                }
            }
            
            if reference:
                payload["itemData"]["Reference"] = reference
            
            response = requests.post(url, headers=self.get_headers(), json=payload, timeout=30)
            
            if response.status_code in [200, 201]:
                print(f"  Added to queue: {reference or 'No reference'}")
                return True
            else:
                print(f"  Failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"  Error: {str(e)}")
            return False
    
    def get_queue_items(self, queue_name: str, status: str = "New", top: int = 100) -> List[Dict]:
       
        try:
            url = f"{self.base_url}/odata/QueueItems"
            
            print(f"  Fetching items from Orchestrator...")
            print(f"  Queue: '{queue_name}', Status: '{status}'")
            
            
            response = requests.get(url, headers=self.get_headers(), timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                all_items = data.get('value', [])
                
                print(f"  Retrieved {len(all_items)} total items")
                
               
                print("  Loading queue definitions...")
                queue_defs_url = f"{self.base_url}/odata/QueueDefinitions"
                queue_response = requests.get(queue_defs_url, headers=self.get_headers(), timeout=30)
                
                queue_map = {}
                if queue_response.status_code == 200:
                    queues = queue_response.json().get('value', [])
                    for q in queues:
                        queue_map[q['Id']] = q['Name']
                    print(f"  Found {len(queue_map)} queues")
                
                matched_items = []
                for item in all_items:
                    item_status = item.get('Status', '')
                    queue_def_id = item.get('QueueDefinitionId')
                    item_queue_name = queue_map.get(queue_def_id, '')
                    
                  
                    item['QueueDefinition'] = {'Name': item_queue_name}
                    
                    if item_status == status and item_queue_name == queue_name:
                        matched_items.append(item)
                
                print(f"  Found {len(matched_items)} matching items")
                
                if matched_items:
                    print(f"\n  Matched Items:")
                    for item in matched_items[:10]:
                        print(f"    - {item.get('Reference', 'No ref')} (ID: {item.get('Id')})")
                    if len(matched_items) > 10:
                        print(f"    ... and {len(matched_items) - 10} more")
                else:
                    print(f"\nNo matching items found!")
                    print(f"\n Debug Info:")
                    print(f" Total items: {len(all_items)}")
                    print(f" Looking for: Queue='{queue_name}', Status='{status}'")
                    
                    
                    if all_items:
                        print(f"\n  Sample of existing items:")
                        status_count = {}
                        queue_count = {}
                        
                        for item in all_items[:5]:
                            s = item.get('Status')
                            qid = item.get('QueueDefinitionId')
                            qname = queue_map.get(qid, 'Unknown')
                            ref = item.get('Reference', 'N/A')
                            
                            status_count[s] = status_count.get(s, 0) + 1
                            queue_count[qname] = queue_count.get(qname, 0) + 1
                            
                            print(f"      Queue: '{qname}', Status: '{s}', Ref: {ref}")
                        
                        print(f"\n  Summary:")
                        print(f"    By Queue: {queue_count}")
                        print(f"    By Status: {status_count}")
                
                return matched_items
            
            else:
                print(f"Failed: {response.status_code}")
                print(f"Response: {response.text[:300]}")
                return []
        
        except Exception as e:
            print(f"  ✗ Error: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def set_transaction_progress(self, queue_item_id: int, status: str, 
                                  output_data: dict = None, error_message: str = None) -> bool:
        try:
            url = f"{self.base_url}/odata/Queues/UiPathODataSvc.SetTransactionResult"
            
            if status == "Successful":
                payload = {
                    "transactionId": queue_item_id,
                    "transactionExecutionStatus": "Successful",
                    "outputData": json.dumps(output_data) if output_data else None
                }
            else:
                payload = {
                    "transactionId": queue_item_id,
                    "transactionExecutionStatus": "Failed",
                    "errorType": "BusinessException",
                    "errorMessage": error_message or "Processing failed"
                }
            
            response = requests.post(url, headers=self.get_headers(), json=payload, timeout=30)
            
            if response.status_code in [200, 201, 204]:
                print(f" Transaction marked as {status}")
                return True
            else:
                print(f" Failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"  Error: {str(e)}")
            return False
    
    def test_connection(self) -> bool:
        print("\nTesting connection")
        
        if not self.access_token:
            print("No token")
            return False
        
        try:
            url = f"{self.base_url}/odata/Folders"
            response = requests.get(url, headers=self.get_headers(), timeout=30)
            
            if response.status_code == 200:
                print("Connection successful!")
                return True
            else:
                print(f"Failed: {response.status_code}")
                return False
        except Exception as e:
            print(f"Error: {str(e)}")
            return False


# Test
if __name__ == "__main__":
    print("Testing Orchestrator Client")
    
    try:
        from config_loader import config
        
        client = OrchestratorClient()
        
        auth_success = False
        
        if hasattr(config, 'USE_PERSONAL_TOKEN') and config.USE_PERSONAL_TOKEN:
            if hasattr(config, 'PERSONAL_ACCESS_TOKEN') and config.PERSONAL_ACCESS_TOKEN:
                print("\n Using Personal Token...")
                auth_success = client.authenticate_with_token(config.PERSONAL_ACCESS_TOKEN)
        
        if not auth_success:
            print("\n Using OAuth")
            auth_success = client.authenticate()
        
        if auth_success:
            client.test_connection()
            print("READY")
        else:
            print("FAILED")
    
    except Exception as e:
        print(f"\n Error: {str(e)}")
        import traceback
        traceback.print_exc()