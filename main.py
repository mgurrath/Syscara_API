import os.path
from task.customer import Customer
from task.sale import Sale
from task.vehicle import Vehicle
from task.work import Work
from utils.paths import PATH_LIST

from utils.config import config_is_present, load_all, pick
from manager.syscara_manager import SysCaraManager


cfg_list, cfg_size = load_all()

idx = int(os.getenv("CONFIG_INDEX", 0)) % cfg_size

if __name__ == "__main__":
    while True:
        #Auf Existenz der Config-Files ueberpruefen
        config_is_present(PATH_LIST)

        # Initialisierung des SysCaraManager-Objekts zum Abrufen der Daten von der Syscara-API
        syscara_manager = SysCaraManager()

        # Einlesen der Config:
        config = pick(cfg_list,idx)
        BP_LOOP = config["loop"]

        print(config)

        # Kunden-Task Objekt init. und ausfuehren
        customer_task = Customer(syscara_manager, config)
        customer_task.call()

        # Fahrzeug-Task Objekt init. und ausfuehren
        vehicle_task = Vehicle(syscara_manager, config)
        vehicle_task.call()

        # Sale-Task. Objekt init. und ausfuehren
        sale_task = Sale(syscara_manager, config)
        sale_task.call()

        # Work-Task Objekt init. und ausfuehren
        work_task = Work(syscara_manager, config)
        work_task.call()

        # Naechsten Mandanten/ Store durchfuehren (wrap-around)
        idx = (idx + 1) % cfg_size
        os.environ["CONFIG_INDEX"] = str(idx)

        # sofern alle Mandanten durchlaufen und keine Loop, Programm beenden
        if not BP_LOOP and idx == 0:
            break





