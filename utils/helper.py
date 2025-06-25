import sys
from datetime import datetime
import os.path

import pandas as pd

from utils.paths import EXEC_DIR


def is_ts_present(file_path):
    if not os.path.exists(file_path):
        return False
    return True

def load_ts_structure():
    # Logdateien-Struktur anlegen, sofern nicht vorhanden
    os.makedirs(os.path.join(EXEC_DIR, 'logs', 'timestamps'), exist_ok=True)



