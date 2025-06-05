import json
import os.path
import shutil
import subprocess
import sys
import glob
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

#Timestamp
customer_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','customer_timestamp.txt')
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
extend_order_seller_data_file_path = os.path.join(exec_dir, 'config', 'extend_sale_order_seller_data.json')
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

if __name__ == "__main__":
    # Initialisierung des SysCaraConnector fuer die Verbindung zum System
    syscara_service = SysCaraService()

    # Initialisierung des SysCaraManager-Objekts zum Abrufen von Kundendaten aus Bestellungen
    syscara_manager = SysCaraManager(syscara_service)

    #Auf Existenz der Config-Files ueberpruefen
    config_is_present(path_list)

    '''
    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der Kundendaten
    # ----------------------------------------------------------------------------------------------------------------

    # Customer-Timestamp einlesen und ueberschreiben
    try:
        # Timestamp file vorhanden?
        is_timestamp_file_present(customer_timestamp_path)

        now = datetime.now()
        with open(customer_timestamp_path, 'r') as timestamp_file:
            prev_customer_timestamp = timestamp_file.read().strip()

        with open(customer_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d'))

    except Exception as e:
        print(f'Error at handling timestamp files: {e}')
        sys.exit()

    # Erhalten der Kundendaten basierend auf dem angegebenen Datum
    customer_data_list = syscara_manager.get_customer_data_from_orders(prev_customer_timestamp)

    # Erstellen eines ExtractAttributes-Objekts zum Extrahieren von Attributen
    extractor = ExtractAttributes(attr_customer_file_path)

    customer_data = extractor.extract_attributes(customer_data_list)

    # ----------------------------------------------------------------------------------------------------------------
    # Aufbereiten der Kundendaten
    # ----------------------------------------------------------------------------------------------------------------

    # Instanziieren der Klasse und Verarbeitung der Daten
    BuildCoreData_instance = BuildCoreData(customer_data, attr_customer_file_path)

    processed_customer_data = BuildCoreData_instance.processed_data

    # ----------------------------------------------------------------------------------------------------------------
    # Erweitern der Kundendaten um Konstanten
    # ----------------------------------------------------------------------------------------------------------------

    # Annahme: extend_data ist eine Instanz von ExtendData
    extended_data_instance = ExtendData(processed_customer_data, extend_customer_data_file_path)

    # Daten aus der ExtendData-Instanz extrahieren
    data_for_csv = extended_data_instance.data

    # print(data_for_csv)

    # ----------------------------------------------------------------------------------------------------------------
    # Speichern der Kundendaten als CSV
    # ----------------------------------------------------------------------------------------------------------------

    # Abspeichern der Daten in CSV
    conv_data_to_csv_0_header(data_for_csv,'import','customer_data_import')

    # Abspeichern der Daten in XLSX
    conv_csv_to_xlsx('import','customer_data_import','customer_data_import')
    
    if os.path.isfile(os.path.join(base_dir,'import','customer_data_import.csv')):
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir,MANDANT,
                  'customer_data_import', '_syscara_Adressen.BPL', 'Import Syscara Adressen',
                  '/NoFileNotExistError', '/NoLockError', ''], shell=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()
    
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

    vehicle_data_list = syscara_manager.get_vehicle_data_by_date(prev_vehicle_timestamp)

    # Erstellen eines ExtractAttributes-Objekts zum Extrahieren von Attributen
    extractor = ExtractAttributes(attr_vehicle_file_path)

    vehicle_data = extractor.extract_attributes(vehicle_data_list)

    # ----------------------------------------------------------------------------------------------------------------
    # Aufbereiten der Fahrzeugdaten
    # ----------------------------------------------------------------------------------------------------------------

    # Instanziieren der Klasse und Verarbeitung der Daten
    BuildCoreData_instance = BuildCoreData(vehicle_data,attr_vehicle_file_path)

    processed_vehicle_data = BuildCoreData_instance.processed_data

    # Annahme: extend_data ist eine Instanz von ExtendData
    extended_data_instance = ExtendData(processed_vehicle_data, extend_vehicle_data_file_path)

    data_for_csv = extended_data_instance.data

    # ----------------------------------------------------------------------------------------------------------------
    # Speichern der Fahrzeugdaten als CSV
    # ----------------------------------------------------------------------------------------------------------------

    # Abpeichern der Daten in CSV
    conv_data_to_csv(data_for_csv,'import','vehicle_data_import')

    # Abspeichern der Daten in XLSX
    conv_csv_to_xlsx('import',"vehicle_data_import",'vehicle_data_import')

    if os.path.isfile(os.path.join(base_dir,'import','vehicle_data_import.csv')):
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir,MANDANT,
                  'vehicle_data_import', '_syscara_Fahrzeugliste_api.BPL', 'Import Syscara Fahrzeuge', '/NoOKEMail',
                  '/NoLockError', ''], shell=True, stdout=subprocess.PIPE,
                  stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()

    
    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der Fahrzeug-Dokument-Dateien
    # ----------------------------------------------------------------------------------------------------------------
    
    # Fahrzeug-Dokument-Timestamp einlesen und ueberschreiben
    try:
        # Timestamp file vorhanden?
        is_timestamp_file_present(vehicle_doc_timestamp_path)

        now = datetime.now()
        print(now)
        with open(vehicle_doc_timestamp_path, 'r') as timestamp_file:
            prev_vehicle_timestamp = timestamp_file.read().strip()

        with open(vehicle_doc_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d'))

    except Exception as e:
        print(f'Error at handling timestamp files: {e}')
        sys.exit()

    # Erhalten der Fahrzeug-Dokumente entspr. des Datums
    vehicle_doc_data_list = syscara_manager.get_vehicle_doc_data_by_date(prev_vehicle_timestamp)

    # Initialisieren einer Extraktor-Klasse entsprechend der Config-File
    extractor = ExtractAttributes(attr_vehicle_doc_file_path)

    # Erhalten der Fahrzeug-Dokumente per Fahrzeug-ID
    vehicle_doc_data = extractor.extract_attributes(vehicle_doc_data_list)
    
    # Weiterverarbeitung der Daten und Initialisieren der Klasse
    BuildCoreData_instance = BuildCoreData(vehicle_doc_data,attr_vehicle_doc_file_path)
    
    processed_vehicle_doc_data = BuildCoreData_instance.processed_data

    print(processed_vehicle_doc_data)

    # Erhalten der Fahrzeug-Dokument-Dateien sofern vorhanden und Import der Dateien
    for vehicle_data in processed_vehicle_doc_data:
        # Abrufen der Datei-Daten
        b64_data = syscara_manager.get_vehicle_doc_file_by_id(vehicle_data['ID'])

        # Sofern vorhanden, Dateien  einfuegen
        if b64_data:
            conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'], 'files')

            # Import der Fahrzeug-Dokument-Dateien
            filename = vehicle_data['name'] + vehicle_data['type']

            print(base_dir)
            print(MANDANT)
            print(vehicle_data['vehicle_id'])
            print(filename)

            process = subprocess.Popen(
                [os.path.join(base_dir, 'erpadmin', 'InsertDocument.bat'), base_dir, MANDANT,
                vehicle_data['vehicle_id'], 'Artikel', f'/Von:{vehicle_data['vehicle_id']}',
                f'/Bis:{vehicle_data['vehicle_id']}', '/DELETE', 'Fahrzeug', filename, 'files'],
                shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="latin1")
            
            stdout, stderr = process.communicate()
            process.wait()

    
    
    # Aufraeumen der Files
    files = glob.glob(os.path.join(base_dir, 'files','*'))
    for f in files:
        os.remove(f)

    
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

    # Erhalten der Order-Daten entspr. des Datums
    sale_order_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_timestamp)

    # Initialisieren der Extraktor-Klasse mit entspr. Config
    extractor = ExtractAttributes(attr_sale_order_file_path)

    # Filtern der Order Daten
    sale_order_data = extractor.extract_attributes(sale_order_data_list)

    # Weiterverarbeitung der Daten (concats) und Initialisierung der Klasse
    BuildCoreData_instance = BuildCoreData(sale_order_data, attr_sale_order_file_path)
    
    processed_order_data = BuildCoreData_instance.processed_data
    
    # Weitere Aufbereitung und Manipulierung der Daten
    extended_data_instance = ExtendData(processed_order_data,extend_order_data_file_path)
    
    # Einlesen der vorbereiteten Daten
    data_for_csv = extended_data_instance.data
    
    # Uebertragung in CSV/Excel-Dateien
    conv_data_to_csv(data_for_csv, '_work', 'syscara_orders_head')

    conv_data_to_csv_0_header(data_for_csv,"import", 'Vorgang_Import')

    # Import der neuen Vorgaenge
    
    if os.path.isfile(os.path.join(base_dir,'import','Vorgang_Import.csv')):
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir,
                                    MANDANT,'Vorgang_Import','_syscara_API_Vorgang.BPL',
                                    'Import von Sales-Order Daten', '/NoOKEMail','',''], shell=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()
    

    # Loeschen der alten Positionen
    conv_data_to_csv(data_for_csv, 'import', 'delete')

    # Index fuer Input-Column bekommen
    input_column_index = list(data_for_csv[0]).index("Vog.BelegNr") + 1

    if os.path.isfile(os.path.join(base_dir, 'import', 'delete.csv')):
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'deleteDataFromFile.bat'), base_dir,
                                    MANDANT, 'VorgangPosition', str(input_column_index), "BelegNr", 
                                    "delete", "import"], shell=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()

    # Import der Positionen

    for data in data_for_csv:
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'vorgangPositionAdd.bat'), base_dir,
                                    MANDANT, data['Vog.BelegNr'], data['VPO.Mge'], data['VPo.ArtNr'], 
                                    'Import Syscara Fahrzeug Auftragsbestaetigungen'], shell=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()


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

    # Einlesen der Sale-Order-Verkaeufer Daten
    df = pd.read_csv(os.path.join(base_dir, '_work', 'syscara_orders_sellers_ID' + '.csv'), sep=";", encoding="latin1")
    order_seller_data = df.to_dict(orient='records')

    # Filtern von BelegNr und ID -> Daten abfragen anhand von ID und abspeichern
    filtered_order_sel_data = []
    for entry in order_seller_data:
        # Pruefen ob BelegNr bereits vorhanden, wenn nicht hinzufuegen
        if not any(d['Vog.BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
            # Belegnr filtern
            tmp_dict = {}
            tmp_dict.update({'Vog.BelegNr': entry['Vog.BelegNr']})

            # Seller-Daten fetchen
            seller_data = syscara_manager.get_seller_data_by_id(entry['User_Id'])
            if seller_data:
                for key, value in seller_data.items():
                    tmp_dict.update({'Verk': value['initials']})
            else:
                tmp_dict.update({'Verk': ''})

            filtered_order_sel_data.append(tmp_dict)

    # Manipulierung der Sale-order-Seller-Daten und Entfernen von unrelevanten Daten
    extended_data_instance = ExtendData(filtered_order_sel_data,extend_order_sel_data_file_path)

    # Sofern Daten vorhanden, diese nach Import abspeichern und mit ErpAdmin WriteDataFromFile durchfuehren
    data_for_csv = extended_data_instance.data
    if data_for_csv:
        conv_data_to_csv(data_for_csv,'import', 'syscara_order_sellers')
        
        # Verkaeufer in Vorgang schreiben
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'), base_dir,
                                    MANDANT, 'Vorgang', 'BelegNr', 'syscara_order_sellers.csv', 'import',
                                    'Import Syscara Vorgaenge Selektionen'],
                                    shell=True, stdout=subprocess.PIPE,stderr=subprocess.PIPE, text=True,
                                    encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()

    '''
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

    order_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_selector_timestamp)

    # Initialisieren der Extraktor-Klasse mit entspr. Config
    extractor = ExtractAttributes(attr_sale_order_selector_file_path)

    # Filtern der Order Daten per Datum
    order_data = extractor.extract_attributes(order_data_list)

    # Erste Aufbereitung der Selektoren Daten (concats)
    BuildCoreData_instance = BuildCoreData(order_data,attr_sale_order_selector_file_path)
    
    processed_order_data = BuildCoreData_instance.processed_data
    
    # Weitere Aufbereitung und Manipulierung der Daten
    extended_data_instance = ExtendData(processed_order_data, extend_order_selector_data_file_path)

    # Einlesen der vorbereiteten Daten
    data_for_csv = extended_data_instance.data

    if data_for_csv:
        # Import
        conv_data_to_csv(data_for_csv,'import','syscara_orders_sel')

        # Selektionen in Vorgang schreiben
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'), base_dir,
                                    MANDANT, 'Vorgang', 'BelegNr', 'syscara_orders_sel.csv', 'import',
                                    'Import Syscara Vorgaenge Selektionen'],
                                   shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()

    '''
    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der Sale Order Rabatt Daten
    # ----------------------------------------------------------------------------------------------------------------

    try:
        # Timestamp file vorhanden?
        is_timestamp_file_present(order_disc_timestamp_path)

        now = datetime.now()

        with open(order_disc_timestamp_path, 'r') as timestamp_file:
            prev_order_disc_timestamp = timestamp_file.read().strip()

        with open(order_disc_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d'))

    except Exception as e:
        print(f'Error at handling timestamp files: {e}')
        sys.exit()

    order_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_disc_timestamp)

    # Initialisieren der Extraktor-Klasse mit entspr. Config
    extractor = ExtractAttributes(attributes_order_disc_file_path)

    # Filtern der Order Daten per Datum
    order_data = extractor.extract_attributes(order_data_list)

    # Erste Aufbereitung der Discount Daten (concats)
    BuildCoreData_instance = BuildCoreData(order_data, attributes_order_disc_file_path)
    
    processed_order_data = BuildCoreData_instance.processed_data
    
    # Weitere Aufbereitung und Manipulierung der Daten
    extended_data_instance = ExtendData(processed_order_data, extend_order_disc_data_file_path)

    # Einlesen der vorbereiteten Daten
    data_for_csv = extended_data_instance.data

    conv_data_to_csv(data_for_csv,"import", "syscara_orders_discount")

    # Import des Nachlasses
    if os.path.isfile(os.path.join(base_dir, 'import', 'syscara_orders_discount.csv')):
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'vorgangPositionAddFromFile.bat'), base_dir,
                                    MANDANT, 'syscara_orders_discount', 'import', 
                                    'Import Syscara Fahrzeug Auftragsbestaetigungen', '/NoSort',
                                    '', ''],shell=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()

    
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

    work_order_data_list = syscara_manager.get_work_order_data_by_date(prev_work_order_timestamp)

    # Initialisieren der Extraktor-Klasse mit entspr. Config
    extractor = ExtractAttributes(attr_work_order_file_path)

    # Filtern der Work-Order Daten per Datum
    work_order_data = extractor.extract_attributes(work_order_data_list)

    # Erste Aufbereitung der Work-Order Daten (concats)
    BuildCoreData_instance = BuildCoreData(work_order_data, attr_work_order_file_path)

    processed_work_order_data = BuildCoreData_instance.processed_data

    # Weitere Aufbereitung und Manipulierung der Daten
    extended_data_instance = ExtendData(processed_work_order_data, extend_work_order_data_file_path)

    # Einlesen der vorbereiteten Daten
    data_for_csv = extended_data_instance.data
    
    # Import der neuen Vorgaenge

    if os.path.isfile(os.path.join(base_dir, 'import', 'Vorgang_Import.csv')):
        process = subprocess.Popen(
            [os.path.join(base_dir, 'erpadmin', 'import.bat'), base_dir, MANDANT,
             'Vorgang_Import', '_syscara_API_WORK_Vorgang.BPL', 'Import Syscara Werkstattauftraege',
             '/NoLockError', '/NoOKEMail', ''], shell=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()
    

    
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


    # Kopie von Work-Order Kundendaten anlegen
    shutil.copy2(os.path.join(base_dir, '_work', 'syscara_work_orders_sellers_ID.csv'),
                 os.path.join(base_dir, '_work', 'syscara_orders_sellers_ID.csv'))

    # Einlesen der WORK Kundendaten
    df = pd.read_csv(os.path.join(base_dir, '_work', 'syscara_orders_sellers_ID' + '.csv'), sep=";", encoding="latin1")
    order_seller_data = df.to_dict(orient='records')

    # Filtern von BelegNr und ID -> Daten abfragen anhand von ID und abspeichern
    filtered_order_sel_data = []
    for entry in order_seller_data:
        # Pruefen ob BelegNr bereits vorhanden, wenn nicht hinzufuegen
        if not any(d['Vog.BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
            # Belegnr filtern
            tmp_dict = {}
            tmp_dict.update({'Vog.BelegNr': entry['Vog.BelegNr']})

            # Seller-Daten fetchen
            seller_data = syscara_manager.get_seller_data_by_id(entry['User_Id'])
            if seller_data:
                for key, value in seller_data.items():
                    tmp_dict.update({'Verk': value['initials']})
            else:
                tmp_dict.update({'Verk': ''})

            filtered_order_sel_data.append(tmp_dict)

    # Manipulierung der Order-Seller-Daten und Entfernen von unrelevanten Daten
    extended_data_instance = ExtendData(filtered_order_sel_data, extend_order_sel_data_file_path)

    # Sofern Daten vorhanden, diese nach Import abspeichern und mit ErpAdmin WriteDataFromFile durchfuehren
    data_for_csv = extended_data_instance.data
    if data_for_csv:
        conv_data_to_csv(data_for_csv, 'import', 'syscara_order_sellers')

        # Verkaeufer in Vorgang schreiben
        process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'), base_dir,
                                    MANDANT, 'Vorgang', 'BelegNr', 'syscara_order_sellers.csv', 'import',
                                    'Import Syscara Vorgaenge Selektionen'],
                                   shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   encoding="latin1")

        stdout, stderr = process.communicate()
        process.wait()
    
    
    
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

    # Raw WORK ORDER Daten empfangen
    work_order_data_list = syscara_manager.get_work_order_data_by_date(prev_work_order_equip_timestamp)

    # Extraktor Instanz initalisieren und auf Daten anwenden
    extractor = ExtractAttributes(attr_work_order_equip_file_path)

    work_order_data = extractor.extract_attributes(work_order_data_list)

    # Erste Aufbereitung der Work-Order-Equipment Daten (concats)
    BuildCoreData_instance = BuildCoreData(work_order_data, attr_work_order_equip_file_path)

    processed_work_order_data = BuildCoreData_instance.processed_data

    # Weitere Aufbereitung und Manipulierung der Daten
    extended_data_instance = ExtendData(processed_work_order_data, extend_work_order_equip_data_file_path)

    # Einlesen der vorbereiteten Daten
    data_for_csv = extended_data_instance.data

    if data_for_csv:
        conv_data_to_csv_0_header(data_for_csv,'import','Vorgang_Position_Import')

        # Import der Positionen
        if os.path.isfile(os.path.join(base_dir, 'import', 'Vorgang_Position_Import.csv')):
            process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'vorgangPositionAddFromFile.bat'), base_dir,
                                        MANDANT, 'Vorgang_Position_Import', 'import',
                                        'Import Syscara Werkstattauftraege Positionen', '/DeletePos',
                                        '/NoSort', '/NoLockError'], shell=True,
                                       stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True, encoding="latin1")

            stdout, stderr = process.communicate()
            process.wait()

        if os.path.isfile(os.path.join(base_dir, 'import', 'syscara_work_orders.lock')):
            # Verkaeufer in Vorgang schreiben
            process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'writeDataFromFile.bat'), base_dir,
                                        MANDANT, 'Vorgang', 'BelegNr', 'syscara_work_orders.lock',
                                        'import',
                                        'Import Syscara Werkstattauftraege Positionen'],
                                       shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                       encoding="latin1")

            stdout, stderr = process.communicate()
            process.wait()
    
    
    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der WORK Order Ausruestung Daten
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

    work_order_data_list = syscara_manager.get_work_order_data_by_date(prev_work_order_equip_timestamp)

    extractor = ExtractAttributes(attr_work_order_position_file_path)

    work_order_data = extractor.extract_attributes(work_order_data_list)

    # Erste Aufbereitung der Work-Order-Warranty Daten (concats)
    BuildCoreData_instance = BuildCoreData(work_order_data, attr_work_order_position_file_path)

    processed_work_order_data = BuildCoreData_instance.processed_data

    # Weitere Aufbereitung und Manipulierung der Daten
    extended_data_instance = ExtendData(processed_work_order_data, extend_work_position_data_file_path)

    # Einlesen der vorbereiteten Daten
    work_order_data = extended_data_instance.data

    conv_data_to_csv(work_order_data, '_work', 'syscara_work_orders_warranty_get_heads')

    work_order_list = []

    for order in work_order_data:

        belegNr = order['Vog.BelegNr']
        uid = order['VPo.AuftrNr']

        # Bestellungen abrufen anhand der ID
        order_data = syscara_manager.get_work_order_data_by_id(uid)

        work_order_list.append(order_data)

    # Attribute fuer Bestellungen extrahieren
    extractor = ExtractAttributes(attr_work_order_position_id_file_path)

    work_order_data = extractor.extract_attributes(work_order_list)

    # Aufbereitung der Work-Bestellungen (concats)
    BuildCoreData_instance = BuildCoreData(work_order_data, attr_work_order_position_id_file_path)

    processed_work_order_data = BuildCoreData_instance.processed_data

    # Weitere Aufbereitung und Manipulierung der Daten
    extended_data_instance = ExtendData(processed_work_order_data, extend_work_position_id_data_file_path)

    # Einlesen der vorbereiteten Daten
    work_order_data = extended_data_instance.data

    if work_order_data:
        conv_data_to_csv_0_header(processed_work_order_data, 'import', 'syscara_work_orders_warranty_head_import')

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
    
    '''