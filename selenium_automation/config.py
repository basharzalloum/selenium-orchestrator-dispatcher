# config.py
"""
Configuration file - all constants and settings
"""

# ============= URLs =============
GUID_URL = "https://www.guidgenerator.com/online-guid-generator.aspx"
FAKENAME_BASE_URL = "https://www.fakenamegenerator.com"
JWT_URL = "http://jwtbuilder.jamiekurtz.com/"

# ============= Fake Name Generator Settings =============
GENDER = "random"
NAME_SET = "ar"
COUNTRY = "tn"

# ============= Project Settings =============
OUTPUT_FOLDER = "output"
OUTPUT_FILE = "output/identities_with_jwt.xlsx"
QUEUE_FILE = "queue_data.json"

# ============= Browser Settings =============
HEADLESS_MODE = False
WAIT_TIME = 10
PAGE_LOAD_WAIT = 3

# ============= Chrome Profile Settings =============
# IMPORTANT: Change this to YOUR Windows username
CHROME_USER_DATA_DIR = r"C:\Users\DELL\AppData\Local\Google\Chrome\User Data"

# Which profile to use? Check your Chrome profiles:
# - "Default" = first profile (usually your main account)
# - "Profile 1" = second profile
# - "Profile 2" = third profile, etc.
CHROME_PROFILE = "Default"

# ============= GUID Settings =============
MIN_GUID_COUNT = 5
MAX_GUID_COUNT = 10

# ============= Email Settings =============
EMAIL_FROM = "basharwork2003@gmail.com"  # Your Gmail
EMAIL_PASSWORD = "AAAA"  # Gmail App Password (NOT regular password)
EMAIL_TO = "basharazalloum@gmail.com"   # Recipient email

print("Config loaded successfully!")