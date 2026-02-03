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
                self._conv_to_csv_file(final_cust_data, False, True, 'import',
                                       'syscara_customers_data_import')

                print(f'Es werden {len(final_cust_data)} Kundendaten importiert.')

                with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                    f.write(f"\n Customer import: {len(final_cust_data)}")

                # Zeitstempel updaten
                self._update_ts(TS['cust'])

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
                        self._run_erp_export(job_type='import', job_name=job_name,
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

    def _run_erp_export(self, job_type: str, job_name: str, **payload) -> tuple[int | Any, str, str]:
        """
        Execute an ERP-Admin batch script for importing data.

        Args:
            job_type: Type of ERP job (e.g., 'import')
            job_name: Display name for the job
            **payload: Additional parameters for the ERP job

        Returns:
            tuple: (returncode, stdout, stderr)

        Raises:
            ERPJobExecutionError: If the ERP job fails to start or execute
        """

        payload.setdefault("job_name", job_name)

        cmd = ERPJobSpec(job_type=job_type, mandant=self.MANDANT, payload=payload).build_cmd_args()

        try:
            p = subprocess.Popen(
                cmd,
                shell=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="latin1",
            )
            out, err = p.communicate()
        except Exception as e:
            raise ERPJobExecutionError(
                message="Failed to start ERP import job",
                job_name=job_name,
                cmd=cmd,
            ) from e

        if p.returncode != 0:
            raise ERPJobExecutionError(
                message="ERP import job failed",
                job_name=job_name,
                cmd=cmd,
                returncode=p.returncode,
                stdout=out,
                stderr=err,
            )

        return p.returncode, out, err

    @staticmethod
    def _conv_to_csv_file(data: list[dict[str, Any]], header: bool, debug: bool, dest_dir: str, file_name: str) -> None:
        """
        Convert data to CSV file format.

        Args:
            data: List of dictionaries to convert
            header: Whether to include header row in CSV
            debug: Whether to create debug files (XLSX view)
            dest_dir: Destination directory name
            file_name: Output filename without extension
        """
        # Abspeichern der Daten in CSV
        if not header:
            conv_data_to_csv_0_header(data, dest_dir, file_name)
        else:
            conv_data_to_csv(data, dest_dir, file_name)

        if debug:
            # Auslagern der Daten fuer Debug
            conv_data_to_csv(data, dest_dir, file_name + '_view')
            # Abspeichern der Daten in XLSX
            conv_csv_to_xlsx(dest_dir, file_name + '_view', file_name)

    def _proccess_data(self, data, attributes_file_path, operator_file_path) -> list[dict[str, Any]]:
        """
        Process data through the extraction, building, and extension pipeline.

        Args:
            data: Raw data from SysCara API
            attributes_file_path: Path to attributes configuration
            operator_file_path: Path to extend data configuration

        Returns:
            list: Processed data ready for import
        """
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
        """
        Read timestamp from file.

        Args:
            ts_path: Path to the timestamp file

        Returns:
            str or None: Timestamp string, or None if file doesn't exist

        Exits:
            If an error occurs reading the file
        """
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
        """
        Update timestamp file with current datetime.

        Only updates if SYNC_DATE is not set (manual sync mode).

        Args:
            ts_path: Path to the timestamp file to update
        """
        now = datetime.now()
        with open(ts_path, "w") as timestamp_file:
            timestamp_file.write(str(now))