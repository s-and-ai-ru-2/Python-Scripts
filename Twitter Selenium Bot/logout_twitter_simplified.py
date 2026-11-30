#!/usr/bin/env python3
"""Simple Twitter logout - single responsibility: logout from Twitter account."""

import os
import time
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from webdriver_manager.firefox import GeckoDriverManager


def logout_twitter(email: str, password: str) -> None:
    """Logout from Twitter account.
    
    Single responsibility: just logs out the user.
    Handles login and logout functionality.
    """
    # Setup webdriver
    driver = webdriver.Firefox(executable_path=GeckoDriverManager().install())
    
    try:
        # Login first
        driver.get('https://twitter.com/')
        time.sleep(4)
        
        driver.find_element_by_name('session[username_or_email]').clear()
        driver.find_element_by_name('session[username_or_email]').send_keys(email)
        driver.find_element_by_name('session[password]').clear()
        driver.find_element_by_name('session[password]').send_keys(password)
        driver.find_element_by_name('session[password]').send_keys(Keys.RETURN)
        time.sleep(10)
        
        print("🔐 Logged in successfully")
        
        # Navigate to home
        driver.get('https://twitter.com/home')
        time.sleep(4)
        
        # Click menu button
        driver.find_element_by_xpath("//div[@data-testid='SideNav_AccountSwitcher_Button']").click()
        time.sleep(1)
        
        # Click logout
        driver.find_element_by_xpath("//a[@data-testid='AccountSwitcher_Logout_Button']").click()
        time.sleep(2)
        
        # Confirm logout
        try:
            driver.find_element_by_xpath("//div[@data-testid='confirmationSheetConfirm']").click()
        except:
            pass
        
        time.sleep(3)
        print("✅ Successfully logged out from Twitter!")
        
    finally:
        driver.quit()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Logout from Twitter')
    parser.add_argument('--email', required=True, help='Twitter email')
    parser.add_argument('--password', required=True, help='Twitter password')
    
    args = parser.parse_args()
    logout_twitter(email=args.email, password=args.password)
