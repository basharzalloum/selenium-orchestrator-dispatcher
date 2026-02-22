# config_loader.py

from openpyxl import load_workbook
import os


class ConfigLoader:
    
    
    def __init__(self, config_file="config_settings.xlsx"):
       
        self.config_file = config_file
        self.config = {}
        self.load_config()
    
    def load_config(self):
        
        try:
            if not os.path.exists(self.config_file):
                raise FileNotFoundError(f"Config file not found: {self.config_file}")
            
            print(f"Loading configuration from: {self.config_file}")
            
            wb = load_workbook(self.config_file)
            ws = wb.active
            
           
            for row in ws.iter_rows(min_row=2, values_only=True):
                if row[0] and row[1] is not None:  
                    setting_name = str(row[0]).strip()
                    setting_value = str(row[1]).strip()
                    self.config[setting_name] = self._convert_value(setting_value)
            
            wb.close()
            print(f"✓ Loaded {len(self.config)} settings")
            
        except Exception as e:
            print(f"Error loading config: {str(e)}")
            raise
    
    def _convert_value(self, value):
        
       
        if value.lower() in ['true', 'yes', '1']:
            return True
        if value.lower() in ['false', 'no', '0', '']:
            return False
        
        
        try:
            return int(value)
        except ValueError:
            pass
        
        try:
            return float(value)
        except ValueError:
            pass
        
        
        return value
    
    def get(self, setting_name, default=None):
        return self.config.get(setting_name, default)
    
    def __getattr__(self, name):
        if name in self.config:
            return self.config[name]
        raise AttributeError(f"Setting '{name}' not found in config")
    
    def print_config(self):
        print("\n" + "="*70)
        print("LOADED CONFIGURATION:")
        print("="*70)
        for key, value in self.config.items():
            if 'SECRET' in key or 'PASSWORD' in key or 'TOKEN' in key:
                display_value = value[:10] + "***" if value else "(empty)"
            else:
                display_value = value
            print(f"  {key}: {display_value}")
        print("="*70)


config = ConfigLoader()



if __name__ == "__main__":
    print("="*70)
    print("Testing Config Loader")
    print("="*70)
    
    config.print_config()
    
 
    print("\nAccess examples:")
    print(f"  config.QUEUE_NAME = {config.QUEUE_NAME}")
    print(f"  config.get('WAIT_TIME') = {config.get('WAIT_TIME')}")
    print(f"  config.get('NONEXISTENT', 'default') = {config.get('NONEXISTENT', 'default')}")