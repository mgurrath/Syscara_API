import os
import re
import subprocess
import sys
from datetime import datetime
import pandas as pd

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.convert_2_file import conv_data_to_csv, conv_data_to_csv_0_header, conv_csv_to_xlsx
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class Sale:
    def __init__(self, syscara_manager, config):
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.SYNC_OFFSET = config['sync_offset']
        self.STORE = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.SALE_POS_IMPORT = config['sale_pos_import']

    def call(self):

        # Abrufen, Aufbereiten und Importieren der Sale-Order Daten
        foundDataLen = self.get_sale_orders()

        # sofern nach Aufbereitung noch Vorgaene vorhanden, diese importieren
        if foundDataLen > 0 and isinstance(foundDataLen, int):
            if self.SALE_POS_IMPORT:
                self.get_sale_positions()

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
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sales-Order-Daten
        # ----------------------------------------------------------------------------------------------------------------
        try:
            now = datetime.now()
            if not is_ts_present(TS['sale']):
                prev_order_timestamp = ''
            else:
                with open(TS['sale'], 'r') as timestamp_file:
                    prev_order_timestamp = timestamp_file.read().strip()
            with open(TS['sale'], 'w') as timestamp_file:
                timestamp_file.write(str(now))
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale-Order-Daten...')

        if not self.SYNC_DATE:
            shorted_timestamp = prev_order_timestamp.split(' ')[0]
            sale_order_data_list = self.syscara_manager.get_sale_order_data_by_date(shorted_timestamp, self.STORE)
        else:
            sale_order_data_list = self.syscara_manager.get_sale_order_data_by_date(self.SYNC_DATE, self.STORE)

        if sale_order_data_list:
            print('Sale-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            extractor = ExtractAttributes(ATTR['sale'])
            extr_sale_data = extractor.extract_attributes(sale_order_data_list)

            BuildCoreData_instance = BuildCoreData(extr_sale_data, ATTR['sale'])
            processed_sale_data = BuildCoreData_instance.processed_data

            # SALE-Vorgangs-Daten verarbeiten und Aenderungsdatenabgleich abh. der Config mit/ohne festes Sync-Datum
            if not self.SYNC_DATE:
                extended_data_instance = ExtendData(processed_sale_data, EXT['sale'], self.MANDANT,
                                                    prev_order_timestamp,self.SYNC_OFFSET)
            else:
                extended_data_instance = ExtendData(processed_sale_data, EXT['sale'], self.MANDANT,
                                                    self.SYNC_DATE, self.SYNC_OFFSET)

            final_sale_data = extended_data_instance.data

            print(f'Es werden {len(final_sale_data)} SALE Vorgaenge importiert.')

            if final_sale_data:
                conv_data_to_csv(final_sale_data, '_work', 'syscara_sale_orders_head')
                conv_data_to_csv_0_header(final_sale_data, "import", 'Vorgang_Import_sale')

                # Auslagern der Daten fuer Einsicht
                conv_data_to_csv(final_sale_data, "import", 'Vorgang_Import_sale_view')
                conv_csv_to_xlsx('import', 'Vorgang_Import_sale_view',
                                 'Vorgang_Import_sale')

                # Loeschen der alten Positionen
                conv_data_to_csv(final_sale_data, 'import', 'delete')
                conv_csv_to_xlsx('import', 'delete', 'delete')

                if not self.IMPORT_ACTIVE:
                    return 1

                csv_path = os.path.join(BASE_DIR, 'import', 'Vorgang_Import_sale.csv')
                if os.path.isfile(csv_path):
                    process = subprocess.Popen(
                        [
                            ERP['import'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Vorgang_Import_sale',
                            '_syscara_API_Vorgang.BPL',
                            'Import von Sales-Order Daten',
                            '/NoOKEMail',
                            '',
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

                input_column_index = list(final_sale_data[0]).index("Vog.BelegNr") + 1
                delete_csv = os.path.join(BASE_DIR, 'import', 'delete.csv')
                if os.path.isfile(delete_csv):
                    process = subprocess.Popen(
                        [
                            ERP['delete'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'VorgangPosition',
                            str(input_column_index),
                            "BelegNr",
                            "delete",
                            "import",
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()

                if not self.SALE_POS_IMPORT:
                    for data in final_sale_data:
                        process = subprocess.Popen(
                            [
                                ERP['posAdd'],
                                EXEC_DIR,
                                self.MANDANT,
                                data['VPo.ArtNr'],
                                data['VPO.Mge'],
                                data['Vog.BelegNr'],
                                'Import Syscara Fahrzeug Auftragsbestaetigungen',
                            ],
                            shell=True,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                            encoding="latin1",
                        )
                        process.communicate()
                        process.wait()

            return len(final_sale_data)

        else:
            print('Sale-Order Daten wurden nicht geliefert.')

        return 0


    def get_sale_positions(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der SALE Position Daten
        # ----------------------------------------------------------------------------------------------------------------
        print('Einlesen von Sale Position Daten...')

        sale_order_pos_file = os.path.join(BASE_DIR, '_work', 'syscara_sale_order_positions.csv')
        if os.path.isfile(sale_order_pos_file):
            print('Sale Position Daten gefunden')

            # Position-Daten einlesen
            df = pd.read_csv(sale_order_pos_file, sep=';', encoding='latin1')
            sale_order_data = df.to_dict(orient='records')

            sale_order_pos_data = []
            for entry in sale_order_data:
                if not any(d['Vog.BelegNr'] == entry['Vog.BelegNr'] for d in sale_order_pos_data):
                    # Order-Daten per UID abrufen
                    order_data = self.syscara_manager.get_sale_order_data_by_uid(entry['uid'])
                    # Positionen erstellen
                    if order_data:
                        for attr in order_data.values():
                            for equip_attr in attr['equipment']:
                                order_pos_dict = {'Vog.BelegNr': entry['Vog.BelegNr']}
                                order_pos_dict['VPo.ArtNr'] = equip_attr['code']
                                order_pos_dict['VPo.Bez'] = entry['Vog.Bez']
                                order_pos_dict['VPo.Mge'] = 1
                                order_pos_dict['VPo.EPrBt'] = equip_attr['price']
                                sale_order_pos_data.append(order_pos_dict)

            extended_data_instance = ExtendData(sale_order_pos_data, EXT['sale_pos'], self.MANDANT)
            final_sale_order_pos_data = extended_data_instance.data

            if final_sale_order_pos_data:
                for data in final_sale_order_pos_data:
                    process = subprocess.Popen(
                        [
                            ERP['posAdd'],
                            EXEC_DIR,
                            self.MANDANT,
                            data['VPo.ArtNr'],
                            str(data['VPo.Mge']),
                            data['Vog.BelegNr'],
                            'Import Syscara Fahrzeug Auftragsbestaetigungen',
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()



    def get_sale_seller(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der SALE Verkaeufer Daten
        # ----------------------------------------------------------------------------------------------------------------
        print('Einlesen von Sale Verkaeufer Daten...')

        sale_seller_id_file = os.path.join(BASE_DIR, '_work', 'syscara_orders_sellers_ID.csv')
        if os.path.isfile(sale_seller_id_file):
            print('Sale Verkaeufer Daten wurden gefunden.')

            df = pd.read_csv(sale_seller_id_file, sep=";", encoding="latin1")
            sale_order_sel_data = df.to_dict(orient='records')

            filtered_order_sel_data = []
            for entry in sale_order_sel_data:
                if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
                    seller_data = self.syscara_manager.get_seller_data_by_id(entry['User_Id'])
                    if seller_data:
                        seller_dict = {'BelegNr': entry['Vog.BelegNr']}
                        for value in seller_data.values():
                            seller_dict['Verk'] = value['initials']
                        filtered_order_sel_data.append(seller_dict)

            extended_data_instance = ExtendData(filtered_order_sel_data, EXT['seller'], self.MANDANT)
            final_sale_sel_data = extended_data_instance.data

            print(f'Es werden {len(final_sale_sel_data)} SALE Verkaeufer Daten importiert.')

            if final_sale_sel_data:
                conv_data_to_csv(final_sale_sel_data, 'import', 'syscara_order_sellers_sale')
                conv_csv_to_xlsx('import', 'syscara_order_sellers_sale',
                                 'syscara_order_sellers_sale')
                
                if not self.IMPORT_ACTIVE:
                    return

                process = subprocess.Popen(
                    [
                        ERP['writeData'],
                        BASE_DIR,
                        EXEC_DIR,
                        self.MANDANT,
                        'Vorgang',
                        'BelegNr',
                        'syscara_order_sellers_sale.csv',
                        'import',
                        'Import Syscara Vorgaenge Selektionen',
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
                print('Es sind keine SALE Verkaeufer Daten nach der Manipulation uebrig geblieben, welche importieren'
                      ' werden sollen')
        else:
            print('Sale Verkaeufer Daten wurden nicht geliefert.')


    def get_sale_selectors(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sale-Order-Selektoren Daten
        # ----------------------------------------------------------------------------------------------------------------
        try:
            now = datetime.now()
            if not is_ts_present(TS['sel']):
                prev_order_selector_timestamp = ''
            else:
                with open(TS['sel'], 'r') as timestamp_file:
                    prev_order_selector_timestamp = timestamp_file.read().strip()
            with open(TS['sel'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale Selektoren Daten...')

        if not self.SYNC_DATE:
            sale_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_order_selector_timestamp, self.STORE)
        else:
            sale_data_list = self.syscara_manager.get_sale_order_data_by_date(self.SYNC_DATE, self.STORE)

        if sale_data_list:
            print('Sale Selektoren Daten wurden gefunden, starte Aufbereitung und Import...')

            extractor = ExtractAttributes(ATTR['sel'])
            extr_sale_data = extractor.extract_attributes(sale_data_list)

            BuildCoreData_instance = BuildCoreData(extr_sale_data, ATTR['sel'])
            proc_order_data = BuildCoreData_instance.processed_data

            extended_data_instance = ExtendData(proc_order_data, EXT['sel'], self.MANDANT)
            final_sale_selec_data = extended_data_instance.data

            print(f'Es werden {len(final_sale_selec_data)} SALE Selektionen importiert.')

            if final_sale_selec_data:
                conv_data_to_csv(final_sale_selec_data, 'import', 'syscara_oders_sel')
                conv_csv_to_xlsx('import', 'syscara_oders_sel',
                                 'syscara_oders_sel')
                
                if not self.IMPORT_ACTIVE:
                    return

                process = subprocess.Popen(
                    [
                        ERP['writeData'],
                        BASE_DIR,
                        EXEC_DIR,
                        self.MANDANT,
                        'Vorgang',
                        'BelegNr',
                        'syscara_oders_sel.csv',
                        'import',
                        'Import Syscara Vorgaenge Selektionen',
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
                print('Es sind keine SALE Selektionen nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Sale Selekt. Daten wurden nicht geliefert.')


    def get_sale_disc(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sale Order Rabatt Daten
        # ----------------------------------------------------------------------------------------------------------------
        try:
            now = datetime.now()
            if not is_ts_present(TS['disc']):
                prev_order_disc_timestamp = ''
            else:
                with open(TS['disc'], 'r') as timestamp_file:
                    prev_order_disc_timestamp = timestamp_file.read().strip()
            with open(TS['disc'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale Rabatt-Daten...')

        if not self.SYNC_DATE:
            sale_disc_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_order_disc_timestamp, self.STORE)
        else:
            sale_disc_data_list = self.syscara_manager.get_sale_order_data_by_date(self.SYNC_DATE, self.STORE)

        if sale_disc_data_list:
            print('Sale Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            extractor = ExtractAttributes(ATTR['disc'])
            extr_sale_disc_data = extractor.extract_attributes(sale_disc_data_list)

            BuildCoreData_instance = BuildCoreData(extr_sale_disc_data, ATTR['disc'])
            proc_sale_disc_data = BuildCoreData_instance.processed_data

            extended_data_instance = ExtendData(proc_sale_disc_data, EXT['disc'], self.MANDANT)
            final_sale_disc_data = extended_data_instance.data

            print(f'Es werden {len(final_sale_disc_data)} SALE Rabatte importiert.')

            if final_sale_disc_data:
                conv_data_to_csv(final_sale_disc_data, "import", "Discount_Import")
                conv_csv_to_xlsx('import', 'Discount_Import',
                                 'Discount_Import')

                if not self.IMPORT_ACTIVE:
                    return

                csv_discount = os.path.join(BASE_DIR, 'import', 'Discount_Import.csv')
                if os.path.isfile(csv_discount):
                    process = subprocess.Popen(
                        [
                            ERP['posAddFile'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Discount_Import',
                            'import',
                            'Import Syscara Fahrzeug Auftragsbestaetigungen',
                            '/NoSort',
                            '',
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
                print('Es sind keine SALE Rabatt Daten nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Sale Rabatt Daten wurden nicht geliefert.')


    def get_sale_equipment(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Order Ausruestung Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            if not is_ts_present(TS['sale_equip']):
                prev_sale_equip_timestamp = ''
            else:
                with open(TS['sale_equip'], 'r') as timestamp_file:
                    prev_sale_equip_timestamp = timestamp_file.read().strip()

            with open(TS['sale_equip'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von SALE Ausruestung Daten...')

        if not self.SYNC_DATE:
            sale_equip_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_sale_equip_timestamp,
                                                                                    self.STORE)
        else:
            sale_equip_data_list = self.syscara_manager.get_sale_order_data_by_date(self.SYNC_DATE, self.STORE)

        if sale_equip_data_list:
            print('SALE Ausruestung Daten wurden gefunden, starte Aufbereitung und Import...')

            # SALE-Ausruestungs Daten werden gefiltert
            extractor = ExtractAttributes(ATTR['sale_equip'])
            extr_sale_equip_data = extractor.extract_attributes(sale_equip_data_list)

            # SALE-Ausruestungs Daten werden angepasst und konkateniert
            BuildCoreData_instance = BuildCoreData(extr_sale_equip_data, ATTR['sale_equip'])
            proc_sale_equip_data = BuildCoreData_instance.processed_data

            # Daten werden aufbereitet
            extended_data_instance = ExtendData(proc_sale_equip_data, EXT['sale_equip'], self.MANDANT)
            final_sale_equip_data = extended_data_instance.data

            print(f'Es werden {len(final_sale_equip_data)} SALE Ausruestungs-Daten importiert.')

            # sofern welche vorhanden fuer Import, diese importieren
            if final_sale_equip_data:
                conv_data_to_csv(final_sale_equip_data, 'import', 'Vorgang_Position_Import_sale')
                conv_csv_to_xlsx('import', 'Vorgang_Position_Import_sale',
                                 'Vorgang_Position_Import_sale')

                if not self.IMPORT_ACTIVE:
                    return

                csv_path = os.path.join(BASE_DIR, 'import', 'Vorgang_Position_Import_sale.csv')
                if os.path.isfile(csv_path):
                    process = subprocess.Popen(
                        [
                            ERP['posAddFile'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Vorgang_Position_Import_sale',
                            'import',
                            'Import Syscara Werkstattauftraege Positionen',
                            '/DeletePos',
                            '/NoSort',
                            '/NoLockError',
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()


                sale_lock_file = os.path.join(BASE_DIR, 'import', 'syscara_sale_orders.lock')
                # sofern Positionen zum blocken vorhanden
                if os.path.exists(sale_lock_file):
                    file_content = open(sale_lock_file, encoding='latin-1', errors='ignore').read()
                    if os.path.isfile(sale_lock_file) and re.search(r'[A-Za-z]', file_content):
                        process = subprocess.Popen(
                            [
                                ERP['writeData'],
                                BASE_DIR,
                                EXEC_DIR,
                                self.MANDANT,
                                'Vorgang',
                                'BelegNr',
                                'syscara_sale_orders.lock',
                                'import',
                                'Import Syscara Werkstattauftraege Positionen',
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
                print('Es sind keine SALE Ausruestungs Daten nach der Manipulation uebrig geblieben, welche importiert'
                      'werden sollen')
        else:
            print('SALE Ausruestung Daten wurden nicht geliefert')