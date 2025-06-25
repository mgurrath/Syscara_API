# pyinstaller --onefile --add-data "config:config" --add-data "_work:_work" --add-data "erpadmin:erpadmin" --add-data "layouts:layouts" --add-data "import:import"  --name "Syscara_PIM" main.py
import glob
import os.path
import sys

from auth.authenticator import Authenticator
from task.customer import Customer
from task.sale import Sale
from task.vehicle import Vehicle
from task.work import Work
from utils.helper import load_ts_structure
from utils.paths import PATH_LIST, BASE_DIR

from utils.config import config_is_present, load_all, pick
from manager.syscara_manager import SysCaraManager

# Auf Existenz der Config-Files ueberpruefen
config_is_present(PATH_LIST)

# Timestamp-Struktur laden sofern nicht vorhanden
load_ts_structure()

cfg_list, cfg_size = load_all()

idx = int(os.getenv("CONFIG_INDEX", 0)) % cfg_size

if __name__ == "__main__":
    while True:

        # Einlesen der Config:
        config = pick(cfg_list,idx)
        BP_LOOP = config["loop"]
        TOKEN = config["token"]
        MODULE_KEY = config['module_key']

        # Module_key und Token einlesen um Access zu erlangen
        authenticator = Authenticator(MODULE_KEY)
        module_access = authenticator.authenticate(TOKEN)

        # Initialisierung des SysCaraManager-Objekts zum Abrufen der Daten von der Syscara-API
        syscara_manager = SysCaraManager()

        if 'customer' in module_access:
            # Kunden-Task Objekt init. und ausfuehren
            customer_task = Customer(syscara_manager, config)
            customer_task.call()

        with open(os.path.join(BASE_DIR, 'erpadmin', 'ERPAdmin DV.log'), 'r') as f:
            print(f.read())
        sys.exit(0)

        if 'vehicle' in module_access:
            # Fahrzeug-Task Objekt init. und ausfuehren
            vehicle_task = Vehicle(syscara_manager, config)
            vehicle_task.call()

        if 'sale' in module_access:
            # Sale-Task. Objekt init. und ausfuehren
            sale_task = Sale(syscara_manager, config)
            sale_task.call()

        if 'work' in module_access:
            # Work-Task Objekt init. und ausfuehren
            work_task = Work(syscara_manager, config)
            work_task.call()

        # Ordner bereinigen
        files = glob.glob(os.path.join(BASE_DIR, '_work', '*'))
        for f in files:
            os.remove(f)
        files = glob.glob(os.path.join(BASE_DIR, 'import', '*'))
        for f in files:
            os.remove(f)

        # Naechsten Mandanten/ Store durchfuehren (wrap-around)
        idx = (idx + 1) % cfg_size
        os.environ["CONFIG_INDEX"] = str(idx)

        # sofern alle Mandanten durchlaufen und keine Loop, Programm beenden
        if not BP_LOOP and idx == 0:
            break





