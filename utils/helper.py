import sys
from datetime import datetime
import os.path

import pandas as pd


def is_timestamp_file_present(file_path):
    if not os.path.exists(file_path):
        try:
            now = datetime.now()
            with open(file_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d-%H-%M-%S'))
        except Exception as e:
            print(f"Error at creating new timestamp-file: {e}")


