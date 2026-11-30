import os
from twitter_bot_class import TwitterBot


def post_tweet(email=None, password=None, tweet_text="My bot's first tweet!", bot_class=TwitterBot):
    """Execute the post-tweet lifecycle (login, post, logout) with error handling.

    Parameters
    ----------
    email : str, optional
        User email for Twitter account. Defaults to os.environ['EMAIL'].
    password : str, optional
        User password for Twitter account. Defaults to os.environ['PASSWORD'].
    tweet_text : str, optional
        The tweet text to post. Defaults to "My bot's first tweet!".
    bot_class : type, optional
        Bot class constructor. Defaults to TwitterBot.

    Returns
    -------
    bool
        True if the tweet was posted successfully, False if an error occurred.
    """
    if email is None:
        email = os.environ['EMAIL']
    if password is None:
        password = os.environ['PASSWORD']
    pj = bot_class(email, password)
    try:
        pj.login()
        pj.post_tweets(tweet_text)
        pj.logout()
        return True
    except Exception as e:
        pj.logout()
        print(e)
        return False


if __name__ == "__main__":
    post_tweet()
