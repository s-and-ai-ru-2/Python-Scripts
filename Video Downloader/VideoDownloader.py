"""Download the highest-resolution YouTube stream for a video link.

Observable external dependencies:
- ``pytube.YouTube`` (network video client)
- ``builtins.input`` (stdin prompt ``"Enter the link: "``)
- ``stream.download()`` (network transfer and local file write)
"""

from pytube import YouTube


def download_video(link=None, youtube_cls=YouTube, input_fn=input):
    """Download the highest-resolution stream for ``link``.

    All dependency parameters default to the production ``YouTube`` class and
    ``input`` function so existing callers and CLI execution stay unchanged.
    """
    if link is None:
        link = input_fn("Enter the link: ")
    video = youtube_cls(link)
    stream = video.streams.get_highest_resolution()
    stream.download()
    return stream


if __name__ == "__main__":
    stream = download_video()