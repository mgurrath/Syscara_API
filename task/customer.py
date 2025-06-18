from datetime import datetime
import os
import sys
import json
import subprocess
import time

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.config import load_config
from utils.convert_2_file import conv_data_to_csv_0_header, conv_csv_to_xlsx
from utils.helper import is_timestamp_file_present
from utils.paths import TS, ATTR, EXT, BASE_DIR


cfg = load_config()

MANDANT = cfg['mandant']
SYNC_DATE = cfg['sync_date']

class Customer:
    def __init__(self, syscara_manager):
        self.syscara_manager = syscara_manager


    def call(self):

        start = time.perf_counter()

        # Abrufen, Aufbereiten und Importieren der Kunden Daten
        self.get_customer()

        end = time.perf_counter()

        elapsed = end - start  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"Customer took: {minutes} minute(s) and {seconds:.3f} second(s)")


    def get_customer(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Kundendaten
        # ----------------------------------------------------------------------------------------------------------------

        # Customer-Timestamp einlesen und ueberschreiben
        try:

            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['cust']):
                prev_customer_timestamp = ''
            else:
                with open(TS['cust'], 'r') as timestamp_file:
                    prev_customer_timestamp = timestamp_file.read().strip()

            with open(TS['cust'], "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Kunden Daten...')

        # Erhalten der Kundendaten basierend auf dem angegebenen Datum
        if not SYNC_DATE:
            cust_data_list = self.syscara_manager.get_customer_data_from_orders(prev_customer_timestamp)
            print(f'Anzahl an Kundendaten nach dem Abruf: {len(cust_data_list)}')
        else:
            cust_data_list = self.syscara_manager.get_customer_data_from_orders(SYNC_DATE)

        # Wenn Daten vorhanden, dann fortfahren
        if cust_data_list:

            print('Kunden Daten wurden gefunden, starte Aufbereitung und Import...')

            # ExtractAttributes-Objekt auf Kundendaten init.
            extractor = ExtractAttributes(ATTR['cust'])

            # Relevante Kundendaten filtern
            extr_cust_data = extractor.extract_attributes(cust_data_list)

            # ----------------------------------------------------------------------------------------------------------------
            # Aufbereiten der Kundendaten
            # ----------------------------------------------------------------------------------------------------------------

            # Buildcore-Objekt auf Kundendaten init.
            BuildCoreData_instance = BuildCoreData(extr_cust_data, ATTR['cust'])

            # Erste Anpassung und Konkatenierung der Kundendaten
            proc_cust_data = BuildCoreData_instance.processed_data

            # Ext_Data-Objekt auf Kundendaten init.
            extended_data_instance = ExtendData(proc_cust_data, EXT['cust'])

            # Aufbereitete Kundendaten zurueckgeben
            final_cust_data = extended_data_instance.data

            print(f'Anzahl an Kundendaten nach der Aufbereitung: {len(final_cust_data)}')

            # sofern Kundendaten vorhanden, diese importieren
            if final_cust_data:

                # Abspeichern der Kunden-Daten in CSV
                conv_data_to_csv_0_header(final_cust_data, 'import', 'syscara_customers_data_import')

                # Abspeichern der Daten in XLSX
                conv_csv_to_xlsx('import', 'syscara_customers_data_import',
                                 'syscara_customers_data_import')

                if os.path.isfile(os.path.join(BASE_DIR, 'import', 'syscara_customers_data_import.csv')):
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'import.bat'), BASE_DIR, MANDANT,
                                                'syscara_customers_data_import', '_syscara_Adressen.BPL',
                                                'Import Syscara Adressen',
                                                '/NoFileNotExistError', '/NoLockError', ''], shell=True,
                                               stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()
        else:
            print('Kunden Daten wurden nicht geliefert.')
