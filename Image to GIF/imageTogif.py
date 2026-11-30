import glob
from PIL import Image
def make_gif(frame_folder):
    """Save a nonempty set of JPGs in lookup order as my_awesome.gif.

    A single JPG supplies one 100 ms frame. For several distinct JPGs,
    the first is the base and the rest are appended in the same order.
    """
    frames = [Image.open(image) for image in glob.glob(f"{frame_folder}/*.JPG")]
    frame_one = frames[0]
    frame_one.save("my_awesome.gif", format="GIF", append_images=frames[1:],
               save_all=True, duration=100, loop=0)
    
if __name__ == "__main__":
    make_gif("/path/to/images")