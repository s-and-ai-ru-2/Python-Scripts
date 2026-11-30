#!/usr/bin/env python3
"""Simple Twitter search - single responsibility: search for tweets on Twitter."""

import os
import time
from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from webdriver_manager.firefox import GeckoDriverManager


def search_tweets(query: str, email: str, password: str) -> None:
    """Search for tweets with the given query.
    
    Single responsibility: just searches for tweets.
    Handles login and search functionality.
    """
    if not query:
        print("❌ Error: Search query required")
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
        
        # Search
        print(f"🔍 Searching for: {query}")
        driver.get(f'https://twitter.com/search?q={query.replace(" ", "%20")}')
        time.sleep(10)
        
        # Print found tweets
        tweets = driver.find_elements_by_xpath("//div[@data-testid='tweet']")
        print(f"📝 Found {len(tweets)} tweets")
        
        for i, tweet in enumerate(tweets[:5], 1):
            try:
                text = tweet.find_element_by_xpath(".//div[@role='textbox']").text
                print(f"   {i}. {text[:100]}...")
            except:
                pass
        
        print(f"✅ Search completed for: {query}")
        
    finally:
        driver.quit()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Search Twitter tweets')
    parser.add_argument('--query', required=True, help='Search query')
    parser.add_argument('--email', required=True, help='Twitter email')
    parser.add_argument('--password', required=True, help='Twitter password')
    
    args = parser.parse_args()
    search_tweets(query=args.query, email=args.email, password=args.password)
