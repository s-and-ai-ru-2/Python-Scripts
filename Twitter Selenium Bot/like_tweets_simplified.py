#!/usr/bin/env python3
"""Simple tweet liker - single responsibility: like tweets on Twitter homepage."""

import os
import time
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from webdriver_manager.firefox import GeckoDriverManager


def like_tweets(cycles: int = 10, email: str = None, password: str = None) -> None:
    """Like tweets on Twitter homepage for specified number of cycles.
    
    Single responsibility: just likes tweets.
    Handles login and like functionality.
    """
    if not email or not password:
        print("❌ Error: Email and password required")
        return
    
    # Setup webdriver
    driver = webdriver.Firefox(executable_path=GeckoDriverManager().install())
    
    try:
        # Login
        driver.get('https://twitter.com/')
        time.sleep(4)
        
        driver.find_element_by_name('session[username_or_email]').clear()
        driver.find_element_by_name('session[username_or_email]').send_keys(email)
        driver.find_element_by_name('session[password]').clear()
        driver.find_element_by_name('session[password]').send_keys(password)
        driver.find_element_by_name('session[password]').send_keys(Keys.RETURN)
        time.sleep(10)
        
        # Like tweets
        print(f"👍 Starting to like tweets ({cycles} cycles)...")
        
        for i in range(cycles):
            try:
                like_button = driver.find_element_by_xpath("//div[@data-testid='like']")
                like_button.click()
                print(f"   Liked tweet {i+1}/{cycles}")
            except Exception:
                # Scroll down and try again
                driver.execute_script('window.scrollTo(0, document.body.scrollHeight/1.5)')
                time.sleep(3)
                like_button = driver.find_element_by_xpath("//div[@data-testid='like']")
                like_button.click()
            
            time.sleep(1)
            driver.execute_script('window.scrollTo(0, document.body.scrollHeight/1.5)')
            time.sleep(5)
        
        print(f"✅ Liked {cycles} tweets successfully!")
        
    finally:
        driver.quit()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Like tweets on Twitter')
    parser.add_argument('--cycles', type=int, default=10, help='Number of cycles to like tweets')
    parser.add_argument('--email', required=True, help='Twitter email')
    parser.add_argument('--password', required=True, help='Twitter password')
    
    args = parser.parse_args()
    like_tweets(cycles=args.cycles, email=args.email, password=args.password)
