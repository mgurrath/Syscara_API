from datetime import datetime
import os
import sys
import subprocess
import time
from typing import Sequence, Any

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.convert_2_file import conv_data_to_csv_0_header, conv_csv_to_xlsx, conv_data_to_csv
from utils.erp_job_spec import ERPJobSpec
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class CustomerSync:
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
        # Zeitstempel einlesen, (SYNC_DATE) wird priorisiert
        customer_ts = self.SYNC_DATE or self._read_ts(TS['cust']) or ""

        print('Starte Abruf von Kunden Daten...')

        # API fuer Adress-Daten
        cust_data_list = self._fetch_customer_data(customer_ts)

        if cust_data_list:
            print('Kunden Daten wurden gefunden, starte Aufbereitung und Import...')

            # Adress-Daten verarbeiten
            final_cust_data = self._proccess_data(cust_data_list, ATTR['cust'], EXT['cust'])

            if final_cust_data:
                # In Datei abspeichen
                self._conv_to_csv_file(final_cust_data, True, 'syscara_customers_data_import')

                print(f'Es werden {len(final_cust_data)} Kundendaten importiert.')

                # Flag ueberpruefen, ob Import durchgefuehrt werden soll
                if not self.IMPORT_ACTIVE:
                    return

                jobs = [
                    ('_syscara_Adressen_api_2_0.BPL', 'Import Syscara Adressen (bereits vorhanden)'),
                    ('_syscara_Adressen_api_2_0_NEU.BPL', 'Import Syscara Adressen (nur neue)')
                ]

                # Adressen mittels ERPAdmin nach B+ importieren
                for bpl_name, job_title in jobs:
                    self._run_erp_export(import_file='syscara_customers_data_import', bpl=bpl_name, job_name=job_title)
            else:
                print('Es sind keine Kundendaten nach der Manipulation uebrig geblieben, welche importiert werden '
                      'sollen')
        else:
            print('Kunden Daten wurden nicht geliefert.')

        # Zeitstempel updaten
        self._update_ts(TS['cust'])


    def _run_erp_export(self, import_file: str, bpl: str, job_name: str, ) -> None:
        cmd = ERPJobSpec(erp_job='import', mandant=self.MANDANT, import_file=import_file, bpl=bpl, job_name=job_name,
                         flag1='/NoFileNotExistError', flag2='/NoLockError').cmd


        cmd = [
            ERP['import'],
            BASE_DIR,
            EXEC_DIR,
            self.MANDANT,
            import_file,
            bpl,
            job_name,
            '/NoFileNotExistError',
            '/NoLockError',
            '',
        ]

        process = subprocess.Popen(
            cmd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="latin1",
        )

        out, err = process.communicate()

        if process.returncode != 0:
            print(f"ERP Import fehlgeschlagen (BPL={bpl}) ReturnCode={process.returncode}")
            if out:
                print(out)
            if err:
                print(err)


    @staticmethod
    def _conv_to_csv_file(data: list[dict[str, Any]], debug: bool, file_name: str) -> None:
        # Abspeichern der Daten in CSV
        conv_data_to_csv_0_header(data, 'import', file_name)

        if debug:
            # Auslagern der Daten fuer Debug
            conv_data_to_csv(data, 'import', file_name + '_view')
            # Abspeichern der Daten in XLSX
            conv_csv_to_xlsx('import', file_name + '_view', file_name)


    def _proccess_data(self, data, attributes_file_path, operator_file_path)-> list[dict[str, Any]]:
        # Relevante Attribute extrahieren
        extr_cust_data = ExtractAttributes(attributes_file_path).extract_attributes(data)
        # Datenstruktur bilden
        proc_cust_data = BuildCoreData(extr_cust_data, attributes_file_path).processed_data
        # Daten manipulieren
        proc_cust_data =  ExtendData(proc_cust_data, operator_file_path, self.MANDANT).processed_data

        return proc_cust_data

    def _fetch_customer_data(self, customer_ts: str) -> list[dict[str, Any]]:
        if self.FULL_ADDRESS_SYNC:
            return self.syscara_manager.get_customer_data_from_orders(customer_ts, '', self.SYNC_OFFSET)
        else:
            return self.syscara_manager.get_customer_data_from_orders(customer_ts, self.STORE_ID, self.SYNC_OFFSET)


    @staticmethod
    def _read_ts(ts_path: str) -> str | None:
        try:
            if is_ts_present(ts_path):
                with open(ts_path, 'r') as timestamp_file:
                    return timestamp_file.read().strip()
            else:
                return None
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit(1)


    @staticmethod
    def _update_ts(ts_path: str) -> None:
        now = datetime.now()
        with open(ts_path, "w") as timestamp_file:
            timestamp_file.write(str(now))