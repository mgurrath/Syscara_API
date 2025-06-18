import json
import os
import sys

from utils.paths import CONFIG_PATH


def config_is_present(path_list):
    for path in path_list:
        is_config_file_present(path)


def is_config_file_present(file_path):
    if not os.path.exists(file_path):
        print(f"Error: Config-File: {file_path} doesnt exist or cannot be found")
        sys.exit(1)

def load_config():
    try:
        if not os.path.isfile(CONFIG_PATH):
            raise FileNotFoundError(CONFIG_PATH)

        with open(CONFIG_PATH, 'r') as cfg:
            data = json.load(cfg).get('mandant') or {}
        mandant = data['BP_Mandant']  # will KeyError if missing
        loop    = data.get('BP_LOOP', False) not in ('FALSE','FALSCH')
        sync    = data.get('SYNC_DATE', None)
        if sync == 'None':
            sync = None

        return { 'mandant': mandant, 'loop': loop, 'sync_date': sync }

    except KeyError as e:
        print(f"The attribute {e} is missing in {CONFIG_PATH}.")
        sys.exit(1)
    except FileNotFoundError:
        print(f"Config file not found at {CONFIG_PATH}.")
        sys.exit(1)