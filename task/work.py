import os
import re
import subprocess
import sys
from datetime import datetime
import pandas as pd

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.convert_2_file import conv_data_to_lock_file, conv_data_to_csv, conv_data_to_csv_0_header, conv_csv_to_xlsx
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class Work:
    def __init__(self, syscara_manager, config):
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.STORE_ID = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.SYNC_OFFSET = config['sync_offset']


    def call(self):

        # Abrufen, Aufbereiten und Importieren der Work_Order Daten
        foundDataLen = self.get_work_orders()

        # sofern Work-Vorgaenge vorhanden, Work-Verkaeufer Daten abrufen und behandeln
        if foundDataLen > 0 and isinstance(foundDataLen, int):
            # Abrufen, Aufbereiten und Importieren der Work-Verkaeufer Daten
            self.get_work_seller()

            # Abrufen, Aufbereiten und Importieren der Work Ausruestung Daten
            self.get_work_equipment()

            # Abrufen, Aufbereiten und Importieren der Work Garantie Daten
            self.get_work_warranty()


    def get_work_orders(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Work-Order-Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            if not is_ts_present(TS['work']):
                prev_work_order_timestamp = ''
            else:
                with open(TS['work'], 'r') as timestamp_file:
                    prev_work_order_timestamp = timestamp_file.read().strip()

            with open(TS['work'], 'w') as timestamp_file:
                timestamp_file.write(str(now))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Work-Order-Daten...')

        if not self.SYNC_DATE:
            shorted_timestamp = prev_work_order_timestamp.split(' ')[0]
            work_order_data_list = self.syscara_manager.get_work_order_data_by_date(shorted_timestamp,
                                                                                    self.STORE_ID)
        else:
            work_order_data_list = self.syscara_manager.get_work_order_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if work_order_data_list:
            print('Work-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work-Auftraege auf Attr. filtern
            extractor = ExtractAttributes(ATTR['work'])
            extr_work_order_data = extractor.extract_attributes(work_order_data_list)

            # Erste Anpassung der Daten
            BuildCoreData_instance = BuildCoreData(extr_work_order_data, ATTR['work'])
            proc_work_order_data = BuildCoreData_instance.processed_data

            # Aufbereitung der Daten per Config
            if not self.SYNC_DATE:
                extended_data_instance = ExtendData(proc_work_order_data, EXT['work'], self.MANDANT,
                                                prev_work_order_timestamp, self.SYNC_OFFSET)
            else:
                extended_data_instance = ExtendData(proc_work_order_data, EXT['work'], self.MANDANT,
                                                    self.SYNC_DATE, self.SYNC_OFFSET)

            work_order_lock_data = extended_data_instance.processed_data

            if work_order_lock_data:
                # Aufbereitete Daten als Datei abspeichern fuer spaeteres Behandeln (Blockieren von Positionen)
                conv_data_to_lock_file(work_order_lock_data, 'import', 'syscara_work_orders')

            work_order_path = os.path.join(BASE_DIR, 'import', 'Vorgang_Import_work.csv')

            # Anzahl an WORK Vorgaengen ausgeben
            work_order_count = 0
            if os.path.exists(work_order_path):
                df = pd.read_csv(work_order_path, encoding='latin-1', sep=';', header=None)
                work_order_count = len(df)

                # Daten in Datei auslagern fuer manuelles Ueberpruefen
                conv_csv_to_xlsx('import', 'Vorgang_Import_work_view',
                                 'Vorgang_Import_work')

            print(f'Es werden {work_order_count} WORK Vorgaenge importiert.')

            # Import vermeiden, sofern Config gesetzt
            if not self.IMPORT_ACTIVE:
                return work_order_count

            # sofern Work-Auftraege bereit fuer Import, diese importieren
            if os.path.isfile(work_order_path):
                process = subprocess.Popen(
                    [
                        ERP['import'],
                        BASE_DIR,
                        EXEC_DIR,
                        self.MANDANT,
                        'Vorgang_Import_work',
                        '_syscara_API_WORK_Vorgang_2_0.BPL',
                        'Import Syscara Werkstattauftraege',
                        '/NoLockError',
                        '/NoOKEMail',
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

            return work_order_count
        else:
            print('Work-Order-Daten wurden nicht geliefert')

        return 0

    def get_work_seller(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Verkaeufer Daten
        # ----------------------------------------------------------------------------------------------------------------

        print('Einlesen der Work-Verkaeufer Daten..')

        work_order_seller_file = os.path.join(BASE_DIR, '_work', 'syscara_work_orders_sellers_ID.csv')
        if os.path.isfile(work_order_seller_file):
            print('Work-Verkaeufer Daten wurden gefunden, starte Aufbereitung und Import...')

            # Einlesen der Work Verkaeufer Daten
            df = pd.read_csv(work_order_seller_file, sep=";", encoding="latin1")
            work_order_sel_data = df.to_dict(orient='records')

            filtered_order_sel_data = []
            # ueber Verkaeufer Daten iterieren
            for entry in work_order_sel_data:
                # sofern Verkaeufer noch nicht in Array vorhanden, neuen Tupel erstellen
                if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
                    seller_dict = {'BelegNr': entry['Vog.BelegNr']}
                    # API-Call auf Verkaeufer machen um Daten zu erhalten
                    seller_data = self.syscara_manager.get_seller_data_by_id(entry['User_Id'])
                    # sofer Daten vorhanen, diese einlesen und in Array abspeichern
                    if seller_data:
                        for value in seller_data.values():
                            seller_dict['Verk'] = value['initials']
                        filtered_order_sel_data.append(seller_dict)

            # Verkaufer Daten aufbereiten fuer Import
            extended_data_instance = ExtendData(filtered_order_sel_data, EXT['seller'], self.MANDANT)
            final_work_sel_data = extended_data_instance.processed_data

            print(f'Es werden {len(final_work_sel_data)} WORK Verkaeufer Daten importiert.')

            # sofern welche bereit fuer Import, diese importieren
            if final_work_sel_data:
                conv_data_to_csv(final_work_sel_data, 'import', 'syscara_order_sellers_work')
                conv_csv_to_xlsx('import', 'syscara_order_sellers_work',
                                 'syscara_order_sellers_work')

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
                        'syscara_order_sellers_work.csv',
                        'import',
                        'Import Syscara WORK Verkaeufer',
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
                print('Es sind keine WORK Verkaeufer Daten nach der Manipulation uebrig geblieben, welche importiert '
                      'werden sollen')
        else:
            print('Work Verkaeufer Daten wurden nicht gefunden')

    def get_work_equipment(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Order Ausruestung Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            if not is_ts_present(TS['work_equip']):
                prev_work_equip_timestamp = ''
            else:
                with open(TS['work_equip'], 'r') as timestamp_file:
                    prev_work_equip_timestamp = timestamp_file.read().strip()

            with open(TS['work_equip'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Work Ausruestung Daten...')

        if not self.SYNC_DATE:
            work_equip_data_list = self.syscara_manager.get_work_order_data_by_date(prev_work_equip_timestamp,
                                                                                    self.STORE_ID)
        else:
            work_equip_data_list = self.syscara_manager.get_work_order_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if work_equip_data_list:
            print('Work Ausruestung Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work-Ausruestungs Daten werden gefiltert
            extractor = ExtractAttributes(ATTR['work_equip'])
            extr_work_equip_data = extractor.extract_attributes(work_equip_data_list)

            # Work-Ausruestungs Daten werden angepasst und konkateniert
            BuildCoreData_instance = BuildCoreData(extr_work_equip_data, ATTR['work_equip'])
            proc_work_equip_data = BuildCoreData_instance.processed_data

            # Daten werden aufbereitet
            extended_data_instance = ExtendData(proc_work_equip_data, EXT['work_equip'], self.MANDANT)
            final_work_equip_data = extended_data_instance.processed_data

            print(f'Es werden {len(final_work_equip_data)} WORK Ausruestungs-Daten importiert.')

            # sofern welche vorhanden fuer Import, diese importieren
            if final_work_equip_data:
                conv_data_to_csv(final_work_equip_data, 'import', 'Vorgang_Position_Import_work')
                conv_csv_to_xlsx('import', 'Vorgang_Position_Import_work',
                                 'Vorgang_Position_Import_work')

                if not self.IMPORT_ACTIVE:
                    return

                csv_path = os.path.join(BASE_DIR, 'import', 'Vorgang_Position_Import_work.csv')
                if os.path.isfile(csv_path):
                    process = subprocess.Popen(
                        [
                            ERP['posAddFile'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Vorgang_Position_Import_work',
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

                work_lock_file = os.path.join(BASE_DIR, 'import', 'syscara_work_orders.lock')
                # sofern Positionen zum blocken vorhanden
                if os.path.exists(work_lock_file):
                    file_content = open(work_lock_file, encoding='latin-1', errors='ignore').read()
                    if os.path.isfile(work_lock_file) and re.search(r'[A-Za-z]', file_content):
                        process = subprocess.Popen(
                            [
                                ERP['writeData'],
                                BASE_DIR,
                                EXEC_DIR,
                                self.MANDANT,
                                'Vorgang',
                                'BelegNr',
                                'syscara_work_orders.lock',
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
                print('Es sind keine WORK Ausruestungs Daten nach der Manipulation uebrig geblieben, welche importiert'
                      'werden sollen')
        else:
            print('Work Ausruestung Daten wurden nicht geliefert')

    def get_work_warranty(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Garantie Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            if not is_ts_present(TS['warr']):
                prev_work_warr_timestamp = ''
            else:
                with open(TS['warr'], 'r') as timestamp_file:
                    prev_work_warr_timestamp = timestamp_file.read().strip()

            with open(TS['warr'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf der Work Garantie Daten')

        if not self.SYNC_DATE:
            work_warr_data_list = self.syscara_manager.get_work_order_data_by_date(prev_work_warr_timestamp, self.STORE_ID)
        else:
            work_warr_data_list = self.syscara_manager.get_work_order_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if work_warr_data_list:
            print('Work Garantie Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work-Garantie Attr. extrahieren
            extractor = ExtractAttributes(ATTR['pos'])
            extr_work_warr_data = extractor.extract_attributes(work_warr_data_list)

            # Erste Anpassungen der Daten zb Konkatenierungen
            BuildCoreData_instance = BuildCoreData(extr_work_warr_data, ATTR['pos'])
            proc_work_warr_data = BuildCoreData_instance.processed_data

            # Daten werden aufbereitet (Positionen mit Garantie werden gefetched),
            # Liste erstellen nur mit Garantie-Auftraegen
            extended_data_instance = ExtendData(proc_work_warr_data, EXT['pos'], self.MANDANT)
            final_work_warr_data = extended_data_instance.processed_data

            if final_work_warr_data:

                conv_data_to_csv(final_work_warr_data, '_work', 'syscara_work_orders_warranty_get_heads')

                # Garantie-Auftraege werden per API mit Auftragsnummer gezielt abgerufen
                work_order_list = []
                for order in final_work_warr_data:
                    order_data = self.syscara_manager.get_work_order_data_by_id(order['VPo.AuftrNr'])
                    if order_data:
                        work_order_list.append(order_data)

                # Garantie Auftraege werden mit Attr. gefiltert
                extractor = ExtractAttributes(ATTR['pos_id'])
                extr_work_pos_data = extractor.extract_attributes(work_order_list)

                # Daten werden wieder angepasst
                BuildCoreData_instance = BuildCoreData(extr_work_pos_data, ATTR['pos_id'])
                proc_work_pos_data = BuildCoreData_instance.processed_data

                # Daten werden wieder manipuliert und aufbereitet fuer den Import
                extended_data_instance = ExtendData(proc_work_pos_data, EXT['pos_id'], self.MANDANT)
                final_work_pos_data = extended_data_instance.processed_data

                print(f'Es werden {len(final_work_pos_data)} WORK Garantie Daten importiert.')

                # sofern GarantieAuftraege fuer den Import vorhanden, diese importieren
                if final_work_pos_data:
                    conv_data_to_csv_0_header(final_work_pos_data,'import',
                                              'syscara_work_orders_warranty_head_import')

                    # Auslagern der Daten fuer Einsicht
                    conv_csv_to_xlsx('import', 'syscara_work_orders_warranty_positions_import',
                                     'syscara_work_orders_warranty_positions_import')
                    conv_data_to_csv(final_work_pos_data, 'import',
                                              'syscara_work_orders_warranty_head_import_view')

                    conv_csv_to_xlsx('import', 'syscara_work_orders_warranty_head_import_view',
                                     'syscara_work_orders_warranty_head_import')

                    if not self.IMPORT_ACTIVE:
                        return

                    csv_path = os.path.join(BASE_DIR, 'import', 'syscara_work_orders_warranty_head_import.csv')
                    if os.path.isfile(csv_path):
                        process = subprocess.Popen(
                            [
                                ERP['import'],
                                BASE_DIR,
                                EXEC_DIR,
                                self.MANDANT,
                                'syscara_work_orders_warranty_head_import',
                                '_syscara_API_WORK_Vorgang_2_0.BPL',
                                'Import Syscara Werkstattauftraege',
                                '/NoLockError',
                                '/NoOKEMail',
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

                    csv_pos_path = os.path.join(
                        BASE_DIR,
                        'import',
                        'syscara_work_orders_warranty_positions_import.csv'
                    )
                    if os.path.isfile(csv_pos_path):
                        process = subprocess.Popen(
                            [
                                ERP['posAddFile'],
                                BASE_DIR,
                                EXEC_DIR,
                                self.MANDANT,
                                'syscara_work_orders_warranty_positions_import',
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

            else:
                print('Es sind keine WORK Garantie Daten nach der Manipulation uebrig geblieben, welche importiert '
                      'werden sollen')
        else:
            print('Work Garantie Daten wurden nicht geliefert')
