import sys
from datetime import datetime
import os.path

import pandas as pd


def is_timestamp_file_present(file_path):
    if not os.path.exists(file_path):
        return False
    return True



