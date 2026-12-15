
import os
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


BASE_URL = os.getenv("SLOTSYNC_BASE_URL", "http://localhost:8000")

TEST_EMAIL = os.getenv(
    "SLOTSYNC_TEST_EMAIL",
    "selenium.test@slotsync.com"
)

TEST_PASSWORD = os.getenv(
    "SLOTSYNC_TEST_PASSWORD",
    "Selenium@123"
)


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()

    # Visible Chrome browser for local testing
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")

    browser = webdriver.Chrome(options=options)

    yield browser

    browser.quit()


def test_login_and_logout(driver):

    wait = WebDriverWait(driver, 15)

    # Open SlotSync application
    driver.get(BASE_URL)

    # Verify login form is visible
    assert driver.find_element(By.ID, "loginForm").is_displayed()

    # Login using the existing Selenium test account
    driver.find_element(By.ID, "loginEmail").send_keys(TEST_EMAIL)
    driver.find_element(By.ID, "loginPassword").send_keys(TEST_PASSWORD)

    driver.find_element(By.ID, "loginForm").submit()

    # Verify successful login
    wait.until(
        EC.visibility_of_element_located(
            (By.ID, "logoutButton")
        )
    )

    assert driver.find_element(By.ID, "logoutButton").is_displayed()
    print("Login successful!")

    # Logout
    driver.find_element(By.ID, "logoutButton").click()

    # Verify successful logout
    wait.until(
        EC.visibility_of_element_located(
            (By.ID, "loginForm")
        )
    )

    assert driver.find_element(By.ID, "loginForm").is_displayed()
    print("Logout successful!")

    print("Selenium login and logout test passed!")
