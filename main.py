# pyinstaller --onefile --add-data "config:config" --add-data "_work:_work" --add-data "import:import" --add-data "files:files"  --name "Syscara" --version-file version.txt main.py
import glob
import os.path
import sys
import time
import shutil
from datetime import datetime

from auth.authenticator import Authenticator
from task.customer_sync import CustomerSync
from task.sale_sync import SaleSync
from task.vehicle_sync import VehicleSync
from task.work_sync import WorkSync
from utils.helper import load_ts_structure
from utils.paths import PATH_LIST, BASE_DIR, EXEC_DIR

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
            log_dir = os.path.join(EXEC_DIR, "logs", "temp")
            os.makedirs(log_dir, exist_ok=True)  # creates dirs if missing

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Datum: {str(datetime.now())}")
                f.write("\n Main started successfully")

            # Einlesen der Config:
            config = pick(cfg_list,idx)
            BP_LOOP = config["loop"]
            MODULE_KEY = config["module_key"]
            MASTER_PASSWORD = config['master_password']
            INTERVALL = config['intervall']
            IMPORT_ACTIVE = config['import_active']

            # Module_key und Token einlesen um Access zu erlangen
            authenticator = Authenticator(MASTER_PASSWORD)
            module_access = authenticator.authenticate(MODULE_KEY).lower()

            # Initialisierung des SysCaraManager-Objekts zum Abrufen der Daten von der Syscara-API
            syscara_manager = SysCaraManager()

            # Fahrzeug-Sync ausfuehren
            if "vehicle" in module_access:
                vehicle_sync = VehicleSync(syscara_manager, config)
                vehicle_sync.call()

            # Addressen-Sync ausfuehren
            if "customer" in module_access:
                customer_sync = CustomerSync(syscara_manager, config)
                customer_sync.call()
                customer_count = customer_sync.count

                # Sofern Adressen importiert wurden, WORK- und SALE-Sync ausfuehren
                if "work" in module_access and customer_count > 0:
                    work_sync = WorkSync(syscara_manager, config)
                    work_sync.call()

                if "sale" in module_access and customer_count > 0:
                    sale_sync = SaleSync(syscara_manager, config)
                    sale_sync.call()


            # _work Verzeichnis bereinigen
            work_dir = os.path.join(BASE_DIR, '_work')
            if os.path.exists(work_dir):
                files = glob.glob(os.path.join(work_dir, '*'))
                for f in files:
                    try:
                        os.remove(f)
                    except Exception as e:
                        print(f"WARNING: Could not remove {f}: {e}")

            # import Verzeichnis bereinigen
            import_dir = os.path.join(BASE_DIR, 'import')
            if os.path.exists(import_dir):
                files = glob.glob(os.path.join(import_dir, '*'))
                for f in files:
                    try:
                        os.remove(f)
                    except Exception as e:
                        print(f"WARNING: Could not remove {f}: {e}")

            # XLSX-Dateien bereinigen, sofern Import active ist
            '''if IMPORT_ACTIVE:
                imports_dir = os.path.join(EXEC_DIR, "imports")

                if os.path.exists(imports_dir):
                    try:
                        shutil.rmtree(imports_dir)
                    except Exception as e:
                        print(f"WARNING: Could not remove {imports_dir}: {e}")
            '''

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

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write("\n Main ended successfully\n")

            # sofern alle Mandanten durchlaufen und keine Loop, Programm beenden
            if not BP_LOOP and idx == 0:
                break

    except PermissionError as e:
        print(f'Sie haben eine Datei geoeffnet, welche das Programm versucht zu behandeln, '
              f'bitte schliessen Sie alle betroffenen Dateien, bevor Sie das Programm erneut starten.')
        sys.exit(1)



