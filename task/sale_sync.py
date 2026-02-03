"""
Sale order synchronization task module.

This module handles the synchronization of sale order data from the SysCara API
to the BueroPlus ERP system. It includes support for sale orders, equipment,
sellers, selectors, and discounts.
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
from utils.convert_2_file import conv_data_to_csv, conv_data_to_csv_0_header, conv_csv_to_xlsx
from utils.erp_job_error import ERPJobExecutionError, ERPJobError
from utils.erp_job_spec import ERPJobSpec
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class SaleSync:
    """
    Orchestrates the sale order data synchronization process.

    This class fetches sale order data from SysCara API, processes it through
    the data pipeline, and imports it into the BueroPlus ERP system.

    Attributes:
        syscara_manager: Manager for SysCara API calls
        MANDANT: ERP tenant number
        SYNC_DATE: Specific date to sync from (overrides timestamps)
        SYNC_OFFSET: Time offset in minutes for sync timestamp
        STORE_ID: Store ID to filter sales by
        IMPORT_ACTIVE: Whether to actually import to ERP
        SALE_POS_IMPORT: Whether to import sale position details
    """

    def __init__(self, syscara_manager, config):
        """
        Initialize the SaleSync processor.

        Args:
            syscara_manager: Manager for SysCara API calls
            config: Configuration dictionary with sync settings
        """
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.SYNC_OFFSET = config['sync_offset']
        self.STORE_ID = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.SALE_POS_IMPORT = config['sale_pos_import']

    def call(self):
        """
        Execute the sale order synchronization process.

        This is the main entry point that coordinates:
        1. Sale orders
        2. Sale equipment (if SALE_POS_IMPORT is enabled)
        3. Sale sellers
        4. Sale selectors
        5. Sale discounts
        """
        # Abrufen, Aufbereiten und Importieren der Sale-Order Daten
        foundDataLen = self.get_sale_orders()

        # sofern nach Aufbereitung noch Vorgaene vorhanden, diese importieren
        if foundDataLen > 0 and isinstance(foundDataLen, int):
            if self.SALE_POS_IMPORT:
                self.get_sale_equipment()

            # Abrufen, Aufbereiten und Importieren der Sale-Verkaeufer Daten
            self.get_sale_seller()

            # Abrufen, Aufbereiten und Importieren der Sale-Selektionen Daten
            self.get_sale_selectors()

            # Abrufen, Aufbereiten und Importieren der Sale-Rabatt Daten
            self.get_sale_disc()
        else:
            print(f'Es wurden keine Sale Vorgaenge gefunden, welche behandelt werden muessen, '
                  f'daher SALE-Block ueberspringen')

    def get_sale_orders(self):
        """
        Fetch, process, and import sale order data.

        Returns:
            int: Number of sale orders processed, or 0 if none found
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Sale-Order started successfully")

        # Zeitstempel einlesen, (SYNC_DATE) wird priorisiert
        sale_order_ts = self.SYNC_DATE or self._read_ts(TS['sale']) or ""

        print('Starte Abruf von Sale-Order-Daten...')

        # API-Abruf von Sale Vorgaengen
        short_sale_order_ts = sale_order_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolgt
        sale_order_data_list = self._fetch_data('get_sale_order_data_by_date', [short_sale_order_ts,
                                                                                self.STORE_ID])

        if sale_order_data_list:
            print('Sale-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Sale Vorgaenge verarbeiten
            final_sale_data = self._process_pipeline(sale_order_data_list, extract_data=True, build_data=True,
                                                     extend_data=True, attributes_file_path=ATTR['sale'],
                                                     operator_file_path=EXT['sale'], prev_timestamp=sale_order_ts,
                                                     sync_offset=self.SYNC_OFFSET)

            print(f'Es werden {len(final_sale_data)} SALE Vorgaenge importiert.')

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Order import: {len(final_sale_data)}")

            if final_sale_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_sale_data, False, True, 'import',
                                       'Vorgang_Import_sale')

                # Zeitstempel updaten
                self._update_ts(TS['sale'])

                # Abbrechen sofer Import deaktiviert.
                if not self.IMPORT_ACTIVE:
                    return len(final_sale_data)

                try:
                    # Sale Vorgaenge mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='import', job_name='Import von Sale Vorgaengn',
                                         import_file='Vorgang_Import_sale', bpl='_syscara_API_Vorgang_2_0.BPL',
                                         flags=['/NoOKEMail'])

                    # Sale Vorgang Positionen importieren mittels PosAddFile
                    self._build_pos_add_file_from_sale_import('Vorgang_Import_sale_view',
                                                       'Vorgang_Import_sale')

                    # Sale Positionen mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='posAddFile',
                                         job_name='Import Syscara Fahrzeug Auftragsbestaetigungen (1)',
                                         import_file='Vorgang_Import_sale',
                                         flags=['/DeletePos', '/NoSort','/NoLockError',])
                except ERPJobError as e:
                    print(str(e))
                    # Optional: show extra details for debugging
                    if e.cmd:
                        print("CMD:", e.cmd)
                    if e.stdout:
                        print("STDOUT:", e.stdout)
                    if e.stderr:
                        print("STDERR:", e.stderr)

            return len(final_sale_data)

        else:
            print('Sale-Order Daten wurden nicht geliefert.')

        return 0


    def get_sale_equipment(self):
        """
        Fetch and import sale equipment/position data.

        Reads intermediate position data file, processes it, and imports to ERP.
        """
        print('Einlesen von Sale Positionen ...')

        sale_equip_file = os.path.join(BASE_DIR, '_work', 'syscara_sale_order_positions.csv')
        if os.path.isfile(sale_equip_file):
            print('Sale Positionen gefunden')

            # Position-Daten einlesen
            df = pd.read_csv(sale_equip_file, sep=';', encoding='latin1')
            sale_order_data = df.to_dict(orient='records')
            sale_position_data = self._build_sale_position_data(sale_order_data)

            # Sale Positionenen verarbeiten
            final_sale_position_data = self._process_pipeline(sale_position_data, extend_data=True,
                                                              operator_file_path=EXT['sale_equip'])

            print(f'Es werden {len(final_sale_position_data)} SALE Positionen importiert')

            if final_sale_position_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_sale_position_data, True, True, 'import',
                                       'Vorgang_Position_Import_sale')

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Sale Positionen mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='posAddFile',
                                         job_name='Import Syscura Fahrzeug Auftragsbestaetigungen (2)',
                                         import_file="Vorgang_Position_Import_sale",
                                         flags=['/NoSort','/NoLockError'])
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
            print('Es wurden keine Sale Positionen gefunden.')


    def get_sale_seller(self):
        """
        Fetch and import sale seller/user data.

        Reads intermediate seller data file, processes it, and updates ERP.
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Sale seller started successfully")

        print('Einlesen von Sale Verkaeufer Daten...')

        sale_seller_id_file = os.path.join(BASE_DIR, '_work', 'syscara_orders_sellers_ID.csv')
        if os.path.isfile(sale_seller_id_file):
            print('Sale Verkaeufer Daten wurden gefunden.')

            df = pd.read_csv(sale_seller_id_file, sep=";", encoding="latin1")
            sale_order_sel_data = df.to_dict(orient='records')

            # Sale Verkaeufer Daten extrahieren
            filtered_order_sel_data = self._extract_sale_seller_data(sale_order_sel_data)

            # Sale Verkaeufer Daten verarbeiten
            final_sale_sel_data = self._process_pipeline(filtered_order_sel_data, extend_data=True,
                                                         operator_file_path=EXT['seller'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Seller import: {len(final_sale_sel_data)}")

            print(f'Es werden {len(final_sale_sel_data)} SALE Verkaeufer Daten importiert.')

            if final_sale_sel_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_sale_sel_data, True, True,
                                       'import', 'syscara_order_sellers_sale')

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Sale Verkaeufer mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='writeData', job_name='Import Syscara Vorgaenge Selektionen',
                                         table_name='Vorgang', search_index='BelegNr',
                                         file_name='syscara_order_sellers_sale.csv')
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
                print('Es sind keine SALE Verkaeufer Daten nach der Manipulation uebrig geblieben, welche importieren'
                      ' werden sollen')
        else:
            print('Sale Verkaeufer Daten wurden nicht geliefert.')


    def get_sale_selectors(self):
        """
        Fetch and import sale selector data.

        Selectors are used to categorize/filter sale orders in the ERP system.
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Sale Selections started successfully")

        # Zeitstempel einlesen
        sale_sel_ts = self.SYNC_DATE or self._read_ts(TS['sel']) or ""

        print('Starte Abruf von Sale Selektoren Daten...')

        # Sale Vorgaenge von API abrufen
        short_sale_sel_ts = sale_sel_ts.split(' ')[0] # Da API-Abruf nur mit Date: YYYY-MM-DD erfolgt
        sale_data_list = self._fetch_data('get_sale_order_data_by_date',
                                          [short_sale_sel_ts, self.STORE_ID])

        if sale_data_list:
            print('Sale Selektoren Daten wurden gefunden, starte Aufbereitung und Import...')

            # Vorgaenge in Selektionen verarbeiten
            final_sale_sel_data = self._process_pipeline(sale_data_list, extract_data=True, build_data=True,
                                                         extend_data=True, attributes_file_path=ATTR['sel'],
                                                         operator_file_path=EXT['sel'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Selections import: {len(final_sale_sel_data)}")

            print(f'Es werden {len(final_sale_sel_data)} SALE Selektionen importiert.')

            if final_sale_sel_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_sale_sel_data, True, True, 'import',
                                       'syscara_orders_sel')

                # Zeitstempel aktualisieren
                self._update_ts(TS['sel'])

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    self._run_erp_export(job_type='writeData', job_name='Import Syscara Vorgang Selektionen',
                                         table_name='Vorgang', search_index='BelegNr',
                                         file_name='syscara_orders_sel.csv')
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
                print('Es sind keine SALE Selektionen nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Sale Selekt. Daten wurden nicht geliefert.')


    def get_sale_disc(self):
        """
        Fetch and import sale discount data.

        Processes discount information associated with sale orders.
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Sale-Discount started successfully")

        # Zeitstempel einlesen
        sale_disc_ts = self.SYNC_DATE or self._read_ts(TS['disc']) or ""

        print('Starte Abruf von Sale Rabatt-Daten...')

        # Sale Vorgaenge von API abrufen
        short_sale_disc_ts = sale_disc_ts.split(' ')[0] # Da API-Abruf nur mit Date: YYYY-MM-DD erfolgt
        sale_disc_data_list = self._fetch_data('get_sale_order_data_by_date',
                                               [short_sale_disc_ts, self.STORE_ID])

        if sale_disc_data_list:
            print('Sale Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Sale Vorgaenge in Rabatt Daten verarbeiten
            final_sale_disc_data = self._process_pipeline(sale_disc_data_list, extract_data=True,
                                                          build_data=True, extend_data=True,
                                                          attributes_file_path=ATTR['disc'],
                                                          operator_file_path=EXT['disc'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Discount import: {len(final_sale_disc_data)}")

            print(f'Es werden {len(final_sale_disc_data)} SALE Rabatte importiert.')

            if final_sale_disc_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_sale_disc_data, True, True, 'import',
                                       'Discount_Import')

                # Zeitstempel updaten
                self._update_ts(TS['disc'])

                # Abbrechen sofern Import deaktiviert ist
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Sale Rabatt Daten mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='posAddFile', job_name='Import Syscara Verkauf Rabatt Daten',
                                         import_file='Discount_Import', flags=['/NoSort'])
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
                print('Es sind keine SALE Rabatt Daten nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Sale Rabatt Daten wurden nicht geliefert.')


    def _extract_sale_seller_data(self, data):
        """
        Extract unique seller data from sale order records.

        Args:
            data: List of sale order dictionaries with seller information

        Returns:
            list: Unique seller data records with document number and initials
        """
        filtered_order_sel_data = []
        for entry in data:
            if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
                seller_data = self.syscara_manager.get_seller_data_by_id(entry['User_Id'])
                if seller_data:
                    seller_dict = {'BelegNr': entry['Vog.BelegNr']}
                    for value in seller_data.values():
                        seller_dict['Verk'] = value['initials']
                    filtered_order_sel_data.append(seller_dict)

        return filtered_order_sel_data

    def _build_sale_position_data(self, data):
        """
        Build sale position records from sale order data.

        Args:
            data: List of sale order dictionaries

        Returns:
            list: Sale position records with article numbers, prices, etc.
        """
        sale_position_data = []
        for entry in data:
            if not any(d['Vog.BelegNr'] == entry['Vog.BelegNr'] for d in sale_position_data):
                # Sale-Order-Daten per UID abrufen
                order_data = self._fetch_data('get_sale_order_data_by_uid', [entry['uid']])

                if not order_data:
                    continue

                # Positionen erstellen
                for attr in order_data.values():
                    for equip_attr in attr['equipment']:
                        sale_pos_dict = {'Vog.BelegNr': entry['Vog.BelegNr'],
                                         'VPo.ArtNr': equip_attr['code'],
                                         'VPo.Bez': equip_attr['name'],
                                         'VPo.Mge': 1,
                                         'VPo.EPrBt': equip_attr['price'],
                                         'DUMMY': equip_attr['category']}
                        sale_position_data.append(sale_pos_dict)

        return sale_position_data


    def _build_pos_add_file_from_sale_import(self, input_file: str, output_file: str) -> None:
        """
        Build a posAddFile-compatible CSV from sale import data.

        Args:
            input_file: Input CSV filename (without extension)
            output_file: Output CSV filename (without extension)
        """
        # Datei fuer PosAddFile kompatibel machen
        file = os.path.join(BASE_DIR, 'import', input_file + '.csv')
        df = pd.read_csv(file, sep=';', encoding='latin1')
        data = df.to_dict(orient='records')

        # Spalten fuer Import formatieren
        allowed = {'Vog.BelegNr', 'VPo.ArtNr', 'VPO.Mge'}
        data = [
            {k: v for k, v in item.items() if k in allowed}
            for item in data
        ]
        for entry in data:
            entry['VPo.Einh'] = 'Stk.'
            entry['VPo.Mge'] = entry['VPO.Mge']
            del entry['VPO.Mge']

        conv_data_to_csv(data, 'import', output_file)


    def _run_erp_export(self, job_type: str, job_name: str, **payload) -> tuple[int | Any, str, str]:
        """
        Execute an ERP-Admin batch script for importing data.

        Args:
            job_type: Type of ERP job (e.g., 'import', 'posAddFile')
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
