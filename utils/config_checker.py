import os
import sys



class ConfigChecker:
    def __init__(self):
        pass

    def config_is_present(self,path_list):
        for path in path_list:
            self.is_config_file_present(path)

    def is_config_file_present(self,file_path):
        if not os.path.exists(file_path):
            print(f"Error: File: {file_path} doesnt exist or cannot be found")
            sys.exit()