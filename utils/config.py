import json
import os
import sys

from utils.paths import CONFIG_PATH

def config_is_present(path_list):
    for path in path_list:
        is_config_file_present(path)


def is_config_file_present(file_path):
    if not os.path.exists(file_path):
        print(f"Error: Config-File: {file_path} doesnt exist or cant be found, please ensure its present")
        sys.exit(1)


def _read_raw():
    with open(CONFIG_PATH, 'r') as f:
        return json.load(f).get("mandant", {})


def load_all():

    data = _read_raw()


    # Config-Attr. mit Sep. einlesen sofern mehrere Mandanten gegeben
    lists = {
        "mandant":      data.get("BP_Mandant", "").split("|"),
        "store":        data.get("store_id", "").split("|"),
        "loop":         data.get("BP_LOOP", False),
        "sync":         data.get("SYNC_DATE", None),
        "token":        data.get("BP_Token", ""),
        "module_key":   data.get("Module_key", ""),
        "import_active": data.get("Import_active", '')
    }

    print(f'Aktuell: {lists['import_active']}')

    # Mandant-Store auf 1:1 ueberpruefen
    if len(lists["mandant"]) != len(lists["store"]):
        print('Error: Vioaltion found in Relationship 1:1 between Mandanten and Store Id, please correct that.')
        sys.exit(1)

    count = len(lists["mandant"])

    return lists, count

def pick(lists, idx):

    mandant =   lists["mandant"][idx]
    store =     lists["store"][idx]
    loop =      lists["loop"].upper() not in ('FALSE', 'FALSCH', '')
    sync =      lists["sync"]
    token =     lists['token']
    module_key = lists['module_key']
    import_active = lists['import_active'].upper() not in ('FALSE', 'FALSCH', '')

    if sync == "None": sync = None
    return {
        "mandant": mandant,
        "store": store,
        "loop": loop,
        "sync_date": sync,
        'token': token,
        'module_key': module_key,
        "index": idx,
        'import_active': import_active
    }