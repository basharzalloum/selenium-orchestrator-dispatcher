from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

driver = webdriver.Chrome(service=Service())
Service = Service( executable_path="chromedriver.exe")
driver.get("https://orteil.dashnet.org/cookieclicker/")

cookies_id="bigCookie"
cookie_id= "cookies"
products_price_prefix="productPrice"
products_prefix = "product"

WebDriverWait (driver, 5).until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'English')]")))

language= driver.find_element(By.XPATH, "//*[contains(text(), 'English')]")
language.click()


WebDriverWait (driver, 5).until(EC.presence_of_element_located((By.ID, cookies_id)))


cookie= driver.find_element(By.ID, cookies_id)
cookie.click()


while True:
    cookie.click()
    time.sleep(0.1)

    total_cookies= driver.find_element(By.ID, cookie_id).text.split(" ")[0]
    total_cookies= int(total_cookies.replace(",", ""))
    print(total_cookies)

    for i in range(4):
        products_price= driver.find_element(By.ID, products_price_prefix + str(i)).text.replace(",", "")
        if not products_price.isdigit():
            continue
        products_price= int(products_price)

        if total_cookies >= products_price:
            product= driver.find_element(By.ID, products_prefix + str(i))
            product.click()
            print("Compra ->", products_prefix + str(i), products_price)
            break