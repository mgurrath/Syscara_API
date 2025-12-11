from datetime import datetime
import os
import sys
import subprocess
import time

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.convert_2_file import conv_data_to_csv_0_header, conv_csv_to_xlsx, conv_data_to_csv
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class Customer:
    def __init__(self, syscara_manager, config):
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.SYNC_OFFSET = config['sync_offset']
        self.STORE_ID = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.FULL_ADDRESS_SYNC = config['full_address_sync']

    def call(self):

        # Abrufen, Aufbereiten und Importieren der Kunden Daten
        self.get_customer()

    def get_customer(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Kundendaten
        # ----------------------------------------------------------------------------------------------------------------
        try:
            now = datetime.now()
            if not is_ts_present(TS['cust']):
                prev_customer_timestamp = ''
            else:
                with open(TS['cust'], 'r') as timestamp_file:
                    prev_customer_timestamp = timestamp_file.read().strip()
            with open(TS['cust'], "w") as timestamp_file:
                timestamp_file.write(str(now))
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Kunden Daten...')

        if not self.SYNC_DATE:
            if self.FULL_ADDRESS_SYNC:
                cust_data_list = self.syscara_manager.get_customer_data_from_orders(prev_customer_timestamp, '',
                                                                                    self.SYNC_OFFSET)
            else:
                cust_data_list = self.syscara_manager.get_customer_data_from_orders(prev_customer_timestamp, self.STORE_ID,
                                                                                self.SYNC_OFFSET)
        else:
            if self.FULL_ADDRESS_SYNC:
                cust_data_list = self.syscara_manager.get_customer_data_from_orders(self.SYNC_DATE, '',
                                                                                    self.SYNC_OFFSET)
            else:
                cust_data_list = self.syscara_manager.get_customer_data_from_orders(self.SYNC_DATE, self.STORE_ID,
                                                                                    self.SYNC_OFFSET)


        if cust_data_list:
            print('Kunden Daten wurden gefunden, starte Aufbereitung und Import...')

            extractor = ExtractAttributes(ATTR['cust'])
            extr_cust_data = extractor.extract_attributes(cust_data_list)

            BuildCoreData_instance = BuildCoreData(extr_cust_data, ATTR['cust'])
            proc_cust_data = BuildCoreData_instance.processed_data

            extended_data_instance = ExtendData(proc_cust_data, EXT['cust'], self.MANDANT)
            final_cust_data = extended_data_instance.data

            print(f'Es werden {len(final_cust_data)} Kundendaten importiert.')

            if final_cust_data:
                # Abspeichern der Kunden-Daten in CSV
                conv_data_to_csv_0_header(final_cust_data, 'import', 'syscara_customers_data_import')

                # Auslagern der Daten fuer Einsicht
                conv_data_to_csv(final_cust_data, 'import', 'syscara_customers_data_import_view')
                # Abspeichern der Daten in XLSX
                conv_csv_to_xlsx('import', 'syscara_customers_data_import_view',
                                 'syscara_customers_data_import')

                # Flag ueberpruefen, ob Import durchgefuehrt werden soll
                if not self.IMPORT_ACTIVE:
                    return

                csv_path = os.path.join(BASE_DIR, 'import', 'syscara_customers_data_import.csv')
                if os.path.isfile(csv_path):
                    process = subprocess.Popen(
                        [
                            ERP['import'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'syscara_customers_data_import',
                            '_syscara_Adressen_api_2_0.BPL',
                            'Import Syscara Adressen',
                            '/NoFileNotExistError',
                            '/NoLockError',
                            '',
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()

                    process = subprocess.Popen(
                        [
                            ERP['import'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'syscara_customers_data_import',
                            '_syscara_Adressen_api_2_0_NEU.BPL',
                            'Import Syscara Adressen',
                            '/NoFileNotExistError',
                            '/NoLockError',
                            '',
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()
            else:
                print('Es sind keine Kundendaten nach der Manipulation uebrig geblieben, welche importiert werden '
                      'sollen')
        else:
            print('Kunden Daten wurden nicht geliefert.')
