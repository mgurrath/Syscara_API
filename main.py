# pyinstaller --onefile --add-data "config:config" --add-data "_work:_work" --add-data "import:import" --add-data "files:files"  --name "Syscara" --version-file version.txt main.py
import glob
import os.path
import sys
import time

from auth.authenticator import Authenticator
from task.customer import Customer
from task.sale import Sale
from task.vehicle import Vehicle
from task.work import Work
from utils.helper import load_ts_structure
from utils.paths import PATH_LIST, BASE_DIR

from utils.config import req_paths_are_present, load_all, pick, create_config_file
from manager.syscara_manager import SysCaraManager

# EXE mit Flag ausfueheren
if len(sys.argv) == 2:
    if sys.argv[1] == '--init':
        # Config-File generieren
        create_config_file()
        sys.exit('Created')

# Auf Existenz der Config-Files ueberpruefen
req_paths_are_present(PATH_LIST)

# Timestamp-Struktur laden sofern nicht vorhanden
load_ts_structure()

cfg_list, cfg_size = load_all()

idx = int(os.getenv("CONFIG_INDEX", 0)) % cfg_size

if __name__ == "__main__":
    try:
        while True:
            # Einlesen der Config:
            config = pick(cfg_list,idx)
            BP_LOOP = config["loop"]
            MODULE_KEY = config["module_key"]
            MASTER_PASSWORD = config['master_password']
            INTERVALL = config['intervall']

            # Module_key und Token einlesen um Access zu erlangen
            authenticator = Authenticator(MASTER_PASSWORD)
            module_access = authenticator.authenticate(MODULE_KEY)

            # Initialisierung des SysCaraManager-Objekts zum Abrufen der Daten von der Syscara-API
            syscara_manager = SysCaraManager()

            if 'customer' in module_access:
                # Kunden-Task Objekt init. und ausfuehren
                customer_task = Customer(syscara_manager, config)
                customer_task.call()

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

            if INTERVALL and BP_LOOP and idx == 0:
                try:
                    intervall_val = int(INTERVALL) * 60
                except Exception as e:
                    print(f'Die Eingabe fuer das Intervall ist ungueltig, bitte passen Sie diese in der Config an')
                    sys.exit(1)

                time.sleep(intervall_val)

            # sofern alle Mandanten durchlaufen und keine Loop, Programm beenden
            if not BP_LOOP and idx == 0:
                break

    except PermissionError as e:
        print(e)
        print(f'Sie haben eine Datei geoeffnet, welche das Programm versucht zu behandeln, '
              f'bitte schliessen Sie alle betroffenen Dateien, bevor Sie das Programm erneut starten.')
        sys.exit(1)



