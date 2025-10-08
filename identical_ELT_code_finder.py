import os
import hashlib
import sys
import shutil

# Set the excluded_substring here (leave it as None if no exclusion is needed)
excluded_substring = "static int test_number"

def get_file_hash(filename):
    # Helper function to calculate the hash of a file's content
    hash_md5 = hashlib.md5()
    with open(filename, "rb") as f:
        for line in f:
            if excluded_substring and excluded_substring in line:
                continue
            hash_md5.update(line)
    return hash_md5.hexdigest()

def find_duplicate_files(directory, copy_to_directory=None):
    file_hashes = {}  # Dictionary to store file hashes and their corresponding filenames
    unique_files = []  # List to store files without duplicates

    # Traverse through all files in the given directory and its subdirectories
    for root, _, files in os.walk(directory):
        for filename in files:
            filepath = os.path.join(root, filename)
            file_hash = get_file_hash(filepath)

            # Check if the file hash already exists in the dictionary
            if file_hash in file_hashes:
                file_hashes[file_hash].append(filepath)
            else:
                file_hashes[file_hash] = [filepath]
                unique_files.append(filepath)

    # Filter and print out the filenames with the same content
    for file_list in file_hashes.values():
        if len(file_list) > 1:
            print("Duplicate files with the same content:")
            first_instance_copied = False
            for filepath in file_list:
                print(filepath)
                if not first_instance_copied and copy_to_directory:
                    # Copy the first instance of the file to the specified directory
                    target_directory = os.path.join(copy_to_directory, os.path.basename(filepath))
                    shutil.copy(filepath, target_directory)
                    first_instance_copied = True
            print("-------------------")

    # Print the files without duplicates and copy them to the specified directory if provided
    if copy_to_directory:
        print("Files without duplicates:")
        for filepath in unique_files:
            print(filepath)
            target_directory = os.path.join(copy_to_directory, os.path.basename(filepath))
            shutil.copy(filepath, target_directory)
        print("-------------------")

    # Print the total number of duplicate files found
    duplicate_count = sum(1 for file_list in file_hashes.values() if len(file_list) > 1)
    print("Total number of duplicate files: %d" % duplicate_count)

if __name__ == "__main__":
    # Check if the correct number of command-line arguments is provided
    if len(sys.argv) not in (2, 3):
        print("Usage: python script.py <directory_path> [copy_to_directory]")
    else:
        # Get the directory path from the command-line argument
        directory_path = sys.argv[1]
        copy_to_directory = sys.argv[2] if len(sys.argv) == 3 else None
        find_duplicate_files(directory_path, copy_to_directory)
