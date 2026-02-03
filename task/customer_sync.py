"""
Customer synchronization task module.

This module handles the synchronization of customer data from the SysCara API
to the BueroPlus ERP system. It fetches customer data, processes it through
the data pipeline, and imports it via ERP-Admin batch scripts.
"""
import os
from datetime import datetime
import sys
import subprocess
from typing import Any

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from task.sync_helper import conv_to_csv_file, update_ts, run_erp_export, read_ts, fetch_data, process_pipeline
from utils.erp_job_error import ERPJobExecutionError, ERPJobError
from utils.convert_2_file import conv_data_to_csv_0_header, conv_csv_to_xlsx, conv_data_to_csv
from utils.erp_job_spec import ERPJobSpec
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, EXEC_DIR


class CustomerSync:
    """
    Orchestrates the customer data synchronization process.

    This class fetches customer data from SysCara API, processes it through
    the data pipeline (extract attributes, build core data, extend data),
    and imports it into the BueroPlus ERP system.

    Attributes:
        syscara_manager: Manager for SysCara API calls
        MANDANT: ERP tenant number
        SYNC_DATE: Specific date to sync from (overrides timestamps)
        SYNC_OFFSET: Time offset in minutes for sync timestamp
        STORE_ID: Store ID to filter customers by
        IMPORT_ACTIVE: Whether to actually import to ERP
        FULL_ADDRESS_SYNC: Whether to sync all addresses regardless of store
    """

    def __init__(self, syscara_manager, config):
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.SYNC_OFFSET = config['sync_offset']
        self.STORE_ID = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.FULL_ADDRESS_SYNC = config['full_address_sync']
        self.count = 0

    def call(self):
        """
        Execute the customer synchronization process.

        This is the main entry point for the customer sync task.
        """
        # Abrufen, Aufbereiten und Importieren der Kunden Daten
        self.get_customer()

    def get_customer(self):
        """
        Fetch, process, and import customer data.

        This method:
        1. Reads the timestamp for last sync
        2. Fetches customer data from SysCara API
        3. Processes data through the pipeline
        4. Saves to CSV file
        5. Updates timestamp
        6. Imports to ERP if IMPORT_ACTIVE is true
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Customer started successfully")

        # Zeitstempel einlesen, (SYNC_DATE) wird priorisiert
        customer_ts = self.SYNC_DATE or read_ts(TS['cust']) or ""

        print('Starte Abruf von Kunden Daten...')

        # Adress-Daten von API abrufen
        if self.FULL_ADDRESS_SYNC:
            cust_data_list = fetch_data(self.syscara_manager, 'get_customer_data_from_orders',
                                        [customer_ts, '', self.SYNC_OFFSET])
        else:
            cust_data_list = fetch_data(self.syscara_manager, 'get_customer_data_from_orders',
                                        [customer_ts, self.STORE_ID, self.SYNC_OFFSET])

        if cust_data_list:
            print('Kunden Daten wurden gefunden, starte Aufbereitung und Import...')

            # Adress-Daten verarbeiten
            final_cust_data = process_pipeline(mandant=self.MANDANT, data=cust_data_list, extract_data=True,
                                               build_data=True, extend_data=True, attributes_file_path=ATTR['cust'],
                                               operator_file_path=EXT['cust'])

            if final_cust_data:
                # In Datei abspeichen
                conv_to_csv_file(final_cust_data, False, True, 'import',
                                       'syscara_customers_data_import')

                print(f'Es werden {len(final_cust_data)} Kundendaten importiert.')

                # Anzahl an Kunden speichern
                self.count = len(final_cust_data)

                with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                    f.write(f"\n Customer import: {len(final_cust_data)}")

                # Zeitstempel updaten
                update_ts(TS['cust'])

                # Flag ueberpruefen, ob Import durchgefuehrt werden soll
                if not self.IMPORT_ACTIVE:
                    return

                jobs = [
                    ('_syscara_Adressen_api_2_0.BPL', 'Import Syscara Adressen (bereits vorhanden)'),
                    ('_syscara_Adressen_api_2_0_NEU.BPL', 'Import Syscara Adressen (nur neue)')
                ]

                # Adressen mittels ERPAdmin nach B+ importieren
                for bpl_name, job_name in jobs:
                    try:
                        run_erp_export(mandant=self.MANDANT,job_type='import', job_name=job_name,
                                             import_file='syscara_customers_data_import', bpl=bpl_name,
                                             flags=['/NoFileNotExistError', '/NoLockError'])
                    except ERPJobError as e:
                        print(str(e))
                        # Optional: show extra details for debugging
                        if e.cmd:
                            print("CMD:", e.cmd)
                        if e.stdout:
                            print("STDOUT:", e.stdout)
                        if e.stderr:
                            print("STDERR:", e.stderr)
            else:
                print('Es sind keine Kundendaten nach der Manipulation uebrig geblieben, welche importiert werden '
                      'sollen')
        else:
            print('Kunden Daten wurden nicht geliefert.')


