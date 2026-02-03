"""
Sale order synchronization task module.

This module handles the synchronization of sale order data from the SysCara API
to the BueroPlus ERP system. It includes support for sale orders, equipment,
sellers, selectors, and discounts.
"""
import os
from datetime import datetime

import pandas as pd

from task.sync_helper import run_erp_export, read_ts, fetch_data, process_pipeline, conv_to_csv_file, update_ts
from utils.convert_2_file import conv_data_to_csv
from utils.erp_job_error import ERPJobError
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR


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
        sale_order_ts = self.SYNC_DATE or read_ts(TS['sale']) or ""

        print('Starte Abruf von Sale-Order-Daten...')

        # API-Abruf von Sale Vorgaengen
        short_sale_order_ts = sale_order_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolgt
        sale_order_data_list = fetch_data(self.syscara_manager,'get_sale_order_data_by_date',
                                          [short_sale_order_ts, self.STORE_ID])

        if sale_order_data_list:
            print('Sale-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Sale Vorgaenge verarbeiten
            final_sale_data = process_pipeline(mandant=self.MANDANT,data=sale_order_data_list, extract_data=True,
                                               build_data=True,extend_data=True, attributes_file_path=ATTR['sale'],
                                               operator_file_path=EXT['sale'], prev_timestamp=sale_order_ts,
                                               sync_offset=self.SYNC_OFFSET)

            print(f'Es werden {len(final_sale_data)} SALE Vorgaenge importiert.')

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Order import: {len(final_sale_data)}")

            if final_sale_data:
                # In Datei abspeichern
                conv_to_csv_file(final_sale_data, False, True, 'import',
                                       'Vorgang_Import_sale')

                # Zeitstempel updaten
                update_ts(TS['sale'])

                # Abbrechen sofer Import deaktiviert.
                if not self.IMPORT_ACTIVE:
                    return len(final_sale_data)

                try:
                    # Sale Vorgaenge mittels ERP nach B+ importieren
                    run_erp_export(mandant=self.MANDANT, job_type='import', job_name='Import von Sale Vorgaengn',
                                   import_file='Vorgang_Import_sale', bpl='_syscara_API_Vorgang_2_0.BPL',
                                   flags=['/NoOKEMail'])

                    # Sale Vorgang Positionen importieren mittels PosAddFile
                    self._build_pos_add_file_from_sale_import('Vorgang_Import_sale_view',
                                                       'Vorgang_Import_sale')

                    # Sale Positionen mittels ERP nach B+ importieren
                    run_erp_export(mandant=self.MANDANT, job_type='posAddFile',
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
            final_sale_position_data = process_pipeline(mandant=self.MANDANT, data=sale_position_data, extend_data=True,
                                                              operator_file_path=EXT['sale_equip'])

            print(f'Es werden {len(final_sale_position_data)} SALE Positionen importiert')

            if final_sale_position_data:
                # In Datei abspeichern
                conv_to_csv_file(final_sale_position_data, True, True, 'import',
                                       'Vorgang_Position_Import_sale')

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Sale Positionen mittels ERP nach B+ importieren
                    run_erp_export(mandant=self.MANDANT, job_type='posAddFile',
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
            final_sale_sel_data = process_pipeline(mandant=self.MANDANT, data=filtered_order_sel_data, extend_data=True,
                                                         operator_file_path=EXT['seller'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Seller import: {len(final_sale_sel_data)}")

            print(f'Es werden {len(final_sale_sel_data)} SALE Verkaeufer Daten importiert.')

            if final_sale_sel_data:
                # In Datei abspeichern
                conv_to_csv_file(final_sale_sel_data, True, True,
                                       'import', 'syscara_order_sellers_sale')

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Sale Verkaeufer mittels ERP nach B+ importieren
                    run_erp_export(mandant=self.MANDANT, job_type='writeData',
                                   job_name='Import Syscara Vorgaenge Selektionen',table_name='Vorgang',
                                   search_index='BelegNr',file_name='syscara_order_sellers_sale.csv')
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
        sale_sel_ts = self.SYNC_DATE or read_ts(TS['sel']) or ""

        print('Starte Abruf von Sale Selektoren Daten...')

        # Sale Vorgaenge von API abrufen
        short_sale_sel_ts = sale_sel_ts.split(' ')[0] # Da API-Abruf nur mit Date: YYYY-MM-DD erfolgt
        sale_data_list = fetch_data(self.syscara_manager,'get_sale_order_data_by_date',
                                          [short_sale_sel_ts, self.STORE_ID])

        if sale_data_list:
            print('Sale Selektoren Daten wurden gefunden, starte Aufbereitung und Import...')

            # Vorgaenge in Selektionen verarbeiten
            final_sale_sel_data = process_pipeline(mandant=self.MANDANT, data=sale_data_list, extract_data=True,
                                                   build_data=True,extend_data=True, attributes_file_path=ATTR['sel'],
                                                   operator_file_path=EXT['sel'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Selections import: {len(final_sale_sel_data)}")

            print(f'Es werden {len(final_sale_sel_data)} SALE Selektionen importiert.')

            if final_sale_sel_data:
                # In Datei abspeichern
                conv_to_csv_file(final_sale_sel_data, True, True, 'import',
                                       'syscara_orders_sel')

                # Zeitstempel aktualisieren
                update_ts(TS['sel'])

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    run_erp_export(mandant=self.MANDANT, job_type='writeData',
                                   job_name='Import Syscara Vorgang Selektionen',table_name='Vorgang',
                                   search_index='BelegNr',file_name='syscara_orders_sel.csv')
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
        sale_disc_ts = self.SYNC_DATE or read_ts(TS['disc']) or ""

        print('Starte Abruf von Sale Rabatt-Daten...')

        # Sale Vorgaenge von API abrufen
        short_sale_disc_ts = sale_disc_ts.split(' ')[0] # Da API-Abruf nur mit Date: YYYY-MM-DD erfolgt
        sale_disc_data_list = fetch_data(self.syscara_manager, 'get_sale_order_data_by_date',
                                               [short_sale_disc_ts, self.STORE_ID])

        if sale_disc_data_list:
            print('Sale Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Sale Vorgaenge in Rabatt Daten verarbeiten
            final_sale_disc_data = process_pipeline(mandant=self.MANDANT,data=sale_disc_data_list, extract_data=True,
                                                    build_data=True, extend_data=True,attributes_file_path=ATTR['disc'],
                                                    operator_file_path=EXT['disc'])

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Sale-Discount import: {len(final_sale_disc_data)}")

            print(f'Es werden {len(final_sale_disc_data)} SALE Rabatte importiert.')

            if final_sale_disc_data:
                # In Datei abspeichern
                conv_to_csv_file(final_sale_disc_data, True, True, 'import',
                                       'Discount_Import')

                # Zeitstempel updaten
                update_ts(TS['disc'])

                # Abbrechen sofern Import deaktiviert ist
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Sale Rabatt Daten mittels ERP nach B+ importieren
                    run_erp_export(mandant=self.MANDANT,job_type='posAddFile',
                                   job_name='Import Syscara Verkauf Rabatt Daten',import_file='Discount_Import',
                                   flags=['/NoSort'])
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
                order_data = fetch_data(self.syscara_manager, 'get_sale_order_data_by_uid',
                                        [entry['uid']])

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



