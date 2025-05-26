import os
import sys


def config_is_present(path_list):
    for path in path_list:
        is_config_file_present(path)


def is_config_file_present(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File: {file_path} doesnt exist or cannot be found")
        sys.exit()
