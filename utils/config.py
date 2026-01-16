"""
Configuration loading module.

This module handles loading configuration from the main config.json5 file,
providing functions to parse and validate configuration settings for the
SysCara API integration.
"""
import json
import os
import sys

import json5

from utils.paths import CONFIG_PATH


def req_paths_are_present(path_list):
    """
    Verify that all required file paths exist.

    Args:
        path_list: List of file paths to verify

    Exits:
        If any path in the list doesn't exist
    """
    for path in path_list:
        verify_path_exists(path)


def verify_path_exists(file_path):
    """
    Verify that a file or directory path exists.

    Args:
        file_path: Path to verify

    Exits:
        If the path doesn't exist
    """
    if not os.path.exists(file_path):
        print(f"Error: Necessary File or Directory: {file_path} doesnt exist or cant be found, please ensure its present")
        sys.exit(1)


def _read_raw():
    """
    Read the mandant section from the main config file.

    Returns:
        dict: The mandant configuration dictionary
    """
    with open(CONFIG_PATH, 'r') as f:
        return json5.load(f).get("mandant", {})


def load_all():
    """
    Load all configuration values from the config file.

    Parses the mandant configuration and splits multi-tenant values
    (separated by |) into lists. Validates that tenant and store_id
    have a 1:1 relationship.

    Returns:
        tuple: (dict of configuration lists, int count of tenants)

    Exits:
        If tenant and store_id counts don't match
    """
    data = _read_raw()

    # Config-Attr. mit Sep. einlesen sofern mehrere Mandanten gegeben
    lists = {
        "mandant":                  data.get("BP_Mandant", "").split("|"),
        "store_id":                 data.get("STORE_ID", "").split("|"),
        "loop":                     data.get("BP_LOOP", False),
        "sync_date":                data.get("SYNC_DATE", None),
        "master_password":          data.get("MASTER_PASSWORD", ""),
        "module_key":               data.get("MODULE_KEY", ""),
        "import_active":            data.get("IMPORT_ACTIVE", ''),
        'intervall':                data.get("INTERVALL", ''),
        'sync_offset':              data.get("SYNC_OFFSET", ''),
        'sale_pos_import':          data.get("SALE_POS_IMPORT", False),
        "full_address_sync":        data.get("FULL_ADDRESS_SYNC", ''),
        "full_vehicle_sync":        data.get("FULL_VEHICLE_SYNC", '')
    }

    # Mandant-Store auf 1:1 ueberpruefen
    if len(lists["mandant"]) != len(lists["store_id"]):
        print('Error: Vioaltion found in Relationship 1:1 between Mandanten and Store Id, please correct that.')
        sys.exit(1)

    count = len(lists["mandant"])

    return lists, count

def pick(lists, idx):
    """
    Extract configuration for a specific tenant index.

    Args:
        lists: Dictionary of configuration lists from load_all()
        idx: Index of the tenant to extract configuration for

    Returns:
        dict: Configuration dictionary with values for the specific tenant
    """
    mandant =               lists["mandant"][idx]
    store_id =              lists["store_id"][idx]
    loop =                  lists["loop"].upper() not in ('FALSE', 'FALSCH', '')
    sync_date =             lists["sync_date"]
    master_password =       lists['master_password']
    module_key =            lists['module_key']
    import_active =         lists['import_active'].upper() not in ('FALSE', 'FALSCH', '')
    intervall =             lists['intervall']
    sync_offset =           lists['sync_offset']
    sale_pos_import =       lists['sale_pos_import'].upper() not in ('FALSE', 'FALSCH', '')
    full_address_sync =     lists['full_address_sync'].upper() not in ('FALSE', 'FALSCH', '')
    full_vehicle_sync =     lists['full_vehicle_sync'].upper() not in ('FALSE', 'FALSCH', '')


    if sync_date == "None" or sync_date == "none" or sync_date == "" : sync_date = None
    return {
        "mandant":          mandant,
        "store_id":         store_id,
        "loop":             loop,
        "sync_date":        sync_date,
        'master_password':  master_password,
        'module_key':       module_key,
        "index":            idx,
        'import_active':    import_active,
        'intervall':        intervall,
        'sync_offset':      sync_offset,
        'sale_pos_import':  sale_pos_import,
        'full_address_sync':      full_address_sync,
        'full_vehicle_sync':      full_vehicle_sync
    }


def create_config_file():
    template_str = '''// Syscara Version 2.0.0.4
{
    "username": "scAPI_bueroplus",
    "password": "afK?Ff_%+wF-YBrFqQ_Q-VW_P%T8?-7=RrVWMxKTB9tYbzMPT/9F3aKdWTNp/hpc",
    "mandant": {
        // Modul-Schluessel, also Umpfang des Programms, ob nur Fahrzeuge, oder auch SALE oder WORK
        "MODULE_KEY": "GHRW1zs58zCu6P52dktNAb4etGb3UOPqAu3Yy4z9HdMeYu3XqoR2Z-uqg9WX1rFGORf3Jfjr",
        // Nicht anfassen
        "MASTER_PASSWORD": "H@7%rQx!zP2&wL9*K1dM",
        // Import-Funktion an/ausschalten im Bezug auf das Importieren der Daten nach Buero-plus
        "IMPORT_ACTIVE": "false",
        // An/Ausschalten ob Programm Endlos durchlaufen soll?
        "BP_LOOP": "false",
        // Intervall zwischen den Ausfuehrungen , in (min.)
        "INTERVALL": "10",
        // Synchronisations-Datum setzen fuer wann Daten von der API abgerufen werden sollen (YYYY-MM-DD)
        "SYNC_DATE": "",
        // Synchronisation-zeit in Bezug auf Datum/Uhrzeit nach hinten setzen zb vor 1 stunde.. (60) , in (min.)
        "SYNC_OFFSET": "",
        // Daten nur von einem Geschaeft aus der API abrufen
        "STORE_ID": "",
        // Sollen alle Addressen, trotz Standort importiert werden? (true/false)
        "FULL_ADDRESS_SYNC": "false",
        // Sollen alle Fahrzeuge, trotz Standort importiert werden? (true/false)
        "FULL_VEHICLE_SYNC": "false",
        // An/Ausschalten (WAHR/FALSCH) ob SALE Vorgaenge gebuendelt oder zusaetzlich durch Positionen importiert werden soll
        "SALE_POS_IMPORT": "FALSCH",

        "BP_SyscaraIdent": "SC",
        "BP_Lagernummer": "1",
        "BP_ArtNrSonstige": "-",
        "BP_Mandant": "1",
        "BP_MAND_LANDKZ": "DE",
        "BP_MAND_Std_StSz": "1,19",
        "BP_ORDERS_TextKz1": "WAHR",
        "BP_ORDERS_TextKz2": "WAHR",
        "BP_ORDERS_TextKz3": "WAHR",
        "BP_ORDERS_TextKz4": "WAHR",
        "BP_CUSTOMER_TextKz1": "FALSCH",
        "BP_CUSTOMER_TextKz2": "FALSCH",
        "BP_CUSTOMER_TextKz3": "FALSCH",
        "BP_CUSTOMER_TextKz4": "FALSCH",
        "BP_CUSTOMER_TextKz5": "FALSCH",
        "BP_CUSTOMER_Status": "Syscara",
        "BP_CUSTOMER_RabKz": "WAHR",
        "BP_CUSTOMER_IklStKz": "WAHR",
        "BP_CUSTOMER_ZahlBed": "sofort ohne Abzug",
        "BP_CUSTOMER_NettoTg": "7",

        "SALE_ORDERS_BelegArtNr": "112",
        "SALE_ORDERS_BelegArtKuBez": "ABF",
        "SALE_ORDERS_EZ": "Vog.Sel19",
        "SALE_ORDERS_Type": "Vog.Sel14",
        "SALE_ORDERS_ModelYear": "Vog.Sel18",
        "SALE_ORDERS_VIN": "Vog.Sel16",
        "SALE_ORDERS_Model": "Vog.Sel13",
        "SALE_ORDERS_Producer": "Vog.Sel12",
        "SALE_ORDERS_KM": "Vog.Sel29",
        "SALE_ORDERS_NumberPlate": "Vog.Sel2",
        "SALE_ORDERS_DISCOUNT_ArtNr": "NACHLASS",
        "SALE_ORDERS_SEL_ArtNr": "Sel11",
        "SALE_ORDERS_SEL_Vat": "Sel43",

        "WORK_ORDERS_BelegArtNrService": "101",
        "WORK_ORDERS_BelegArtKuBezService": "WA",
        "WORK_ORDERS_BelegArtNrParts": "30",
        "WORK_ORDERS_BelegArtKuBezParts": "AB",
        "WORK_ORDERS_BelegArtNrIntern": "117",
        "WORK_ORDERS_BelegArtKuBezInternAdrNr": "70000",
        "WORK_ORDERS_BelegArtKuBezIntern": "WA-I",
        "WORK_ORDERS_BelegArtNrAuslieferung": "117",
        "WORK_ORDERS_BelegArtKuBezAuslieferung": "WA-I",
        "WORK_ORDERS_BelegArtNrGarantie": "102",
        "WORK_ORDERS_BelegArtKuBezGarantie": "GA",
        "WORK_ORDERS_abrechnen": "Sel26",
        "WORK_ORDERS_EZDat": "Sel19",
        "WORK_ORDERS_LicensePlate": "Vog.Sel2",

        "WORK_ORDERS_EQUIPMENT_Regulierer": "VPo.Sel5",
        "WORK_ORDERS_EQUIPMENT_Abteilung": "VPo.Sel4",
        "WORK_ORDERS_EQUIPMENT_LagerPos": "VPo.Sel6",
        "WORK_ORDERS_EQUIPMENT_Lager": "VPo.Sel6",
        "WORK_ORDERS_EQUIPMENT_Status": "VPo.Sel2",
        "WORK_ORDERS_EQUIPMENT_GeplZeit": "VPo.Sel8",
        "WORK_ORDERS_EQUIPMENT_GestZeit": "VPo.Sel9",
        "WORK_ORDERS_EQUIPMENT_TEXTS_WORK": "VPo.Sel10",
        "WORK_ORDERS_EQUIPMENT_TEXTS_QUALITY": "VPo.Sel11",
        "WORK_ORDERS_EQUIPMENT_TEXTS_SALES": "VPo.Sel12",
        "WORK_ORDERS_EQUIPMENT_TEXTS_REMARKS": "VPo.Sel7",

        "WORK_ORDERS_EQUIPMENT_NoDiscount": "FALSCH",
        "WORK_ORDERS_EQUIPMENT_Sets": "WAHR",
        "WORK_ORDERS_EQUIPMENT_MergeStorage": "WAHR",

        "VEHICLES_PreArtNr": "MW",
        "VEHICLES_SEL_Vat": "Sel39"

    }
}
'''

    with open(CONFIG_PATH, 'w', encoding='latin-1') as file:
        file.write(template_str)
