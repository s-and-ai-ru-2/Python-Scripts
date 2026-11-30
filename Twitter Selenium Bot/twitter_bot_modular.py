#!/usr/bin/env python3
"""Modular Twitter Bot - refactored with single responsibility principles.

This module demonstrates the refactored Twitter bot with separated concerns:
- Authentication (login/logout)
- Tweet posting
- Tweet liking
- tweet searching

Each component has a single responsibility.
"""

from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from webdriver_manager.firefox import GeckoDriverManager


class TwitterAuth:
    """Single responsibility: Authentication operations."""
    
    def __init__(self, email: str, password: str):
        self.email = email
        self.password = password
        self.driver = webdriver.Firefox(executable_path=GeckoDriverManager().install())
        self.logged_in = False
    
    def login(self) -> None:
        self.driver.get('https://twitter.com/')
        time.sleep(4)
        
        self.driver.find_element_by_name('session[username_or_email]').clear()
        self.driver.find_element_by_name('session[username_or_email]').send_keys(self.email)
        self.driver.find_element_by_name('session[password]').clear()
        self.driver.find_element_by_name('session[password]').send_keys(self.password)
        self.driver.find_element_by_name('session[password]').send_keys(Keys.RETURN)
        time.sleep(10)
        self.logged_in = True
        print("✅ Authentication complete")
    
    def logout(self) -> None:
        if not self.logged_in:
            return
        
        self.driver.get('https://twitter.com/home')
        time.sleep(4)
        
        self.driver.find_element_by_xpath("//div[@data-testid='SideNav_AccountSwitcher_Button']").click()
        time.sleep(1)
        
        self.driver.find_element_by_xpath("//a[@data-testid='AccountSwitcher_Logout_Button']").click()
        time.sleep(2)
        
        try:
            self.driver.find_element_by_xpath("//div[@data-testid='confirmationSheetConfirm']").click()
        except:
            pass
        
        time.sleep(3)
        self.logged_in = False
        print("✅ Logout complete")
    
    def close(self):
        self.driver.quit()


class TweetPoster:
    """Single responsibility: Post tweets."""
    
    def __init__(self, auth: TwitterAuth):
        self.auth = auth
    
    def post(self, tweet_body: str) -> None:
        if not self.auth.logged_in:
            raise Exception("Must login first!")
        
        self.auth.driver.get('https://twitter.com/home')
        time.sleep(4)
        
        self.auth.driver.find_element_by_xpath("//a[@data-testid='SideNav_NewTweet_Button']").click()
        time.sleep(4)
        
        body_box = self.auth.driver.find_element_by_xpath("//div[@role='textbox']")
        body_box.clear()
        body_box.send_keys(tweet_body)
        body_box.send_keys(Keys.RETURN)
        time.sleep(5)
        print(f"📝 Tweet posted: {tweet_body}")


class TweetLiker:
    """Single responsibility: Like tweets."""
    
    def __init__(self, auth: TwitterAuth):
        self.auth = auth
    
    def like(self, cycles: int = 10) -> None:
        if not self.auth.logged_in:
            raise Exception("Must login first!")
        
        print(f"👍 Liking tweets ({cycles} cycles)...")
        
        for i in range(cycles):
            try:
                like_btn = self.auth.driver.find_element_by_xpath("//div[@data-testid='like']")
                like_btn.click()
                print(f"   Liked tweet {i+1}/{cycles}")
            except Exception:
                self.auth.driver.execute_script('window.scrollTo(0, document.body.scrollHeight/1.5)')
                time.sleep(3)
                like_btn = self.auth.driver.find_element_by_xpath("//div[@data-testid='like']")
                like_btn.click()
            
            time.sleep(1)
            self.auth.driver.execute_script('window.scrollTo(0, document.body.scrollHeight/1.5)')
            time.sleep(5)
        
        print(f"✅ Liked {cycles} tweets!")


class TwitterSearch:
    """Single responsibility: Search tweets."""
    
    def __init__(self, auth: TwitterAuth):
        self.auth = auth
    
    def search(self, query: str) -> None:
        if not self.auth.logged_in:
            raise Exception("Must login first!")
        
        print(f"🔍 Searching for: {query}")
        self.auth.driver.get(f'https://twitter.com/search?q={query.replace(" ", "%20")}')
        time.sleep(10)
        
        tweets = self.auth.driver.find_elements_by_xpath("//div[@data-testid='tweet']")
        print(f"📝 Found {len(tweets)} tweets")
        
        for i, tweet in enumerate(tweets[:5], 1):
            try:
                text = tweet.find_element_by_xpath(".//div[@role='textbox']").text
                print(f"   {i}. {text[:100]}...")
            except:
                pass
        
        print("✅ Search complete")


# Example usage
if __name__ == "__main__":
    import os
    
    # Initialize authentication
    auth = TwitterAuth(
        email=os.environ.get('EMAIL', 'your_email@example.com'),
        password=os.environ.get('PASSWORD', 'your_password')
    )
    
    try:
        # Login
        auth.login()
        
        # Use each component independently
        poster = TweetPoster(auth)
        poster.post("Hello from modular Twitter bot!")
        
        liker = TweetLiker(auth)
        liker.like(cycles=5)
        
        searcher = TwitterSearch(auth)
        searcher.search("Python automation")
        
    finally:
        # Logout and close
        auth.logout()
        auth.close()
