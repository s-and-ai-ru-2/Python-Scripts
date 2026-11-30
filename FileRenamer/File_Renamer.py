import os
import re

# Prompt the user for the directory path where files need to be renamed
directory = input("Enter path: ")

# Provide instructions on how to use regex for searching specific files
print("To look for specific files, enter what you know, using .* for any characters you don't know.")
print("For example: IMG.* will filter files that start with IMG")

# Get the regex pattern to match files and the new base name for renaming
pattern = input("Enter pattern: ")
new_name = input("Enter the new name: ")

def _build_renamed_path(directory, file, new_name, counter):
    """Build the destination path for a matched file using its extension and counter."""
    filetype = file.split('.')[-1]
    return directory + '/' + new_name + str(counter) + '.' + filetype

def rename_files(directory, pattern, new_name):
    # List all files in the specified directory
    files = os.listdir(directory)
    counter = 0  # Initialize a counter for unique naming

    # Iterate over each file in the directory
    for file in files:
        # Check if the file matches the given pattern
        if re.match(pattern, file):
            target_path = _build_renamed_path(directory, file, new_name, counter)
            # Rename the file with the new base name and counter
            os.rename(directory + '/' + file, target_path)
            counter += 1  # Increment the counter for the next file

# Call the function to rename files
rename_files(directory, pattern, new_name)
