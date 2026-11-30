#!/usr/bin/env python3
"""Simple tweet poster - single responsibility: post a tweet to Twitter."""

import os
import time
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from webdriver_manager.firefox import GeckoDriverManager


def post_tweet(tweet_body: str, email: str, password: str) -> None:
    """Post a single tweet to Twitter.
    
    Single responsibility: just posts a tweet.
    Handles login, posting, and logout internally.
    """
    # Setup webdriver
    driver = webdriver.Firefox(executable_path=GeckoDriverManager().install())
    
    try:
        # Login
        driver.get('https://twitter.com/')
        time.sleep(4)
        
        # Enter credentials
        driver.find_element_by_name('session[username_or_email]').clear()
        driver.find_element_by_name('session[username_or_email]').send_keys(email)
        driver.find_element_by_name('session[password]').clear()
        driver.find_element_by_name('session[password]').send_keys(password)
        driver.find_element_by_name('session[password]').send_keys(Keys.RETURN)
        time.sleep(10)
        
        # Post tweet
        driver.get('https://twitter.com/home')
        time.sleep(4)
        driver.find_element_by_xpath("//a[@data-testid='SideNav_NewTweet_Button']").click()
        time.sleep(4)
        
        tweet_box = driver.find_element_by_xpath("//div[@role='textbox']")
        tweet_box.clear()
        tweet_box.send_keys(tweet_body)
        
        # Submit tweet
        tweet_box.send_keys(Keys.RETURN)
        time.sleep(5)
        
        print(f"✅ Tweet posted successfully: {tweet_body}")
        
    finally:
        # Cleanup - close browser
        driver.quit()


if __name__ == "__main__":
    # Get credentials from environment
    email = os.environ.get('EMAIL')
    password = os.environ.get('PASSWORD')
    
    if not email or not password:
        print("❌ Error: Set EMAIL and PASSWORD environment variables")
        exit(1)
    
    tweet = os.environ.get('TWEET_BODY', "My bot's first tweet!")
    post_tweet(tweet, email, password)
