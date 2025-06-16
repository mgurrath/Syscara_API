import json
import os.path
import re
import shutil
import subprocess
import sys
import glob
import time
from datetime import datetime
from utils.paths import TS, ATTR, EXT, CONST_PATH, PATH_LIST, CONFIG_PATH

import pandas as pd

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from utils.config_checker import config_is_present
from utils.convert_2_file import conv_csv_to_xlsx, conv_data_to_csv, conv_b64_to_image_file, conv_data_to_csv_0_header, \
    conv_data_to_lock_file
from utils.helper import is_timestamp_file_present
from service.syscara_service import SysCaraService
from manager.syscara_manager import SysCaraManager
from data_processing.extract_attributes import ExtractAttributes

# Runtime in Editor oder EXE
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    base_dir = sys._MEIPASS
    exec_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    exec_dir = os.path.dirname(os.path.abspath(__file__))

try:
    if os.path.isfile(CONFIG_PATH):
        with open(CONFIG_PATH, 'r') as config:
            config_data = json.load(config)
            if 'mandant' in config_data:
                if 'BP_Mandant' in config_data['mandant']:
                    MANDANT = config_data['mandant']['BP_Mandant']
                else:
                    raise KeyError('BP_Mandant')
                if 'BP_LOOP' in config_data['mandant']:
                    BP_LOOP = config_data['mandant']['BP_LOOP']
                    if BP_LOOP == 'FALSCH' or BP_LOOP == 'FALSE':
                        BP_LOOP = False
                else:
                    BP_LOOP = False
                if 'SYNC_DATE' in config_data['mandant']:
                    SYNC_DATE = config_data['mandant']['SYNC_DATE']
                    if SYNC_DATE == 'None':
                        SYNC_DATE = None
                else:
                    SYNC_DATE = None
            else:
                raise KeyError('mandant')

    else:
        raise FileNotFoundError(CONFIG_PATH)

except KeyError as e:
    print(f'The attribute {e} is missing.')
    print(f'Please check your Main-Config: {CONFIG_PATH}')
    sys.exit(1)
except FileNotFoundError as e:
    print(f'The Main-Config couldnt be found or is missing.')
    print(f"Please verify that the config at {CONFIG_PATH} exists.")
    sys.exit(1)


counter = 0

isLoop = True

if __name__ == "__main__":
    while isLoop:
        # auf Loop ueberpruefen
        if not BP_LOOP:
            isLoop = False

        start = time.perf_counter()

        # Initialisierung des SysCaraConnector fuer die Verbindung zum System
        syscara_service = SysCaraService()

        # Initialisierung des SysCaraManager-Objekts zum Abrufen von Kundendaten aus Bestellungen
        syscara_manager = SysCaraManager(syscara_service)

        #Auf Existenz der Config-Files ueberpruefen
        config_is_present(PATH_LIST)

        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Kundendaten
        # ----------------------------------------------------------------------------------------------------------------

        # Customer-Timestamp einlesen und ueberschreiben
        try:

            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['cust']):
                prev_customer_timestamp = ''
            else:
                with open(TS['cust'], 'r') as timestamp_file:
                    prev_customer_timestamp = timestamp_file.read().strip()

            with open(TS['cust'], "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Kunden Daten...')

        # Erhalten der Kundendaten basierend auf dem angegebenen Datum
        if not SYNC_DATE:
            cust_data_list = syscara_manager.get_customer_data_from_orders(prev_customer_timestamp)
        else:
            cust_data_list = syscara_manager.get_customer_data_from_orders(SYNC_DATE)


        # Wenn Daten vorhanden, dann fortfahren
        if cust_data_list:

            print('Kunden Daten wurden gefunden, starte Aufbereitung und Import...')

            #ExtractAttributes-Objekt auf Kundendaten init.
            extractor = ExtractAttributes(ATTR['cust'])

            # Relevante Kundendaten filtern
            extr_cust_data = extractor.extract_attributes(cust_data_list)

            # ----------------------------------------------------------------------------------------------------------------
            # Aufbereiten der Kundendaten
            # ----------------------------------------------------------------------------------------------------------------

            # Buildcore-Objekt auf Kundendaten init.
            BuildCoreData_instance = BuildCoreData(extr_cust_data, ATTR['cust'])

            # Erste Anpassung und Konkatenierung der Kundendaten
            proc_cust_data = BuildCoreData_instance.processed_data

            # Ext_Data-Objekt auf Kundendaten init.
            extended_data_instance = ExtendData(proc_cust_data, EXT['cust'])

            # Aufbereitete Kundendaten zurueckgeben
            final_cust_data = extended_data_instance.data

            # sofern Kundendaten vorhanden, diese importieren
            if final_cust_data:

                # Abspeichern der Kunden-Daten in CSV
                conv_data_to_csv_0_header(final_cust_data,'import','syscara_customers_data_import')

                # Abspeichern der Daten in XLSX
                conv_csv_to_xlsx('import','syscara_customers_data_import',
                                 'syscara_customers_data_import')

                if os.path.isfile(os.path.join(base_dir,'import','syscara_customers_data_import.csv')):
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir,MANDANT,
                              'syscara_customers_data_import', '_syscara_Adressen.BPL', 'Import Syscara Adressen',
                              '/NoFileNotExistError', '/NoLockError', ''], shell=True, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()
        else:
            print('Kunden Daten wurden nicht geliefert.')


        end = time.perf_counter()

        elapsed = end - start  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"Customer took: {minutes} minute(s) and {seconds:.3f} second(s)")

        start = time.perf_counter()
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Fahrzeugdaten
        # ----------------------------------------------------------------------------------------------------------------

        # Fahrzeug-Timestamp einlesen und ueberschreiben
        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['veh']):
                prev_vehicle_timestamp = ''
            else:
                with open(TS['veh'], 'r') as timestamp_file:
                    prev_vehicle_timestamp = timestamp_file.read().strip()

            with open(TS['veh'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Fahrzeug Daten...')

        # API-Abruf von Fahrzeug-Daten
        if not SYNC_DATE:
            vehicle_data_list = syscara_manager.get_vehicle_data_by_date(prev_vehicle_timestamp)
        else:
            vehicle_data_list = syscara_manager.get_vehicle_data_by_date(SYNC_DATE)

        # Wenn Fahrzeug-Daten vorhanden:
        if vehicle_data_list:

            print('Fahrzeug Daten wurden gefunden, starte Aufbereitung und Import...')

            #ExtractAttributes-Objekt auf Fahrzeugdaten init.
            extractor = ExtractAttributes(ATTR['veh'])

            # Fahrzeugdaten auf rel. Attr. filtern
            extr_veh_data = extractor.extract_attributes(vehicle_data_list)

            # ----------------------------------------------------------------------------------------------------------------
            # Aufbereiten der Fahrzeugdaten
            # ----------------------------------------------------------------------------------------------------------------

            # Instanziieren eines Buildcore-Objekts auf Fahrzeugdaten
            BuildCoreData_instance = BuildCoreData(extr_veh_data,ATTR['veh'])

            # Erste Anpassung und Konkatenierung der Fahrzeugdaten
            proc_veh_data = BuildCoreData_instance.processed_data

            # Ext_Data-Objekt auf Fahrzeugdaten init.
            extended_data_instance = ExtendData(proc_veh_data, EXT['veh'])

            # Aufbereitete Fahrzeugdaten zurueckgeben
            final_veh_data = extended_data_instance.data

            # sofern Fahrzeugdaten nach Aufbereiung vorhanden, diese importieren
            if final_veh_data:

                # Abpeichern der Daten in CSV
                conv_data_to_csv_0_header(final_veh_data,'import','vehicle_data_import')

                # Abspeichern der Daten in XLSX
                conv_csv_to_xlsx('import',"vehicle_data_import",'vehicle_data_import')

                if os.path.isfile(os.path.join(base_dir,'import','vehicle_data_import.csv')):
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir,MANDANT,
                              'vehicle_data_import', '_syscara_Fahrzeugliste_api.BPL', 'Import Syscara Fahrzeuge', '/NoOKEMail',
                              '/NoLockError', ''], shell=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()
        else:
            print('Fahrzeug Daten wurden nicht geliefert.')
        

        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Fahrzeug-Dokument-Dateien
        # ----------------------------------------------------------------------------------------------------------------

        # Fahrzeug-Dokument-Timestamp einlesen und ueberschreiben
        try:
            now = datetime.now()

            # Timestamp file vorhanden?
            if not is_timestamp_file_present(TS['veh_doc']):
                prev_veh_doc_timestamp = ''
            else:
                with open(TS['veh_doc'], 'r') as timestamp_file:
                    prev_veh_doc_timestamp = timestamp_file.read().strip()

            with open(TS['veh_doc'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Fahrzeug-Dokument Daten...')

        # API-Abruf der Fahrzeug_Dok. Daten
        if not SYNC_DATE:
            vehicle_doc_data_list = syscara_manager.get_vehicle_doc_data_by_date(prev_veh_doc_timestamp)
        else:
            vehicle_doc_data_list = syscara_manager.get_vehicle_doc_data_by_date(SYNC_DATE)

        #sofern Fahrzeug_Dok. Daten vorhanden:
        if vehicle_doc_data_list:

            print('Fahrzeug-Dokument Daten wurden gefunden, starte Aufbereitung und Import...')

            #ExtractAttributes-Objekt auf Fahrzeug_Dok. Daten init.
            extractor = ExtractAttributes(ATTR['veh_doc'])

            # Erhalten der Fahrzeug-Dokumente per Fahrzeug-ID
            extr_veh_doc_data = extractor.extract_attributes(vehicle_doc_data_list)

            # Instanziieren eines Buildcore-Objekts auf Fahrzeug_Dok. Daten
            BuildCoreData_instance = BuildCoreData(extr_veh_doc_data,ATTR['veh_doc'])

            # Aufbereitete Fahrzeug_Dok. Daten zurueckgeben
            proc_veh_doc_data = BuildCoreData_instance.processed_data

            conv_data_to_csv(proc_veh_doc_data, '_work', 'currentFile')

            # Erhalten der Fahrzeug-Dokument-Dateien sofern vorhanden und Import der Dateien
            for vehicle_data in proc_veh_doc_data:
                if vehicle_data['date']:

                    # darauf pruefen, ob Dokument seit letztem Zeitpunkt, veraendert wurden
                    doc_date = str(vehicle_data['date']).split('T')[0]

                    if doc_date >= prev_veh_doc_timestamp:

                        # Abrufen der Datei-Daten
                        b64_data = syscara_manager.get_vehicle_doc_file_by_id(vehicle_data['ID'])

                        # Sofern vorhanden, Dateien  einfuegen
                        if b64_data:
                            conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'],'files')

                            # Import der Fahrzeug-Dokument-Dateien
                            filename = vehicle_data['name'] + vehicle_data['type']

                            process = subprocess.Popen(
                                [os.path.join(base_dir, 'erpadmin', 'InsertDocument.bat'), base_dir, MANDANT,
                                vehicle_data['vehicle_id'], 'Artikel', f'/Von:{vehicle_data['vehicle_id']}',
                                f'/Bis:{vehicle_data['vehicle_id']}', '/DELETE', 'Fahrzeug', filename, 'files'],
                                shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,encoding="latin1")

                            stdout, stderr = process.communicate()
                            process.wait()


            files = glob.glob(os.path.join(base_dir, 'files','*'))
            for f in files:
                os.remove(f)

        else:
            print('Fahrzeug-Dokument Daten wurden nicht geliefert.')


        end = time.perf_counter()

        elapsed = end - start  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"Vehicles took: {minutes} minute(s) and {seconds:.3f} second(s)")

        start = time.perf_counter()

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


        substart = time.perf_counter()

        # Erhalten der Sale-Order-Daten entspr. des Datums
        if not SYNC_DATE:
            sale_order_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_timestamp)
        else:
            sale_order_data_list = syscara_manager.get_sale_order_data_by_date(SYNC_DATE)

        subend = time.perf_counter()

        subellaps = subend - substart

        minutes = int(subellaps // 60)
        seconds = subellaps % 60  # remainder in seconds, may be fractional

        print(f"API-Abruf took: {minutes} minute(s) and {seconds:.3f} second(s)")

        print(f'Anzahl an Sale-Bestellungen: {len(sale_order_data_list)}')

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
            extended_data_instance = ExtendData(processed_sale_data,EXT['sale'])
            # Zurueckgeben der vorbereiteten Sale Order Daten
            final_sale_data = extended_data_instance.data

            print(f'Anzahl nach Aufbereitung: {len(final_sale_data)}')

            # sofern relevante Sale-Daten nach Aufbereitung vorhanden, diese importieren
            if final_sale_data:

                # Uebertragung in CSV/Excel-Dateien
                conv_data_to_csv(final_sale_data, '_work', 'syscara_orders_head')

                conv_data_to_csv_0_header(final_sale_data,"import", 'Sale_Vorgang_Import')

                # Import der neuen Vorgaenge

                if os.path.isfile(os.path.join(base_dir,'import','Sale_Vorgang_Import.csv')):
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir,
                                                MANDANT,'Sale_Vorgang_Import','_syscara_API_Vorgang.BPL',
                                                'Import von Sales-Order Daten', '/NoOKEMail','',''], shell=True,
                                               stdout=subprocess.PIPE,stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()


                # Loeschen der alten Positionen
                conv_data_to_csv(final_sale_data, 'import', 'delete')

                # Index fuer Input-Column bekommen
                input_column_index = list(final_sale_data[0]).index("Vog.BelegNr") + 1

                if os.path.isfile(os.path.join(base_dir, 'import', 'delete.csv')):
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'deleteDataFromFile.bat'), base_dir,
                                                MANDANT, 'VorgangPosition', str(input_column_index), "BelegNr",
                                                "delete", "import"], shell=True, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

                # Import der Positionen

                for data in final_sale_data:
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'vorgangPositionAdd.bat'), base_dir,
                                                MANDANT, data['Vog.BelegNr'], data['VPO.Mge'], data['VPo.ArtNr'],
                                                'Import Syscara Fahrzeug Auftragsbestaetigungen'], shell=True,
                                               stdout=subprocess.PIPE,stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

        else:
            print('Sale-Order Daten wurden nicht geliefert.')

        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der SALE Verkaeufer Daten
        # ----------------------------------------------------------------------------------------------------------------

        print('Einlesen von Sale Verkaeufer Daten...')

        # Sale Verkaeufer-Dateipfad
        sale_seller_id_file = os.path.join(base_dir, '_work', 'syscara_orders_sellers_ID' + '.csv')

        # Wenn Sale-Verkaeufer-Daten vorhanden, diese behandeln
        if os.path.isfile(sale_seller_id_file):

            print('Sale Verkaeufer Daten wurden gefunden.')

            # Einlesen der SALE Verkaeufer Daten
            df = pd.read_csv(sale_seller_id_file, sep=";", encoding="latin1")
            sale_order_sel_data = df.to_dict(orient='records')

            # Filtern von BelegNr und ID -> Daten abfragen anhand von ID und abspeichern
            filtered_order_sel_data = []
            for entry in sale_order_sel_data:
                # Pruefen ob BelegNr bereits vorhanden, wenn nicht hinzufuegen
                if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
                    # Belegnr filtern
                    seller_dict = {}
                    seller_dict.update({'BelegNr': entry['Vog.BelegNr']})

                    # Seller-Daten fetchen
                    seller_data = syscara_manager.get_seller_data_by_id(entry['User_Id'])
                    if seller_data:
                        for key, value in seller_data.items():
                            seller_dict.update({'Verk': value['initials']})

                        filtered_order_sel_data.append(seller_dict)

            # SALE Verkaeufer Daten auf Vorgang vorbereiten
            extended_data_instance = ExtendData(filtered_order_sel_data,EXT['seller'])

            # Sofern Daten vorhanden, diese nach Import abspeichern und mit ErpAdmin WriteDataFromFile durchfuehren
            final_sale_sel_data = extended_data_instance.data
            if final_sale_sel_data:
                conv_data_to_csv(final_sale_sel_data,'import', 'syscara_sale_order_sellers')

                # Verkaeufer in Vorgang schreiben
                process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'), base_dir,
                                            MANDANT, 'Vorgang', 'BelegNr', 'syscara_sale_order_sellers.csv', 'import',
                                            'Import Syscara Vorgaenge Selektionen'],
                                            shell=True, stdout=subprocess.PIPE,stderr=subprocess.PIPE, text=True,
                                            encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()
        else:
            print('Sale Verkaeufer Daten wurden nicht geliefert.')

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
            sale_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_selector_timestamp)
        else:
            sale_data_list = syscara_manager.get_sale_order_data_by_date(SYNC_DATE)

        # Wenn Daten geliefert wurden:
        if sale_data_list:

            print('Sale Selektoren Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Sale-Selektoren Daten init.
            extractor = ExtractAttributes(ATTR['sel'])

            # Filtern der Sale-Selekt. Daten per Datum
            extr_sale_data = extractor.extract_attributes(sale_data_list)

            # Erste Aufbereitung der Selektoren Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_sale_data,ATTR['sel'])

            proc_order_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_order_data, EXT['sel'])

            # Einlesen der vorbereiteten Daten
            final_sale_selec_data = extended_data_instance.data

            if final_sale_selec_data:
                # Import
                conv_data_to_csv(final_sale_selec_data,'import','syscara_orders_sel')

                # Selektionen in Vorgang schreiben
                process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'), base_dir,
                                            MANDANT, 'Vorgang', 'BelegNr', 'syscara_orders_sel.csv', 'import',
                                            'Import Syscara Vorgaenge Selektionen'],
                                           shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                           encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()

        else:
            print('Sale Selekt. Daten wurden nicht geliefert.')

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
            sale_disc_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_disc_timestamp)
        else:
            sale_disc_data_list = syscara_manager.get_sale_order_data_by_date(SYNC_DATE)

        # Wenn Rabatt-Daten geliefert wurden, diese behandeln
        if sale_order_data_list:

            print('Sale Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Initialisieren der Extraktor-Klasse mit entspr. Config
            extractor = ExtractAttributes(ATTR['disc'])

            # Filtern der Order Daten per Datum
            extr_sale_disc_data = extractor.extract_attributes(sale_order_data_list)

            # Erste Aufbereitung der Discount Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_sale_disc_data, ATTR['disc'])

            proc_sale_disc_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_sale_disc_data, EXT['disc'])

            # Einlesen der vorbereiteten Daten
            final_sale_disc_data = extended_data_instance.data

            if final_sale_disc_data:
                conv_data_to_csv(final_sale_disc_data,"import", "syscara_orders_discount")

                # Import des Nachlasses
                if os.path.isfile(os.path.join(base_dir, 'import', 'syscara_orders_discount.csv')):
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'vorgangPositionAddFromFile.bat'),
                                                base_dir,MANDANT, 'syscara_orders_discount', 'import',
                                                'Import Syscara Fahrzeug Auftragsbestaetigungen', '/NoSort',
                                                '', ''],shell=True, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

        else:
            print('Sale Rabatt Daten wurden nicht geliefert')

        end = time.perf_counter()

        elapsed = end - start  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"Sale took: {minutes} minute(s) and {seconds:.3f} second(s)")

        start = time.perf_counter()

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
            work_order_data_list = syscara_manager.get_work_order_data_by_date(prev_work_order_timestamp)
        else:
            work_order_data_list = syscara_manager.get_work_order_data_by_date(SYNC_DATE)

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

            conv_data_to_lock_file(work_order_lock_data,'import', 'syscara_work_orders')

            # Import der neuen Vorgaenge
            if os.path.isfile(os.path.join(base_dir, 'import', 'Work_Vorgang_Import.csv')):
                process = subprocess.Popen(
                    [os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir, MANDANT,
                     'Work_Vorgang_Import', '_syscara_API_WORK_Vorgang.BPL', 'Import Syscara Werkstattauftraege',
                     '/NoLockError', '/NoOKEMail', ''], shell=True, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True, encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()

        else:
            print('Work-Order-Daten wurden nicht geliefert')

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

        work_order_seller_file = os.path.join(base_dir, '_work', 'syscara_work_orders_sellers_ID' + '.csv')

        if os.path.isfile(work_order_seller_file):

            print('Work-Verkaeufer Daten wurden gefunden, starte Aufbereitung und Import...')

            # Einlesen der WORK Verkaeuferdaten
            df = pd.read_csv(work_order_seller_file, sep=";", encoding="latin1")
            work_order_sel_data = df.to_dict(orient='records')

            # Filtern von BelegNr und ID -> Daten abfragen anhand von ID und abspeichern
            filtered_order_sel_data = []
            for entry in work_order_sel_data:
                # Pruefen ob BelegNr bereits vorhanden, wenn nicht hinzufuegen
                if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
                    # Belegnr filtern
                    seller_dict = {}
                    seller_dict.update({'BelegNr': entry['Vog.BelegNr']})

                    # Seller-Daten fetchen
                    seller_data = syscara_manager.get_seller_data_by_id(entry['User_Id'])
                    if seller_data:
                        for key, value in seller_data.items():
                            seller_dict.update({'Verk': value['initials']})

                        filtered_order_sel_data.append(seller_dict)

            # Verkaeufer-Daten fuer Vorgang vorbereiten
            extended_data_instance = ExtendData(filtered_order_sel_data, EXT['seller'])

            # Aufbereitete Work_Verkaeufer-Daten zurueckgeben
            final_work_sel_data = extended_data_instance.data

            if final_work_sel_data:
                conv_data_to_csv(final_work_sel_data, 'import', 'syscara_work_order_sellers')

                # Verkaeufer in Vorgang schreiben
                process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'), base_dir,
                                            MANDANT, 'Vorgang', 'BelegNr', 'syscara_work_order_sellers.csv', 'import',
                                            'Import Syscara Vorgaenge Selektionen'],
                                           shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                           encoding="latin1")

                stdout, stderr = process.communicate()
                process.wait()

        else:
            print('Work Verkaeufer Daten wurden nicht gefunden')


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
            work_equip_data_list = syscara_manager.get_work_order_data_by_date(prev_work_equip_timestamp)
        else:
            work_equip_data_list = syscara_manager.get_work_order_data_by_date(SYNC_DATE)

        if work_order_data_list:

            print('Work Ausruestung Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work_Ausruestung Daten init.
            extractor = ExtractAttributes(ATTR['equip'])

            # Work Ausruestung Attribute filtern
            extr_work_equip_data = extractor.extract_attributes(work_order_data_list)

            # Erste Aufbereitung der Work Ausruestung Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_equip_data, ATTR['equip'])

            proc_work_equip_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_equip_data, EXT['equip'])

            # Aufladen der vorbereiteten Ausruestung Daten
            final_work_equip_data = extended_data_instance.data

            # sofern Positionen vorhanden, diese abspeichern und importieren
            if final_work_equip_data:
                conv_data_to_csv(final_work_equip_data,'import','Vorgang_Position_Import')

                # Import der Positionen
                if os.path.isfile(os.path.join(base_dir, 'import', 'Vorgang_Position_Import.csv')):
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'vorgangPositionAddFromFile.bat'),
                                                base_dir,MANDANT, 'Vorgang_Position_Import', 'import',
                                                'Import Syscara Werkstattauftraege Positionen', '/DeletePos',
                                                '/NoSort', '/NoLockError'], shell=True,
                                               stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

                # Pruefen ob Vorgaenge gesperrt werden muessen
                work_lock_file = os.path.join(base_dir, 'import', 'syscara_work_orders.lock')

                file_content = open(work_lock_file, encoding='windows-1252', errors='ignore').read()

                content_is_present = re.search(r'[A-Za-z]', file_content)

                # Vorgaenge sperren
                if os.path.isfile(work_lock_file) and content_is_present:
                    process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'),
                                                base_dir,MANDANT, 'Vorgang', 'BelegNr', 'syscara_work_orders.lock',
                                                'import',
                                                'Import Syscara Werkstattauftraege Positionen'],
                                               shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                               encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

        else:
            print('Work Ausruestung Daten wurden nicht geliefert')


        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Rabatt Daten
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
            work_warr_data_list = syscara_manager.get_work_order_data_by_date(prev_work_warr_timestamp)
        else:
            work_warr_data_list = syscara_manager.get_work_order_data_by_date(SYNC_DATE)

        # Wenn Daten gefunden wurden, diese behandeln
        if work_order_data_list:

            print('Work Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work Rabatt Daten init.
            extractor = ExtractAttributes(ATTR['pos'])

            # Work-Rabatt Daten filtern
            extr_work_warr_data = extractor.extract_attributes(work_order_data_list)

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

                belegNr = order['Vog.BelegNr']
                uid = order['VPo.AuftrNr']

                # Bestellungen abrufen anhand der ID
                order_data = syscara_manager.get_work_order_data_by_id(uid)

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

            if final_work_pos_data:
                conv_data_to_csv_0_header(proc_work_pos_data, 'import',
                                          'syscara_work_orders_warranty_head_import')

                # Import der neuen Vorgaenge
                if os.path.isfile(os.path.join(base_dir, 'import', 'syscara_work_orders_warranty_head_import.csv')):
                    process = subprocess.Popen(
                        [os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir, MANDANT,
                         'syscara_work_orders_warranty_head_import', '_syscara_API_WORK_Vorgang.BPL',
                         'Import Syscara Werkstattauftraege','/NoLockError', '/NoOKEMail', ''],
                        shell=True, stdout=subprocess.PIPE,stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()

                # Import der Positionen
                if os.path.isfile(os.path.join(base_dir, 'import', 'syscara_work_orders_warranty_positions_import.csv')):
                    process = subprocess.Popen(
                        [os.path.join(base_dir, 'erpadmin', 'vorgangPositionAddFromFile.bat'), base_dir,
                         MANDANT, 'syscara_work_orders_warranty_positions_import', 'import',
                         'Import Syscara Werkstattauftraege Positionen', '/DeletePos',
                         '/NoSort', '/NoLockError'], shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True, encoding="latin1")


        else:
            print('Work Rabatt Daten wurden nicht geliefert')


        end = time.perf_counter()

        counter = counter + 1

        elapsed = end - start  # elapsed time in seconds (float)

        minutes = int(elapsed // 60)
        seconds = elapsed % 60  # remainder in seconds, may be fractional

        print(f"Work took: {minutes} minute(s) and {seconds:.3f} second(s)")

