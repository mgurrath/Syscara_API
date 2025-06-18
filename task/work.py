import os
import re
import subprocess
import sys
import time
from datetime import datetime
import pandas as pd

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.config import load_config
from utils.convert_2_file import conv_data_to_lock_file, conv_data_to_csv, conv_data_to_csv_0_header
from utils.helper import is_timestamp_file_present
from utils.paths import TS, ATTR, EXT, BASE_DIR

cfg = load_config()

MANDANT = cfg['mandant']
SYNC_DATE = cfg['sync_date']

class Work:
    def __init__(self, syscara_manager):
        self.syscara_manager = syscara_manager

    def call(self):
        start = time.perf_counter()

        # Abrufen, Aufbereiten und Importieren der Work_Order Daten
        substart = time.perf_counter()
        self.get_work_orders()
        subend = time.perf_counter()
        elapsed = subend - substart
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"get_work_orders took: {minutes} minute(s) and {seconds:.3f} second(s)")

        # Abrufen, Aufbereiten und Importieren der Work-Verkaeufer Daten
        substart = time.perf_counter()
        self.get_work_seller()
        subend = time.perf_counter()
        elapsed = subend - substart
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"get_work_seller took: {minutes} minute(s) and {seconds:.3f} second(s)")

        # Abrufen, Aufbereiten und Importieren der Work Ausruestung Daten
        substart = time.perf_counter()
        self.get_work_equipment()
        subend = time.perf_counter()
        elapsed = subend - substart
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"get_work_equipment took: {minutes} minute(s) and {seconds:.3f} second(s)")

        # Abrufen, Aufbereiten und Importieren der Work Garantie Daten
        substart = time.perf_counter()
        self.get_work_warranty()
        subend = time.perf_counter()
        elapsed = subend - substart
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"get_work_warranty took: {minutes} minute(s) and {seconds:.3f} second(s)")

        end = time.perf_counter()
        elapsed = end - start
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"Work total took: {minutes} minute(s) and {seconds:.3f} second(s)")

    def get_work_orders(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Work-Order-Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['work']):
                prev_work_order_timestamp = ''
            else:
                with open(TS['work'], 'r') as timestamp_file:
                    prev_work_order_timestamp = timestamp_file.read().strip()

            with open(TS['work'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Work-Order-Daten...')

        # Work-Order-Daten von API abrufen
        if not SYNC_DATE:
            work_order_data_list = self.syscara_manager.get_work_order_data_by_date(prev_work_order_timestamp)
            print(f'Anzahl an Work-Order Daten nach Abruf: {len(work_order_data_list)}')
        else:
            work_order_data_list = self.syscara_manager.get_work_order_data_by_date(SYNC_DATE)

        # Wenn Daten geliefert wurden, diese behandeln
        if work_order_data_list:

            print('Work-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work-Order-Daten init.
            extractor = ExtractAttributes(ATTR['work'])

            # Filtern der Work-Order Daten auf rel. Attr.
            extr_work_order_data = extractor.extract_attributes(work_order_data_list)

            # Erste Aufbereitung der Work-Order Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_order_data, ATTR['work'])

            proc_work_order_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_order_data, EXT['work'])

            # Daten zum Sperren von Vorgaengen abspeichern
            work_order_lock_data = extended_data_instance.data

            print(f'Anzahl an Work-Order Daten nach Aufbereitung: {len(work_order_lock_data)}')

            conv_data_to_lock_file(work_order_lock_data, 'import', 'syscara_work_orders')

            # Import der neuen Vorgaenge
            if os.path.isfile(os.path.join(BASE_DIR, 'import', 'Work_Vorgang_Import.csv')):
                process = subprocess.Popen(
                    [os.path.join(BASE_DIR, 'erpadmin', 'import.bat'), BASE_DIR, MANDANT,
                     'Work_Vorgang_Import', '_syscara_API_WORK_Vorgang.BPL', 'Import Syscara Werkstattauftraege',
                     '/NoLockError', '/NoOKEMail', ''], shell=True, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True, encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()

        else:
            print('Work-Order-Daten wurden nicht geliefert')


    def get_work_seller(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Verkaeufer Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['seller']):
                prev_work_sel_timestamp = ''
            else:
                with open(TS['seller'], 'r') as timestamp_file:
                    prev_work_sel_timestamp = timestamp_file.read().strip()

            with open(TS['seller'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Einlesen der Work-Verkaeufer Daten..')

        work_order_seller_file = os.path.join(BASE_DIR, '_work', 'syscara_work_orders_sellers_ID' + '.csv')

        if os.path.isfile(work_order_seller_file):

            print('Work-Verkaeufer Daten wurden gefunden, starte Aufbereitung und Import...')

            # Einlesen der WORK Verkaeuferdaten
            df = pd.read_csv(work_order_seller_file, sep=";", encoding="latin1")
            work_order_sel_data = df.to_dict(orient='records')

            print(f'Anzahl an Work-Verkaeufer Daten nach Einlesen: {len(work_order_sel_data)}')

            # Filtern von BelegNr und ID -> Daten abfragen anhand von ID und abspeichern
            filtered_order_sel_data = []
            for entry in work_order_sel_data:
                # Pruefen ob BelegNr bereits vorhanden, wenn nicht hinzufuegen
                if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
                    # Belegnr filtern
                    seller_dict = {}
                    seller_dict.update({'BelegNr': entry['Vog.BelegNr']})

                    # Seller-Daten fetchen
                    seller_data = self.syscara_manager.get_seller_data_by_id(entry['User_Id'])
                    if seller_data:
                        for key, value in seller_data.items():
                            seller_dict.update({'Verk': value['initials']})

                        filtered_order_sel_data.append(seller_dict)

            # Verkaeufer-Daten fuer Vorgang vorbereiten
            extended_data_instance = ExtendData(filtered_order_sel_data, EXT['seller'])

            # Aufbereitete Work_Verkaeufer-Daten zurueckgeben
            final_work_sel_data = extended_data_instance.data

            print(f'Anzahl an Work-Verkaeufer Daten nach Aufbereiten: {len(final_work_sel_data)}')

            if final_work_sel_data:
                conv_data_to_csv(final_work_sel_data, 'import', 'syscara_work_order_sellers')

                # Verkaeufer in Vorgang schreiben
                process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'writeDataFromFile.bat'), BASE_DIR,
                                            MANDANT, 'Vorgang', 'BelegNr', 'syscara_work_order_sellers.csv', 'import',
                                            'Import Syscara Vorgaenge Selektionen'],
                                           shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                           encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()

        else:
            print('Work Verkaeufer Daten wurden nicht gefunden')


    def get_work_equipment(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Order Ausruestung Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['equip']):
                prev_work_equip_timestamp = ''
            else:
                with open(TS['equip'], 'r') as timestamp_file:
                    prev_work_equip_timestamp = timestamp_file.read().strip()

            with open(TS['equip'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Work Ausruestung Daten...')

        # Work-Order-Ausruestung Daten von API abrufen
        if not SYNC_DATE:
            work_equip_data_list = self.syscara_manager.get_work_order_data_by_date(prev_work_equip_timestamp)
            print(f'Anzahl an Work Ausruestung Daten nach Abruf: {len(work_equip_data_list)}')
        else:
            work_equip_data_list = self.syscara_manager.get_work_order_data_by_date(SYNC_DATE)

        if work_equip_data_list:

            print('Work Ausruestung Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work_Ausruestung Daten init.
            extractor = ExtractAttributes(ATTR['equip'])

            # Work Ausruestung Attribute filtern
            extr_work_equip_data = extractor.extract_attributes(work_equip_data_list)

            # Erste Aufbereitung der Work Ausruestung Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_equip_data, ATTR['equip'])

            proc_work_equip_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_equip_data, EXT['equip'])

            # Aufladen der vorbereiteten Ausruestung Daten
            final_work_equip_data = extended_data_instance.data

            print(f'Anzahl an Work Ausruestung Daten nach Aufbereitung: {len(final_work_equip_data)}')

            # sofern Positionen vorhanden, diese abspeichern und importieren
            if final_work_equip_data:
                conv_data_to_csv(final_work_equip_data, 'import', 'Vorgang_Position_Import')

                # Import der Positionen
                if os.path.isfile(os.path.join(BASE_DIR, 'import', 'Vorgang_Position_Import.csv')):
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'vorgangPositionAddFromFile.bat'),
                                                BASE_DIR, MANDANT, 'Vorgang_Position_Import', 'import',
                                                'Import Syscara Werkstattauftraege Positionen', '/DeletePos',
                                                '/NoSort', '/NoLockError'], shell=True,
                                               stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

                # Pruefen ob Vorgaenge gesperrt werden muessen
                work_lock_file = os.path.join(BASE_DIR, 'import', 'syscara_work_orders.lock')

                file_content = open(work_lock_file, encoding='windows-1252', errors='ignore').read()

                content_is_present = re.search(r'[A-Za-z]', file_content)

                # Vorgaenge sperren
                if os.path.isfile(work_lock_file) and content_is_present:
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'writeDataFromFile.bat'),
                                                BASE_DIR, MANDANT, 'Vorgang', 'BelegNr', 'syscara_work_orders.lock',
                                                'import',
                                                'Import Syscara Werkstattauftraege Positionen'],
                                               shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                               encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

        else:
            print('Work Ausruestung Daten wurden nicht geliefert')


    def get_work_warranty(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Garantie Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['warr']):
                prev_work_warr_timestamp = ''
            else:
                with open(TS['warr'], 'r') as timestamp_file:
                    prev_work_warr_timestamp = timestamp_file.read().strip()

            with open(TS['warr'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf der Work Rabatt Daten')

        # Work-Order-Rabatt Daten von API abrufen
        if not SYNC_DATE:
            work_warr_data_list = self.syscara_manager.get_work_order_data_by_date(prev_work_warr_timestamp)
            print(f'Anzahl an Work Garantie Daten nach Abruf: {len(work_warr_data_list)}')
        else:
            work_warr_data_list = self.syscara_manager.get_work_order_data_by_date(SYNC_DATE)

        # Wenn Daten gefunden wurden, diese behandeln
        if work_warr_data_list:

            print('Work Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work Rabatt Daten init.
            extractor = ExtractAttributes(ATTR['pos'])

            # Work-Rabatt Daten filtern
            extr_work_warr_data = extractor.extract_attributes(work_warr_data_list)

            # Erste Aufbereitung der Work-Order-Warranty Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_warr_data, ATTR['pos'])

            proc_work_warr_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_warr_data, EXT['pos'])

            # Einlesen der vorbereiteten Daten
            final_work_warr_data = extended_data_instance.data

            conv_data_to_csv(final_work_warr_data, '_work', 'syscara_work_orders_warranty_get_heads')

            work_order_list = []

            for order in final_work_warr_data:
                uid = order['VPo.AuftrNr']

                # Bestellungen abrufen anhand der ID
                order_data = self.syscara_manager.get_work_order_data_by_id(uid)

                work_order_list.append(order_data)

            # Attribute fuer Bestellungen extrahieren
            extractor = ExtractAttributes(ATTR['pos_id'])

            extr_work_pos_data = extractor.extract_attributes(work_order_list)

            # Aufbereitung der Work-Bestellungen (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_pos_data, ATTR['pos_id'])

            proc_work_pos_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_pos_data, EXT['pos_id'])

            # Einlesen der vorbereiteten Daten
            final_work_pos_data = extended_data_instance.data

            print(f'Anzahl an Work Garantie Daten nach Aufbereitung: {len(final_work_pos_data)}')

            if final_work_pos_data:
                conv_data_to_csv_0_header(proc_work_pos_data, 'import',
                                          'syscara_work_orders_warranty_head_import')

                # Import der neuen Vorgaenge
                if os.path.isfile(os.path.join(BASE_DIR, 'import', 'syscara_work_orders_warranty_head_import.csv')):
                    process = subprocess.Popen(
                        [os.path.join(BASE_DIR, 'erpadmin', 'import.bat'), BASE_DIR, MANDANT,
                         'syscara_work_orders_warranty_head_import', '_syscara_API_WORK_Vorgang.BPL',
                         'Import Syscara Werkstattauftraege', '/NoLockError', '/NoOKEMail', ''],
                        shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

                # Import der Positionen
                if os.path.isfile(
                        os.path.join(BASE_DIR, 'import', 'syscara_work_orders_warranty_positions_import.csv')):
                    process = subprocess.Popen(
                        [os.path.join(BASE_DIR, 'erpadmin', 'vorgangPositionAddFromFile.bat'), BASE_DIR,
                         MANDANT, 'syscara_work_orders_warranty_positions_import', 'import',
                         'Import Syscara Werkstattauftraege Positionen', '/DeletePos',
                         '/NoSort', '/NoLockError'], shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True, encoding="latin1")


        else:
            print('Work Rabatt Daten wurden nicht geliefert')