"""
Work order synchronization task module.

This module handles the synchronization of work order data from the SysCara API
to the BueroPlus ERP system. It includes support for work orders, equipment,
sellers, and warranty data.
"""
import os
import re
import subprocess
import sys
from datetime import datetime
from typing import Any

import pandas as pd

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.convert_2_file import conv_data_to_lock_file, conv_data_to_csv, conv_data_to_csv_0_header, conv_csv_to_xlsx
from utils.erp_job_error import ERPJobExecutionError, ERPJobError
from utils.erp_job_spec import ERPJobSpec
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class WorkSync:
    """
    Orchestrates the work order data synchronization process.

    This class fetches work order data from SysCara API, processes it through
    the data pipeline, and imports it into the BueroPlus ERP system.

    Attributes:
        syscara_manager: Manager for SysCara API calls
        MANDANT: ERP tenant number
        SYNC_DATE: Specific date to sync from (overrides timestamps)
        STORE_ID: Store ID to filter work orders by
        IMPORT_ACTIVE: Whether to actually import to ERP
        SYNC_OFFSET: Time offset in minutes for sync timestamp
    """

    def __init__(self, syscara_manager, config):
        """
        Initialize the Work processor.

        Args:
            syscara_manager: Manager for SysCara API calls
            config: Configuration dictionary with sync settings
        """
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.STORE_ID = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.SYNC_OFFSET = config['sync_offset']


    def call(self):
        """
        Execute the work order synchronization process.

        This is the main entry point that coordinates:
        1. Work orders
        2. Work sellers
        3. Work equipment
        4. Work warranties
        """
        # Abrufen, Aufbereiten und Importieren der Work_Order Daten
        foundDataLen = self.get_work_orders()

        # sofern Work-Vorgaenge vorhanden, weitere Work-Prozesse starten
        if foundDataLen > 0 and isinstance(foundDataLen, int):
            # Abrufen, Aufbereiten und Importieren der Work-Verkaeufer Daten
            self.get_work_seller()

            # Abrufen, Aufbereiten und Importieren der Work Ausruestung Daten
            self.get_work_equipment()

            # Abrufen, Aufbereiten und Importieren der Work Garantie Daten
            self.get_work_warranty()


    def get_work_orders(self):
        """
        Fetch, process, and import work order data.

        Returns:
            int: Number of work orders processed, or 0 if none found
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Work-Order started successfully")

        # Zeitstempel einlesen
        work_order_ts = self.SYNC_DATE or self._read_ts(TS['work']) or ""

        # Work Order Daten von API abrufen
        short_work_order_ts = work_order_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolt
        work_order_data_list = self._fetch_data('get_work_order_data_by_date',
                                                [short_work_order_ts, self.STORE_ID])

        if work_order_data_list:
            print('Work-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work Auftraege verarbeiten und geblockte Vorgaenge zurueckgeben
            work_order_lock_data = self._process_pipeline(work_order_data_list, extract_data=True,
                                                          build_data=True, extend_data=True,
                                                          attributes_file_path=ATTR['work'],
                                                          operator_file_path=EXT['work'],
                                                          prev_timestamp=work_order_ts,
                                                          sync_offset=self.SYNC_OFFSET)

            if work_order_lock_data:
                # Aufbereitete Daten als Datei abspeichern fuer spaeteres Behandeln (Blockieren von Vorgaengen)
                conv_data_to_lock_file(work_order_lock_data, 'import', 'syscara_work_orders')

            # Anzahl an Work Vorgaengen holen
            work_order_count = self._get_work_order_len('Vorgang_Import_work')

            print(f'Es werden {work_order_count} WORK Vorgaenge importiert.')

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Work-Order import: {work_order_count}")

            # Zeitstempel updaten
            self._update_ts(TS['work'])

            # Abbrechen sofern Import deaktviert
            if not self.IMPORT_ACTIVE:
                return work_order_count

            # sofern Vorgaenge vorhanden:
            if work_order_count > 0:
                try:
                    # Work Vorgaenge mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='import', job_name='Import Syscura Werkstattauftraege',
                                         import_file='Vorgang_Import_work', bpl='_syscara_API_WORK_Vorgang_2_0.BPL',
                                         flags=['/NoLockError','/NoOKEMail'])
                except ERPJobError as e:
                    print(str(e))
                    # Optional: show extra details for debugging
                    if e.cmd:
                        print("CMD:", e.cmd)
                    if e.stdout:
                        print("STDOUT:", e.stdout)
                    if e.stderr:
                        print("STDERR:", e.stderr)

            return work_order_count
        else:
            print('Work-Order-Daten wurden nicht geliefert')

        return 0


    def get_work_seller(self):
        """
        Fetch and import work order seller/user data.

        Reads intermediate seller data file, processes it, and updates ERP.
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Work-Seller started successfully")

        print('Einlesen der Work-Verkaeufer Daten..')

        work_order_seller_file = os.path.join(BASE_DIR, '_work', 'syscara_work_orders_sellers_ID.csv')
        if os.path.isfile(work_order_seller_file):
            print('Work-Verkaeufer Daten wurden gefunden, starte Aufbereitung und Import...')

            # Einlesen der Work Verkaeufer Daten
            df = pd.read_csv(work_order_seller_file, sep=";", encoding="latin1")
            work_order_seller_data = df.to_dict(orient='records')

            # Work Verkaeufer Daten extrahieren
            filtered_order_sel_data = self._extract_work_seller_data(work_order_seller_data)

            # Verkaufer Daten aufbereiten fuer Import
            final_work_seller_data = self._process_pipeline(filtered_order_sel_data, extend_data=True,
                                                            operator_file_path=EXT['seller'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Work-Seller import: {len(final_work_seller_data)}")

            print(f'Es werden {len(final_work_seller_data)} WORK Verkaeufer Daten importiert.')

            # sofern welche bereit fuer Import, diese importieren
            if final_work_seller_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_work_seller_data, True, True, 'import',
                                       'syscara_order_sellers_work')

                # Abbrechen sofern Import deaktviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Work Verkaeufer Daten mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='writeData', job_name='Import Syscura WORK Verkaeufer',
                                         table_name='Vorgang', search_index='BelegNr',
                                         file_name='syscara_order_sellers_work.csv')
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
                print('Es sind keine WORK Verkaeufer Daten nach der Manipulation uebrig geblieben, welche importiert '
                      'werden sollen')
        else:
            print('Work Verkaeufer Daten wurden nicht gefunden')


    def get_work_equipment(self):
        """
        Fetch and import work order equipment/position data.

        Processes equipment and position data from work orders, including
        support for blocking work orders.
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Work-Equip started successfully")

        # Zeitstempel einlesen
        work_pos_ts = self.SYNC_DATE or self._read_ts(TS['work_equip']) or ""

        print('Starte Abruf von Work Ausruestung Daten...')

        # Work Vorgaenge von API abrufen
        short_work_pos_ts = work_pos_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolgt
        work_pos_data_list = self._fetch_data('get_work_order_data_by_date',
                                              [short_work_pos_ts, self.STORE_ID])

        if work_pos_data_list:
            print('Work Ausruestung Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work Vorgaenge nach Work Positionen verarbeiten
            final_work_pos_data = self._process_pipeline(work_pos_data_list, extract_data=True,
                                                         build_data=True, extend_data=True,
                                                         attributes_file_path=ATTR['work_equip'],
                                                         operator_file_path=EXT['work_equip'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Work-Equip import: {len(final_work_pos_data)}")

            print(f'Es werden {len(final_work_pos_data)} WORK Ausruestungs-Daten importiert.')

            # sofern welche vorhanden fuer Import, diese importieren
            if final_work_pos_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_work_pos_data, True, True, 'import',
                                       'Vorgang_Position_Import_work')

                # Zeitstempel updaten
                self._update_ts(TS['work_equip'])

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Work Positionen mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='posAddFile', job_name='Import Syscura Werkstattauftraege Positionen',
                                         import_file='Vorgang_Position_Import_work',
                                         flags=['/DeletePos','/NoSort','/NoLockError'])

                    # sofern Vorgaenge zum blocken vorhanden
                    work_lock_file_path = os.path.join(BASE_DIR, 'import', 'syscara_work_orders.lock')
                    if os.path.exists(work_lock_file_path):
                        file_content = open(work_lock_file_path, encoding='latin-1', errors='ignore').read()
                        if os.path.isfile(work_lock_file_path) and re.search(r'[A-Za-z]', file_content):
                            self._run_erp_export(job_type='writeData',
                                                 job_name='Import Syscura Werkstattauftraege Positionen (zum blockieren)',
                                                 table_name='Vorgang', search_index='BelegNr',
                                                 file_name='syscara_work_orders.lock')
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
                print('Es sind keine WORK Ausruestungs Daten nach der Manipulation uebrig geblieben, welche importiert'
                      'werden sollen')
        else:
            print('Work Ausruestung Daten wurden nicht geliefert')


    def get_work_warranty(self):
        """
        Fetch and import work order warranty data.

        This method:
        1. Fetches work orders and filters for warranty positions
        2. Fetches full work order data for each warranty order
        3. Processes and imports warranty data
        4. Imports warranty positions separately
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Work-Warr started successfully")

        # Zeitstempel einlesen
        work_warr_ts = self.SYNC_DATE or self._read_ts(TS['warr']) or ""

        print('Starte Abruf der Work Garantie Daten')

        # Work Vorgaenge von API abrufen
        short_work_warr_ts = work_warr_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolgt
        work_warr_data_list = self._fetch_data('get_work_order_data_by_date',
                                               [short_work_warr_ts, self.STORE_ID])

        if work_warr_data_list:
            print('Work Garantie Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work Vorgaenge zu Work Garantie Daten verarbeiten
            # Daten werden aufbereitet (Positionen mit Garantie werden gefetched),
            # Liste erstellen nur mit Garantie-Auftraegen
            final_work_warr_data = self._process_pipeline(work_warr_data_list, extract_data=True,
                                                          build_data=True, extend_data=True,
                                                          attributes_file_path=ATTR['pos'],
                                                          operator_file_path=EXT['pos'])

            if final_work_warr_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_work_warr_data, True, False, '_work',
                                       'syscara_work_orders_warranty_get_heads')

                # Garantie-Auftraege werden per API mit Auftragsnummer gezielt abgerufen
                work_order_list = []
                for order in final_work_warr_data:
                    order_data = self._fetch_data('get_work_order_data_by_id', [order['VPo.AuftrNr']])
                    if order_data:
                        work_order_list.append(order_data)

                # Garantie Auftraege checken ob Sie importiert werden duerfen
                final_work_warr_pos_data = self._process_pipeline(work_order_list, extract_data=True,
                                                                 build_data=True, extend_data=True,
                                                                 attributes_file_path=ATTR['pos_id'],
                                                                 operator_file_path=EXT['pos_id'])

                with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                    f.write(f"\n Work-Warr import: {len(final_work_warr_pos_data)}")

                print(f'Es werden {len(final_work_warr_pos_data)} WORK Garantie Daten importiert.')

                # sofern GarantieAuftraege fuer den Import vorhanden, diese importieren
                if final_work_warr_pos_data:
                    # In Datei abspeichern
                    self._conv_to_csv_file(final_work_warr_pos_data, False, True, 'import',
                                           'syscara_work_orders_warranty_head_import')

                    # Garantie Positionen fuer DEBUG ebenfalls auf temp. Datei auslagern
                    conv_csv_to_xlsx('import', 'syscara_work_orders_warranty_positions_import',
                                     'syscara_work_orders_warranty_positions_import')

                    # Zeitstempel updaten
                    self._update_ts(TS['warr'])

                    # Abbrechen sofern Import deaktviert
                    if not self.IMPORT_ACTIVE:
                        return

                    try:
                        # Work Garantie Vorgaenge mittels ERP nach B+ importieren
                        self._run_erp_export(job_type='import',
                                             job_name='Import Syscura Werkstattauftraege - Garantie Daten',
                                             bpl='_syscara_API_WORK_Vorgang_2_0.BPL',
                                             import_file='syscara_work_orders_warranty_head_import',
                                             flags=['/NoLockError','/NoOKEMail'])


                        # Work Garantie Positionen importieren sofern vorhanden
                        csv_pos_path = os.path.join(BASE_DIR,'import',
                                                    'syscara_work_orders_warranty_positions_import.csv')
                        if os.path.isfile(csv_pos_path):
                            self._run_erp_export(job_type='posAddFile',
                                                 job_name='Import Syscura Werkstattauftraege - Garantie Positionen',
                                                 import_file='syscara_work_orders_warranty_positions_import',
                                                 flags=['/DeletePos','/NoSort','/NoLockError'])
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
                print('Es sind keine WORK Garantie Daten nach der Manipulation uebrig geblieben, welche importiert '
                      'werden sollen')
        else:
            print('Work Garantie Daten wurden nicht geliefert')


    def _extract_work_seller_data(self, data):
        """
        Extract unique seller data from work order records.

        Args:
            data: List of work order dictionaries with seller information

        Returns:
            list: Unique seller data records with document number and initials
        """
        filtered_order_seller_data = []
        # ueber Verkaeufer Daten iterieren
        for entry in data:
            # sofern Verkaeufer noch nicht in Array vorhanden, neuen Tupel erstellen
            if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_seller_data):
                seller_dict = {'BelegNr': entry['Vog.BelegNr']}
                # API-Call auf Verkaeufer machen um Daten zu erhalten
                seller_data = self.syscara_manager.get_seller_data_by_id(entry['User_Id'])
                # sofer Daten vorhanen, diese einlesen und in Array abspeichern
                if seller_data:
                    for value in seller_data.values():
                        seller_dict['Verk'] = value['initials']
                    filtered_order_seller_data.append(seller_dict)

        return filtered_order_seller_data


    def _get_work_order_len(self, file_name: str):
        """
        Count the number of work orders in the import file.

        Args:
            file_name: Name of the CSV file (without extension or path)

        Returns:
            int: Number of work orders found
        """
        # Anzahl an WORK Vorgaengen ausgeben
        work_order_path = os.path.join(BASE_DIR, 'import', file_name + '.csv')
        work_order_count = 0
        if os.path.exists(work_order_path):
            df = pd.read_csv(work_order_path, encoding='latin-1', sep=';', header=None)
            work_order_count = len(df)
            # Daten in Datei auslagern fuer manuelles Ueberpruefen
            conv_csv_to_xlsx('import', file_name + '_view',file_name)

        return work_order_count

    def _run_erp_export(self, job_type: str, job_name: str, **payload) -> tuple[int | Any, str, str]:
        """
        Execute an ERP-Admin batch script for importing data.

        Args:
            job_type: Type of ERP job (e.g., 'import', 'posAddFile', 'writeData')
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
    def _conv_to_csv_file(data: list[dict[str, Any]], header: bool, debug: bool, dest_dir: str,file_name: str) -> None:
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
            conv_csv_to_xlsx(src_dir=dest_dir, input_filename=file_name + '_view', output_filename=file_name)


    def _fetch_data(self, method_name: str, args: list[str | Any]):
        """
        Fetch data from SysCara API using the specified manager method.

        Args:
            method_name: Name of the method to call on syscara_manager
            args: Arguments to pass to the method

        Returns:
            The result of the API call
        """
        return getattr(self.syscara_manager, method_name)(*args)


    def _process_pipeline(self, data, extract_data=None, build_data=None, extend_data=None,
                          attributes_file_path=None, operator_file_path=None, prev_timestamp=None, sync_offset=None):
        """
        Process data through the extraction, building, and extension pipeline.

        Args:
            data: Raw data to process
            extract_data: Whether to extract attributes
            build_data: Whether to build core data structure
            extend_data: Whether to apply data transformations
            attributes_file_path: Path to attributes configuration
            operator_file_path: Path to extend data configuration
            prev_timestamp: Previous sync timestamp for filtering
            sync_offset: Time offset in minutes for sync

        Returns:
            list: Processed data ready for import
        """
        # Relevante Attribute extrahieren
        if extract_data:
            data = ExtractAttributes(attributes_file_path).extract_attributes(data)
        # Datenstruktur bilden
        if build_data:
            data = BuildCoreData(data, attributes_file_path).processed_data
        # Daten manipulieren
        if extend_data:
                data = ExtendData(data, operator_file_path, self.MANDANT, prev_timestamp=prev_timestamp,
                              sync_offset=sync_offset).processed_data

        return data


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
