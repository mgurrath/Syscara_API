"""
Path configuration module.

This module defines all file paths and directory locations used throughout
the application, including configuration files, ERP-Admin batch scripts,
timestamp files, and log directories.
"""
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

# ��� Main Config File ���
CONFIG_PATH = os.path.join(EXEC_DIR, 'config.json5')

# ��� Constant File ���
CONST_PATH = os.path.join(CFG_DIR,'constants_config.json5')

# ��� ERP-Admin files ���
ERP = {
    'dblookup':     os.path.join(ERP_DIR, 'dbLookup.bat'),
    'delete':       os.path.join(ERP_DIR, 'deleteDataFromFile.bat'),
    'import':       os.path.join(ERP_DIR, 'import.bat'),
    'insertDoc':       os.path.join(ERP_DIR, 'InsertDocument.bat'),
    'posAdd':       os.path.join(ERP_DIR, 'vorgangPositionAdd.bat'),
    'posAddFile':   os.path.join(ERP_DIR, 'vorgangPositionAddFromFile.bat'),
    'writeData':    os.path.join(ERP_DIR, 'writeDataFromFile.bat')
}


# ��� Timestamp files ���
TS = {
    'cust':    os.path.join(LOG_TS_DIR, 'customer_timestamp.txt'),
    'veh':     os.path.join(LOG_TS_DIR, 'vehicle_timestamp.txt'),
    'veh_doc': os.path.join(LOG_TS_DIR, 'vehicle_doc_timestamp.txt'),
    'sale':    os.path.join(LOG_TS_DIR, 'sale_order_timestamp.txt'),
    'sel':     os.path.join(LOG_TS_DIR, 'sale_order_selector_timestamp.txt'),
    'disc':    os.path.join(LOG_TS_DIR, 'sale_order_disc_timestamp.txt'),
    'work':    os.path.join(LOG_TS_DIR, 'work_order_timestamp.txt'),
    'work_equip':      os.path.join(LOG_TS_DIR, 'work_order_equip_timestamp.txt'),
    'warr':    os.path.join(LOG_TS_DIR, 'work_order_warr_timestamp.txt'),
}

# ��� Attribute JSONs ���
ATTR = {
    'cust':     os.path.join(CFG_DIR, 'attributes_customer.json5'),
    'veh':      os.path.join(CFG_DIR, 'attributes_vehicle.json5'),
    'veh_doc':  os.path.join(CFG_DIR, 'attributes_vehicle_doc.json5'),
    'sale':     os.path.join(CFG_DIR, 'attributes_sale_order.json5'),
    'sel':      os.path.join(CFG_DIR, 'attributes_sale_order_selector.json5'),
    'disc':     os.path.join(CFG_DIR, 'attributes_sale_order_disc.json5'),
    'work':     os.path.join(CFG_DIR, 'attributes_work_order.json5'),
    'work_equip':    os.path.join(CFG_DIR, 'attributes_work_order_equip.json5'),
    'pos':      os.path.join(CFG_DIR, 'attributes_work_order_position.json5'),
    'pos_id':   os.path.join(CFG_DIR, 'attributes_work_order_position_id.json5'),
}

# ��� �Extend� JSONs ���
EXT = {
    'cust':    os.path.join(CFG_DIR, 'extend_customer_data.json5'),
    'veh':     os.path.join(CFG_DIR, 'extend_vehicle_data.json5'),
    'seller':  os.path.join(CFG_DIR, 'extend_order_seller_data.json5'),
    'sale':    os.path.join(CFG_DIR, 'extend_sale_order_data.json5'),
    'sel':     os.path.join(CFG_DIR, 'extend_sale_order_selector_data.json5'),
    'sale_equip': os.path.join(CFG_DIR, 'extend_sale_order_equip_data.json5'),
    'disc':    os.path.join(CFG_DIR, 'extend_sale_order_disc_data.json5'),
    'work':    os.path.join(CFG_DIR, 'extend_work_order_data.json5'),
    'work_equip': os.path.join(CFG_DIR, 'extend_work_order_equip_data.json5'),
    'pos':     os.path.join(CFG_DIR, 'extend_work_order_position_data.json5'),
    'pos_id':  os.path.join(CFG_DIR, 'extend_work_order_position_id_data.json5'),
}

PATH_LIST = [
    ATTR['cust'],    ATTR['veh'],       ATTR['veh_doc'],
    ATTR['sale'],    ATTR['disc'],      ATTR['work'],
    ATTR['sel'],     ATTR['work_equip'],     ATTR['pos'],
    ATTR['pos_id'],  EXT['cust'],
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
