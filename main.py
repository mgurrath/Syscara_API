import json
import os.path
import re
import shutil
import subprocess
import sys
import glob
import time
from datetime import datetime

from task.customer import Customer
from task.sale import Sale
from task.vehicle import Vehicle
from task.work import Work
from utils.paths import TS, ATTR, EXT, CONST_PATH, PATH_LIST, CONFIG_PATH

from utils.config import config_is_present, load_config
from manager.syscara_manager import SysCaraManager
from data_processing.extract_attributes import ExtractAttributes


cfg = load_config()

BP_LOOP = cfg['loop']

isLoop = True

if __name__ == "__main__":
    while isLoop:
        # auf Loop ueberpruefen
        if not BP_LOOP:
            isLoop = False

        #Auf Existenz der Config-Files ueberpruefen
        config_is_present(PATH_LIST)

        # Initialisierung des SysCaraManager-Objekts zum Abrufen der Daten von der Syscara-API
        syscara_manager = SysCaraManager()

        # Kunden-Task Objekt init. und ausfuehren
        customer_task = Customer(syscara_manager)
        customer_task.call()

        # Fahrzeug-Task Objekt init. und ausfuehren
        vehicle_task = Vehicle(syscara_manager)
        vehicle_task.call()

        # Sale-Task. Objekt init. und ausfuehren
        sale_task = Sale(syscara_manager)
        sale_task.call()

        # Work-Task Objekt init. und ausfuehren
        work_task = Work(syscara_manager)
        work_task.call()




