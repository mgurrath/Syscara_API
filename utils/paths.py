import os
import sys

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    BASE_DIR = sys._MEIPASS
    EXEC_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    EXEC_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Project-Structure
LOG_TS_DIR = os.path.join(EXEC_DIR, 'logs', 'timestamps')
CFG_DIR = os.path.join(BASE_DIR, 'config')
ERP_DIR = os.path.join(EXEC_DIR, 'erpadmin')
LAYOUT_DIR_PATH = os.path.join(ERP_DIR, 'layouts')

# ——— Main Config File ———
CONFIG_PATH = os.path.join(EXEC_DIR, 'config.json5')

# ——— Constant File ———
CONST_PATH = os.path.join(CFG_DIR,'constants_config.json')

# ——— ERP-Admin files ———
ERP = {
    'dblookup':     os.path.join(ERP_DIR, 'dbLookup.bat'),
    'delete':       os.path.join(ERP_DIR, 'deleteDataFromFile.bat'),
    'import':       os.path.join(ERP_DIR, 'import.bat'),
    'insertDoc':       os.path.join(ERP_DIR, 'InsertDocument.bat'),
    'posAdd':       os.path.join(ERP_DIR, 'vorgangPositionAdd.bat'),
    'posAddFile':   os.path.join(ERP_DIR, 'vorgangPositionAddFromFile.bat'),
    'writeData':    os.path.join(ERP_DIR, 'writeDataFromFile.bat')
}


# ——— Timestamp files ———
TS = {
    'cust':    os.path.join(LOG_TS_DIR, 'customer_timestamp.txt'),
    'veh':     os.path.join(LOG_TS_DIR, 'vehicle_timestamp.txt'),
    'veh_doc': os.path.join(LOG_TS_DIR, 'vehicle_doc_timestamp.txt'),
    'sale':    os.path.join(LOG_TS_DIR, 'sale_order_timestamp.txt'),
    'sale_equip': os.path.join(LOG_TS_DIR, 'sale_order_equip_timestamp.txt'),
    'seller':  os.path.join(LOG_TS_DIR, 'order_seller_timestamp.txt'),
    'sel':     os.path.join(LOG_TS_DIR, 'sale_order_selector_timestamp.txt'),
    'disc':    os.path.join(LOG_TS_DIR, 'sale_order_disc_timestamp.txt'),
    'work':    os.path.join(LOG_TS_DIR, 'work_order_timestamp.txt'),
    'work_equip':      os.path.join(LOG_TS_DIR, 'work_order_equip_timestamp.txt'),
    'warr':    os.path.join(LOG_TS_DIR, 'work_order_warr_timestamp.txt'),
}

# ——— Attribute JSONs ———
ATTR = {
    'cust':     os.path.join(CFG_DIR, 'attributes_customer.json'),
    'veh':      os.path.join(CFG_DIR, 'attributes_vehicle.json'),
    'veh_doc':  os.path.join(CFG_DIR, 'attributes_vehicle_doc.json'),
    'sale':     os.path.join(CFG_DIR, 'attributes_sale_order.json'),
    'sel':      os.path.join(CFG_DIR, 'attributes_sale_order_selector.json'),
    'disc':     os.path.join(CFG_DIR, 'attributes_sale_order_disc.json'),
    'sale_equip': os.path.join(CFG_DIR, 'attributes_sale_order_equip.json'),
    'work':     os.path.join(CFG_DIR, 'attributes_work_order.json'),
    'work_equip':    os.path.join(CFG_DIR, 'attributes_work_order_equip.json'),
    'pos':      os.path.join(CFG_DIR, 'attributes_work_order_position.json'),
    'pos_id':   os.path.join(CFG_DIR, 'attributes_work_order_position_id.json'),
}

# ——— “Extend” JSONs ———
EXT = {
    'cust':    os.path.join(CFG_DIR, 'extend_customer_data.json'),
    'veh':     os.path.join(CFG_DIR, 'extend_vehicle_data.json'),
    'seller':  os.path.join(CFG_DIR, 'extend_order_seller_data.json'),
    'sale':    os.path.join(CFG_DIR, 'extend_sale_order_data.json'),
    'sel':     os.path.join(CFG_DIR, 'extend_sale_order_selector_data.json'),
    'sale_equip': os.path.join(CFG_DIR, 'extend_sale_order_equip_data.json'),
    'disc':    os.path.join(CFG_DIR, 'extend_sale_order_disc_data.json'),
    'work':    os.path.join(CFG_DIR, 'extend_work_order_data.json'),
    'work_equip': os.path.join(CFG_DIR, 'extend_work_order_equip_data.json'),
    'pos':     os.path.join(CFG_DIR, 'extend_work_order_position_data.json'),
    'pos_id':  os.path.join(CFG_DIR, 'extend_work_order_position_id_data.json'),
}

PATH_LIST = [
    ATTR['cust'],    ATTR['veh'],       ATTR['veh_doc'],
    ATTR['sale'],    ATTR['disc'],      ATTR['work'],
    ATTR['sel'],     ATTR['work_equip'],     ATTR['pos'],
    ATTR['pos_id'],  ATTR['sale_equip'], EXT['cust'],
    EXT['veh'],      EXT['sale'],     EXT['seller'],     EXT['sel'],
    EXT['disc'],     EXT['work'],       EXT['work_equip'],    EXT['sale_equip'],
    EXT['pos'],      CONST_PATH,
    EXT['pos_id'],   CONFIG_PATH, LAYOUT_DIR_PATH,

    # ERP batch-scripts
    ERP['dblookup'],
    ERP['delete'],
    ERP['import'],
    ERP['insertDoc'],
    ERP['posAdd'],
    ERP['posAddFile'],
    ERP['writeData']
]
