import json
import os.path
import re
import shutil
import subprocess
import sys
import glob
import time
from datetime import datetime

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

# base directories
ts_dir       = os.path.join(base_dir, 'logs', 'timestamps')
config_dir   = os.path.join(exec_dir, 'config')

#Timestamp
cust_ts = os.path.join(ts_dir, 'customer.txt')
vehicle_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','vehicle_timestamp.txt')
vehicle_doc_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'vehicle_doc_timestamp.txt')
sale_order_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'sale_order_timestamp.txt')
order_seller_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'order_seller_timestamp.txt')
sale_order_selector_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'sale_order_selector_timestamp.txt')
sale_order_disc_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'sale_order_disc_timestamp.txt')
work_order_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','work_order_timestamp.txt')
work_order_equip_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','work_order_equip_timestamp.txt')
work_order_warr_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'work_order_warr_timestamp.txt')

# Datei Config-Paths
attr_customer_file_path = os.path.join(exec_dir, 'config', 'attributes_customer.json')
attr_vehicle_file_path = os.path.join(exec_dir, 'config', 'attributes_vehicle.json')
attr_vehicle_doc_file_path = os.path.join(exec_dir, 'config', 'attributes_vehicle_doc.json')
attr_sale_order_file_path = os.path.join(exec_dir, 'config', 'attributes_sale_order.json')
attr_sale_order_selector_file_path = os.path.join(exec_dir, 'config', 'attributes_sale_order_selector.json')
attr_sale_order_disc_file_path = os.path.join(exec_dir, 'config', 'attributes_sale_order_disc.json')
attr_work_order_file_path = os.path.join(exec_dir, 'config', 'attributes_work_order.json')
attr_work_order_equip_file_path = os.path.join(exec_dir, 'config', 'attributes_work_order_equip.json')
attr_work_order_position_file_path = os.path.join(exec_dir, 'config', 'attributes_work_order_position.json')
attr_work_order_position_id_file_path = os.path.join(exec_dir, 'config', 'attributes_work_order_position_id.json')

extend_customer_data_file_path = os.path.join(exec_dir, 'config', 'extend_customer_data.json')
extend_vehicle_data_file_path = os.path.join(exec_dir, 'config', 'extend_vehicle_data.json')
extend_order_seller_data_file_path = os.path.join(exec_dir, 'config', 'extend_order_seller_data.json')
extend_order_data_file_path = os.path.join(exec_dir, 'config', 'extend_sale_order_data.json')
extend_order_selector_data_file_path = os.path.join(exec_dir, 'config', 'extend_sale_order_selector_data.json')
extend_order_disc_data_file_path = os.path.join(exec_dir, 'config', 'extend_sale_order_disc_data.json')
extend_work_data_file_path = os.path.join(exec_dir, 'config', 'extend_work_order_data.json')
extend_work_equip_data_file_path = os.path.join(exec_dir, 'config', 'extend_work_order_equip_data.json')
extend_work_position_data_file_path = os.path.join(exec_dir, 'config', 'extend_work_order_position_data.json')
extend_work_position_id_data_file_path = os.path.join(exec_dir, 'config', 'extend_work_order_position_id_data.json')

# Konstanten-Config
constants_config_file_path = os.path.join(exec_dir,'config','constants_config.json')

# Haupt-Config
config_file_path = os.path.join(exec_dir, 'config', 'config.json')

# Liste der config-paths zum ueberpruefen
path_list = [attr_customer_file_path, attr_vehicle_file_path, attr_vehicle_doc_file_path,
             attr_sale_order_file_path, attr_sale_order_disc_file_path, attr_work_order_file_path,
             attr_sale_order_selector_file_path, attr_work_order_equip_file_path, attr_work_order_position_file_path,
             attr_work_order_position_id_file_path, extend_customer_data_file_path, extend_vehicle_data_file_path,
             extend_order_data_file_path, extend_order_seller_data_file_path, extend_order_selector_data_file_path,
             extend_order_disc_data_file_path, extend_work_data_file_path, extend_work_equip_data_file_path,
             extend_work_position_data_file_path, constants_config_file_path,
             extend_work_position_id_data_file_path]
try:
    if os.path.isfile(config_file_path):
        with open(config_file_path, 'r') as config:
            config_data = json.load(config)
            if 'mandant' in config_data:
                if 'BP_Mandant' in config_data['mandant']:
                    MANDANT = config_data['mandant']['BP_Mandant']
                else:
                    raise KeyError('BP_Mandant')
            else:
                raise KeyError('mandant')

    else:
        raise FileNotFoundError(config_file_path)

except KeyError as e:
    print(f'The attribute {e} is missing.')
    print(f'Please check your Main-Config: {config_file_path}')
    sys.exit(1)
except FileNotFoundError as e:
    print(f'The Main-Config couldnt be found or is missing.')
    print(f"Please verify that {config_file_path} exists.")
    sys.exit(1)


counter = 0

isFirst = True

if __name__ == "__main__":

    while counter < 2:

        start = time.perf_counter()

        # Initialisierung des SysCaraConnector fuer die Verbindung zum System
        syscara_service = SysCaraService()

        # Initialisierung des SysCaraManager-Objekts zum Abrufen von Kundendaten aus Bestellungen
        syscara_manager = SysCaraManager(syscara_service)

        #Auf Existenz der Config-Files ueberpruefen
        config_is_present(path_list)

        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Kundendaten
        # ----------------------------------------------------------------------------------------------------------------

        # Customer-Timestamp einlesen und ueberschreiben
        try:
            # Timestamp file vorhanden?
            is_timestamp_file_present(cust_ts)

            now = datetime.now()
            with open(cust_ts, 'r') as timestamp_file:
                prev_customer_timestamp = timestamp_file.read().strip()

            with open(cust_ts, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Kunden Daten...')

        # Erhalten der Kundendaten basierend auf dem angegebenen Datum
        cust_data_list = syscara_manager.get_customer_data_from_orders(prev_customer_timestamp)

        # Wenn Daten vorhanden, dann fortfahren
        if cust_data_list:

            print('Kunden Daten wurden gefunden, starte Aufbereitung und Import...')

            #ExtractAttributes-Objekt auf Kundendaten init.
            extractor = ExtractAttributes(attr_customer_file_path)

            # Relevante Kundendaten filtern
            extr_cust_data = extractor.extract_attributes(cust_data_list)

            # ----------------------------------------------------------------------------------------------------------------
            # Aufbereiten der Kundendaten
            # ----------------------------------------------------------------------------------------------------------------

            # Buildcore-Objekt auf Kundendaten init.
            BuildCoreData_instance = BuildCoreData(extr_cust_data, attr_customer_file_path)

            # Erste Anpassung und Konkatenierung der Kundendaten
            proc_cust_data = BuildCoreData_instance.processed_data

            # Ext_Data-Objekt auf Kundendaten init.
            extended_data_instance = ExtendData(proc_cust_data, extend_customer_data_file_path)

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


        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Fahrzeugdaten
        # ----------------------------------------------------------------------------------------------------------------

        # Fahrzeug-Timestamp einlesen und ueberschreiben
        try:
            # Timestamp file vorhanden?
            is_timestamp_file_present(vehicle_timestamp_path)

            now = datetime.now()
            with open(vehicle_timestamp_path, 'r') as timestamp_file:
                prev_vehicle_timestamp = timestamp_file.read().strip()

            with open(vehicle_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Fahrzeug Daten...')

        # API-Abruf von Fahrzeug-Daten
        vehicle_data_list = syscara_manager.get_vehicle_data_by_date(prev_vehicle_timestamp)

        # Wenn Fahrzeug-Daten vorhanden:
        if vehicle_data_list:

            print('Fahrzeug Daten wurden gefunden, starte Aufbereitung und Import...')

            #ExtractAttributes-Objekt auf Fahrzeugdaten init.
            extractor = ExtractAttributes(attr_vehicle_file_path)

            # Fahrzeugdaten auf rel. Attr. filtern
            extr_veh_data = extractor.extract_attributes(vehicle_data_list)

            # ----------------------------------------------------------------------------------------------------------------
            # Aufbereiten der Fahrzeugdaten
            # ----------------------------------------------------------------------------------------------------------------

            # Instanziieren eines Buildcore-Objekts auf Fahrzeugdaten
            BuildCoreData_instance = BuildCoreData(extr_veh_data,attr_vehicle_file_path)

            # Erste Anpassung und Konkatenierung der Fahrzeugdaten
            proc_veh_data = BuildCoreData_instance.processed_data

            # Ext_Data-Objekt auf Fahrzeugdaten init.
            extended_data_instance = ExtendData(proc_veh_data, extend_vehicle_data_file_path)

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
            # Timestamp file vorhanden?
            is_timestamp_file_present(vehicle_doc_timestamp_path)

            now = datetime.now()

            with open(vehicle_doc_timestamp_path, 'r') as timestamp_file:
                prev_vehicle_timestamp = timestamp_file.read().strip()

            with open(vehicle_doc_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Fahrzeug-Dokument Daten...')

        # API-Abruf der Fahrzeug_Dok. Daten
        vehicle_doc_data_list = syscara_manager.get_vehicle_doc_data_by_date(prev_vehicle_timestamp)

        #sofern Fahrzeug_Dok. Daten vorhanden:
        if vehicle_doc_data_list:

            print('Fahrzeug-Dokument Daten wurden gefunden, starte Aufbereitung und Import...')

            #ExtractAttributes-Objekt auf Fahrzeug_Dok. Daten init.
            extractor = ExtractAttributes(attr_vehicle_doc_file_path)

            # Erhalten der Fahrzeug-Dokumente per Fahrzeug-ID
            extr_veh_doc_data = extractor.extract_attributes(vehicle_doc_data_list)

            # Instanziieren eines Buildcore-Objekts auf Fahrzeug_Dok. Daten
            BuildCoreData_instance = BuildCoreData(extr_veh_doc_data,attr_vehicle_doc_file_path)

            # Aufbereitete Fahrzeug_Dok. Daten zurueckgeben
            proc_veh_doc_data = BuildCoreData_instance.processed_data

            # Erhalten der Fahrzeug-Dokument-Dateien sofern vorhanden und Import der Dateien
            for vehicle_data in proc_veh_doc_data:
                # Abrufen der Datei-Daten
                b64_data = syscara_manager.get_vehicle_doc_file_by_id(vehicle_data['ID'])

                # Sofern vorhanden, Dateien  einfuegen
                if b64_data:
                    conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'], 'files')

                    # Import der Fahrzeug-Dokument-Dateien
                    filename = vehicle_data['name'] + vehicle_data['type']

                    process = subprocess.Popen(
                        [os.path.join(base_dir, 'erpadmin', 'InsertDocument.bat'), base_dir, MANDANT,
                        vehicle_data['vehicle_id'], 'Artikel', f'/Von:{vehicle_data['vehicle_id']}',
                        f'/Bis:{vehicle_data['vehicle_id']}', '/DELETE', 'Fahrzeug', filename, 'files'],
                        shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()


            files = glob.glob(os.path.join(base_dir, 'files','*'))
            for f in files:
                os.remove(f)

        else:
            print('Fahrzeug-Dokument Daten wurden nicht geliefert.')


        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sales-Order-Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            # Timestamp file vorhanden?
            is_timestamp_file_present(sale_order_timestamp_path)

            now = datetime.now()

            with open(sale_order_timestamp_path, 'r') as timestamp_file:
                prev_order_timestamp = timestamp_file.read().strip()

            with open(sale_order_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale-Order-Daten...')

        # Erhalten der Sale-Order-Daten entspr. des Datums
        sale_order_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_timestamp)

        # Wenn Daten vorhanden:
        if sale_order_data_list:

            print('Sale-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extract-Attributes-Objekt auf Sale Order Daten init.
            extractor = ExtractAttributes(attr_sale_order_file_path)

            # Filtern der Sale Order Attr.
            extr_sale_data = extractor.extract_attributes(sale_order_data_list)

            # Erste Anpassungen u. Konkatenierung der Sale-Daten
            BuildCoreData_instance = BuildCoreData(extr_sale_data, attr_sale_order_file_path)

            processed_sale_data = BuildCoreData_instance.processed_data

            # Aufbereitung der Sale-Daten
            extended_data_instance = ExtendData(processed_sale_data,extend_order_data_file_path)

            # Zurueckgeben der vorbereiteten Sale Order Daten
            final_sale_data = extended_data_instance.data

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

        try:
            # Timestamp file vorhanden?
            is_timestamp_file_present(order_seller_timestamp_path)

            now = datetime.now()

            with open(order_seller_timestamp_path, 'r') as timestamp_file:
                prev_order_sel_timestamp = timestamp_file.read().strip()

            with open(order_seller_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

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
            extended_data_instance = ExtendData(filtered_order_sel_data,extend_order_seller_data_file_path)

            # Sofern Daten vorhanden, diese nach Import abspeichern und mit ErpAdmin WriteDataFromFile durchfuehren
            final_sale_order_sel_data = extended_data_instance.data
            if final_sale_order_sel_data:
                conv_data_to_csv(final_sale_order_sel_data,'import', 'syscara_sale_order_sellers')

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
            # Timestamp file vorhanden?
            is_timestamp_file_present(sale_order_selector_timestamp_path)

            now = datetime.now()

            with open(sale_order_selector_timestamp_path, 'r') as timestamp_file:
                prev_order_selector_timestamp = timestamp_file.read().strip()

            with open(sale_order_selector_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale Selektoren Daten...')

        # Sale-Order-Selekt. Daten von API abrufen
        sale_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_selector_timestamp)

        # Wenn Daten geliefert wurden:
        if sale_data_list:

            print('Sale Selektoren Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Sale-Selektoren Daten init.
            extractor = ExtractAttributes(attr_sale_order_selector_file_path)

            # Filtern der Sale-Selekt. Daten per Datum
            extr_sale_data = extractor.extract_attributes(sale_data_list)

            # Erste Aufbereitung der Selektoren Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_sale_data,attr_sale_order_selector_file_path)

            proc_order_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_order_data, extend_order_selector_data_file_path)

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
            # Timestamp file vorhanden?
            is_timestamp_file_present(sale_order_disc_timestamp_path)

            now = datetime.now()

            with open(sale_order_disc_timestamp_path, 'r') as timestamp_file:
                prev_order_disc_timestamp = timestamp_file.read().strip()

            with open(sale_order_disc_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale Rabatt-Daten...')

        # Sale-Order-Rabatt Daten von API abrufen
        sale_order_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_disc_timestamp)

        # Wenn Rabatt-Daten geliefert wurden, diese behandeln
        if sale_order_data_list:

            print('Sale Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Initialisieren der Extraktor-Klasse mit entspr. Config
            extractor = ExtractAttributes(attr_sale_order_disc_file_path)

            # Filtern der Order Daten per Datum
            extr_sale_disc_data = extractor.extract_attributes(sale_order_data_list)

            # Erste Aufbereitung der Discount Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_sale_disc_data, attr_sale_order_disc_file_path)

            proc_sale_disc_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_sale_disc_data, extend_order_disc_data_file_path)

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


        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Work-Order-Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            # Timestamp file vorhanden?
            is_timestamp_file_present(work_order_timestamp_path)

            now = datetime.now()

            with open(work_order_timestamp_path, 'r') as timestamp_file:
                prev_work_order_timestamp = timestamp_file.read().strip()

            with open(work_order_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Work-Order-Daten...')

        # Work-Order-Daten von API abrufen
        work_order_data_list = syscara_manager.get_work_order_data_by_date(prev_work_order_timestamp)

        # Wenn Daten geliefert wurden, diese behandeln
        if work_order_data_list:

            print('Work-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work-Order-Daten init.
            extractor = ExtractAttributes(attr_work_order_file_path)

            # Filtern der Work-Order Daten auf rel. Attr.
            extr_work_order_data = extractor.extract_attributes(work_order_data_list)

            # Erste Aufbereitung der Work-Order Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_order_data, attr_work_order_file_path)

            proc_work_order_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_order_data, extend_work_data_file_path)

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
            # Timestamp file vorhanden?
            is_timestamp_file_present(order_seller_timestamp_path)

            now = datetime.now()

            with open(order_seller_timestamp_path, 'r') as timestamp_file:
                prev_order_sel_timestamp = timestamp_file.read().strip()

            with open(order_seller_timestamp_path, "w") as timestamp_file:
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
            extended_data_instance = ExtendData(filtered_order_sel_data, extend_order_seller_data_file_path)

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
            # Timestamp file vorhanden?
            is_timestamp_file_present(work_order_equip_timestamp_path)

            now = datetime.now()

            with open(work_order_equip_timestamp_path, 'r') as timestamp_file:
                prev_work_order_equip_timestamp = timestamp_file.read().strip()

            with open(work_order_equip_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Work Ausruestung Daten...')

        # Work-Order-Ausruestung Daten von API abrufen
        work_order_data_list = syscara_manager.get_work_order_data_by_date(prev_work_order_equip_timestamp)

        if work_order_data_list:

            print('Work Ausruestung Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work_Ausruestung Daten init.
            extractor = ExtractAttributes(attr_work_order_equip_file_path)

            # Work Ausruestung Attribute filtern
            extr_work_equip_data = extractor.extract_attributes(work_order_data_list)

            # Erste Aufbereitung der Work Ausruestung Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_equip_data, attr_work_order_equip_file_path)

            proc_work_equip_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_equip_data, extend_work_equip_data_file_path)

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
            # Timestamp file vorhanden?
            is_timestamp_file_present(work_order_warr_timestamp_path)

            now = datetime.now()

            with open(work_order_warr_timestamp_path, 'r') as timestamp_file:
                prev_work_order_equip_timestamp = timestamp_file.read().strip()

            with open(work_order_warr_timestamp_path, "w") as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf der Work Rabatt Daten')

        # Work-Order-Rabatt Daten von API abrufen
        work_order_data_list = syscara_manager.get_work_order_data_by_date(prev_work_order_equip_timestamp)

        # Wenn Daten gefunden wurden, diese behandeln
        if work_order_data_list:

            print('Work Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            # Extrakt-Attributes-Objekt auf Work Rabatt Daten init.
            extractor = ExtractAttributes(attr_work_order_position_file_path)

            # Work-Rabatt Daten filtern
            extr_work_warr_data = extractor.extract_attributes(work_order_data_list)

            # Erste Aufbereitung der Work-Order-Warranty Daten (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_warr_data, attr_work_order_position_file_path)

            proc_work_warr_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_warr_data, extend_work_position_data_file_path)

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
            extractor = ExtractAttributes(attr_work_order_position_id_file_path)

            extr_work_pos_data = extractor.extract_attributes(work_order_list)

            # Aufbereitung der Work-Bestellungen (concats)
            BuildCoreData_instance = BuildCoreData(extr_work_pos_data, attr_work_order_position_id_file_path)

            proc_work_pos_data = BuildCoreData_instance.processed_data

            # Weitere Aufbereitung und Manipulierung der Daten
            extended_data_instance = ExtendData(proc_work_pos_data, extend_work_position_id_data_file_path)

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

        if isFirst:
            isFirst = False
            elapsed = end - start  # elapsed time in seconds (float)

            minutes = int(elapsed // 60)
            seconds = elapsed % 60  # remainder in seconds, may be fractional

            print(f"Round 1 took: {minutes} minute(s) and {seconds:.3f} second(s)")
        else:
            elapsed = end - start  # elapsed time in seconds (float)

            minutes = int(elapsed // 60)
            seconds = elapsed % 60  # remainder in seconds, may be fractional

            print(f"Round 2 took: {minutes} minute(s) and {seconds:.3f} second(s)")
