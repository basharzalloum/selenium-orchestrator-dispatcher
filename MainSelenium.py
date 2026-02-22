from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


driver = webdriver.Chrome()

try:
    
    driver.get("https://www.selenium.dev/selenium/web/web-form.html")

    
    driver.find_element(By.NAME, "my-text").send_keys("Selenium Demo")
    driver.find_element(By.CSS_SELECTOR, "button").click()

   
    wait = WebDriverWait(driver, 5)
    msg = wait.until(EC.visibility_of_element_located((By.ID, "message")))
    assert msg.text == "Received!", f"Unexpected message: {msg.text}"

    driver.save_screenshot("result.png")
    print("Demo OK ->", msg.text)

finally:
    driver.quit()