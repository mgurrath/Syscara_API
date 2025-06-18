import os
import subprocess
import sys
import time
from datetime import datetime
import pandas as pd


from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.config import load_config
from utils.convert_2_file import conv_data_to_csv, conv_data_to_csv_0_header
from utils.helper import is_timestamp_file_present
from utils.paths import TS, ATTR, EXT, BASE_DIR

cfg = load_config()

MANDANT = cfg['mandant']
SYNC_DATE = cfg['sync_date']

class Sale:
    def __init__(self, syscara_manager):
        self.syscara_manager = syscara_manager


    def call(self):

        start = time.perf_counter()

        substart = time.perf_counter()

        # Abrufen, Aufbereiten und Importieren der Sale-Order Daten
        self.get_sale_orders()

        subend = time.perf_counter()

        elapsed = subend - substart  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"get_sale_order took: {minutes} minute(s) and {seconds:.3f} second(s)")

        substart = time.perf_counter()

        # Abrufen, Aufbereiten und Importieren der Sale-Verkaeufer Daten
        self.get_sale_seller()

        subend = time.perf_counter()

        elapsed = subend - substart  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"get_sale_seller took: {minutes} minute(s) and {seconds:.3f} second(s)")

        substart = time.perf_counter()

        # Abrufen, Aufbereiten und Importieren der Sale-Selektionen Daten
        self.get_sale_selectors()

        subend = time.perf_counter()

        elapsed = subend - substart  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"get_sale_selectors took: {minutes} minute(s) and {seconds:.3f} second(s)")

        substart = time.perf_counter()

        # Abrufen, Aufbereiten und Importieren der Sale-Rabatt Daten
        self.get_sale_disc()

        subend = time.perf_counter()

        elapsed = subend - substart  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"get_sale_disc took: {minutes} minute(s) and {seconds:.3f} second(s)")

        end = time.perf_counter()

        elapsed = end - start  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"Sale took: {minutes} minute(s) and {seconds:.3f} second(s)")


    def get_sale_orders(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sales-Order-Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['sale']):
                prev_order_timestamp = ''
            else:
                with open(TS['sale'], 'r') as timestamp_file:
                    prev_order_timestamp = timestamp_file.read().strip()

            with open(TS['sale'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale-Order-Daten...')

        # Erhalten der Sale-Order-Daten entspr. des Datums
        if not SYNC_DATE:
            sale_order_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_order_timestamp)
            print(f'Anzahl an Sale-Order Daten nach dem Abruf: {len(sale_order_data_list)}')
        else:
            sale_order_data_list = self.syscara_manager.get_sale_order_data_by_date(SYNC_DATE)

        # Wenn Daten vorhanden:
        if sale_order_data_list:

            print('Sale-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extract-Attributes-Objekt auf Sale Order Daten init.
            extractor = ExtractAttributes(ATTR['sale'])
            # Filtern der Sale Order Attr.
            extr_sale_data = extractor.extract_attributes(sale_order_data_list)

            # Erste Anpassungen u. Konkatenierung der Sale-Daten
            BuildCoreData_instance = BuildCoreData(extr_sale_data, ATTR['sale'])
            processed_sale_data = BuildCoreData_instance.processed_data

            # Aufbereitung der Sale-Daten
            extended_data_instance = ExtendData(processed_sale_data, EXT['sale'])
            # Zurueckgeben der vorbereiteten Sale Order Daten
            final_sale_data = extended_data_instance.data

            print(f'Anzahl an Sale-Order Daten nach Aufbereitung: {len(final_sale_data)}')

            # sofern relevante Sale-Daten nach Aufbereitung vorhanden, diese importieren
            if final_sale_data:

                # Uebertragung in CSV/Excel-Dateien
                conv_data_to_csv(final_sale_data, '_work', 'syscara_orders_head')

                conv_data_to_csv_0_header(final_sale_data, "import", 'Sale_Vorgang_Import')

                # Import der neuen Vorgaenge

                if os.path.isfile(os.path.join(BASE_DIR, 'import', 'Sale_Vorgang_Import.csv')):
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'import.bat'), BASE_DIR,
                                                MANDANT, 'Sale_Vorgang_Import', '_syscara_API_Vorgang.BPL',
                                                'Import von Sales-Order Daten', '/NoOKEMail', '', ''], shell=True,
                                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                               encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

                # Loeschen der alten Positionen
                conv_data_to_csv(final_sale_data, 'import', 'delete')

                # Index fuer Input-Column bekommen
                input_column_index = list(final_sale_data[0]).index("Vog.BelegNr") + 1

                if os.path.isfile(os.path.join(BASE_DIR, 'import', 'delete.csv')):
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'deleteDataFromFile.bat'), BASE_DIR,
                                                MANDANT, 'VorgangPosition', str(input_column_index), "BelegNr",
                                                "delete", "import"], shell=True, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

                # Import der Positionen

                for data in final_sale_data:
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'vorgangPositionAdd.bat'), BASE_DIR,
                                                MANDANT, data['Vog.BelegNr'], data['VPO.Mge'], data['VPo.ArtNr'],
                                                'Import Syscara Fahrzeug Auftragsbestaetigungen'], shell=True,
                                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                               encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

        else:
            print('Sale-Order Daten wurden nicht geliefert.')


    def get_sale_seller(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der SALE Verkaeufer Daten
        # ----------------------------------------------------------------------------------------------------------------

        print('Einlesen von Sale Verkaeufer Daten...')

        # Sale Verkaeufer-Dateipfad
        sale_seller_id_file = os.path.join(BASE_DIR, '_work', 'syscara_orders_sellers_ID' + '.csv')

        # Wenn Sale-Verkaeufer-Daten vorhanden, diese behandeln
        if os.path.isfile(sale_seller_id_file):

            print('Sale Verkaeufer Daten wurden gefunden.')

            # Einlesen der SALE Verkaeufer Daten
            df = pd.read_csv(sale_seller_id_file, sep=";", encoding="latin1")
            sale_order_sel_data = df.to_dict(orient='records')

            print(f'Anzahl an Sale Verkaeufer Daten nach Einlesen {len(sale_order_sel_data)}')

            # Filtern von BelegNr und ID -> Daten abfragen anhand von ID und abspeichern
            filtered_order_sel_data = []
            for entry in sale_order_sel_data:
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

            # SALE Verkaeufer Daten auf Vorgang vorbereiten
            extended_data_instance = ExtendData(filtered_order_sel_data, EXT['seller'])

            # Sofern Daten vorhanden, diese nach Import abspeichern und mit ErpAdmin WriteDataFromFile durchfuehren
            final_sale_sel_data = extended_data_instance.data

            print(f'Anzahl an Sale Verkaeufer Daten nach Aufbereitung: {len(final_sale_sel_data)}')

            if final_sale_sel_data:
                conv_data_to_csv(final_sale_sel_data, 'import', 'syscara_sale_order_sellers')

                # Verkaeufer in Vorgang schreiben
                process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'writeDataFromFile.bat'), BASE_DIR,
                                            MANDANT, 'Vorgang', 'BelegNr', 'syscara_sale_order_sellers.csv', 'import',
                                            'Import Syscara Vorgaenge Selektionen'],
                                           shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                           encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()
        else:
            print('Sale Verkaeufer Daten wurden nicht geliefert.')


    def get_sale_selectors(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sale-Order-Selektoren Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['sel']):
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

        # Sale-Order-Selekt. Daten von API abrufen
        if not SYNC_DATE:
            sale_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_order_selector_timestamp)
            print(f'Anzahl an Sale Selektionen Daten nach Abruf: {len(sale_data_list)}')
        else:
            sale_data_list = self.syscara_manager.get_sale_order_data_by_date(SYNC_DATE)

        # Wenn Daten geliefert wurden:
        if sale_data_list:

            print('Sale Selektoren Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Sale-Selektoren Daten init.
            extractor = ExtractAttributes(ATTR['sel'])

            # Filtern der Sale-Selekt. Daten per Datum
            extr_sale_data = extractor.extract_attributes(sale_data_list)

            # Erste Aufbereitung der Selektoren Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_sale_data, ATTR['sel'])

            proc_order_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_order_data, EXT['sel'])

            # Einlesen der vorbereiteten Daten
            final_sale_selec_data = extended_data_instance.data

            print(f'Anzahl an Sale Selektionen Daten nach Aufbereitung: {len(final_sale_selec_data)}')

            if final_sale_selec_data:
                # Import
                conv_data_to_csv(final_sale_selec_data, 'import', 'syscara_orders_sel')

                # Selektionen in Vorgang schreiben
                process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'writeDataFromFile.bat'), BASE_DIR,
                                            MANDANT, 'Vorgang', 'BelegNr', 'syscara_orders_sel.csv', 'import',
                                            'Import Syscara Vorgaenge Selektionen'],
                                           shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                           encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()

        else:
            print('Sale Selekt. Daten wurden nicht geliefert.')


    def get_sale_disc(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sale Order Rabatt Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['disc']):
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

        # Sale-Order-Rabatt Daten von API abrufen
        if not SYNC_DATE:
            sale_disc_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_order_disc_timestamp)
            print(f'Anzahl an Sale Rabtt Daten nach Abruf: {len(sale_disc_data_list)}')
        else:
            sale_disc_data_list = self.syscara_manager.get_sale_order_data_by_date(SYNC_DATE)

        # Wenn Rabatt-Daten geliefert wurden, diese behandeln
        if sale_disc_data_list:

            print('Sale Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Initialisieren der Extraktor-Klasse mit entspr. Config
            extractor = ExtractAttributes(ATTR['disc'])

            # Filtern der Order Daten per Datum
            extr_sale_disc_data = extractor.extract_attributes(sale_disc_data_list)

            # Erste Aufbereitung der Discount Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_sale_disc_data, ATTR['disc'])

            proc_sale_disc_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_sale_disc_data, EXT['disc'])

            # Einlesen der vorbereiteten Daten
            final_sale_disc_data = extended_data_instance.data

            print(f'Anzahl an Sale Rabatt Daten nach Aufbereitung: {len(final_sale_disc_data)}')

            if final_sale_disc_data:
                conv_data_to_csv(final_sale_disc_data, "import", "syscara_orders_discount")

                # Import des Nachlasses
                if os.path.isfile(os.path.join(BASE_DIR, 'import', 'syscara_orders_discount.csv')):
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'vorgangPositionAddFromFile.bat'),
                                                BASE_DIR, MANDANT, 'syscara_orders_discount', 'import',
                                                'Import Syscara Fahrzeug Auftragsbestaetigungen', '/NoSort',
                                                '', ''], shell=True, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

        else:
            print('Sale Rabatt Daten wurden nicht geliefert')