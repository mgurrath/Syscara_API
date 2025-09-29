import json
import os
import sys

import json5

from utils.paths import CONFIG_PATH

def req_paths_are_present(path_list):
    for path in path_list:
        verify_path_exists(path)


def verify_path_exists(file_path):
    if not os.path.exists(file_path):
        print(f"Error: Necessary File or Directory: {file_path} doesnt exist or cant be found, please ensure its present")
        sys.exit(1)


def _read_raw():
    with open(CONFIG_PATH, 'r') as f:
        return json5.load(f).get("mandant", {})


def load_all():

    data = _read_raw()


    # Config-Attr. mit Sep. einlesen sofern mehrere Mandanten gegeben
    lists = {
        "mandant":          data.get("BP_Mandant", "").split("|"),
        "store_id":         data.get("STORE_ID", "").split("|"),
        "loop":             data.get("BP_LOOP", False),
        "sync":             data.get("SYNC_DATE", None),
        "master_password":  data.get("MASTER_PASSWORD", ""),
        "module_key":       data.get("MODULE_KEY", ""),
        "import_active":    data.get("IMPORT_ACTIVE", ''),
        'intervall':        data.get("INTERVALL", ''),
        'sync_offset':      data.get("SYNC_OFFSET", '')
    }

    # Mandant-Store auf 1:1 ueberpruefen
    if len(lists["mandant"]) != len(lists["store_id"]):
        print('Error: Vioaltion found in Relationship 1:1 between Mandanten and Store Id, please correct that.')
        sys.exit(1)

    count = len(lists["mandant"])

    return lists, count

def pick(lists, idx):

    mandant =           lists["mandant"][idx]
    store_id =          lists["store_id"][idx]
    loop =              lists["loop"].upper() not in ('FALSE', 'FALSCH', '')
    sync =              lists["sync"]
    master_password =   lists['master_password']
    module_key =        lists['module_key']
    import_active =     lists['import_active'].upper() not in ('FALSE', 'FALSCH', '')
    intervall =         lists['intervall']
    sync_offset =       lists['sync_offset']

    if sync == "None": sync = None
    return {
        "mandant":          mandant,
        "store_id":         store_id,
        "loop":             loop,
        "sync_date":        sync,
        'master_password':  master_password,
        'module_key':       module_key,
        "index":            idx,
        'import_active':    import_active,
        'intervall':        intervall,
        'sync_offset':      sync_offset
    }