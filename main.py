import json
import os.path
import subprocess
import sys
import glob
from datetime import datetime

from data_processing.build_core_data import BuildCoreData
from utils.config_checker import ConfigChecker
from utils.convert_2_file import conv_csv_to_xlsx, conv_data_to_csv
from utils.helper import is_timestamp_file_present
from service.syscara_service import SysCaraService
from manager.syscara_manager import SysCaraManager
from data_processing.extract_attributes import ExtractAttributes
from data_processing.extend_data import ExtendData

# Runtime in Editor oder EXE
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    base_dir = sys._MEIPASS
    exec_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    exec_dir = os.path.dirname(os.path.abspath(__file__))

#Timestamp (Editor)
customer_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','customer_timestamp.txt')
vehicle_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','vehicle_timestamp.txt')
vehicle_doc_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'vehicle_document_timestamp.txt')
order_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps', 'order_timestamp.txt')

#Config-Paths
attributes_customer_file_path = os.path.join(exec_dir, 'config', 'attributes_customer.json')
attributes_vehicle_file_path = os.path.join(exec_dir, 'config', 'attributes_vehicle.json')
attributes_vehicle_doc_file_path = os.path.join(exec_dir, 'config', 'attributes_vehicle_document.json')
attributes_order_file_path = os.path.join(exec_dir, 'config', 'attributes_order.json')

extend_customer_data_file_path = os.path.join(exec_dir, 'config', 'extend_customer_data.json')
extend_vehicle_data_file_path = os.path.join(exec_dir, 'config', 'extend_vehicle_data.json')
extend_order_data_file_path = os.path.join(exec_dir, 'config', 'extend_order_data.json')

constants_config_file_path = os.path.join(exec_dir,'config','constants_config.json')

# Liste der config-paths zum ueberpruefen
path_list = [attributes_customer_file_path, attributes_vehicle_file_path, attributes_vehicle_doc_file_path,attributes_order_file_path, extend_customer_data_file_path,
             extend_vehicle_data_file_path,extend_order_data_file_path,constants_config_file_path]

with open(constants_config_file_path, 'r') as constant_file:
    config_data = json.load(constant_file)
    global_config = config_data.get("global")


if __name__ == "__main__":
    # Initialisierung des SysCaraConnector fuer die Verbindung zum System
    syscara_service = SysCaraService()

    # Initialisierung des SysCaraManager-Objekts zum Abrufen von Kundendaten aus Bestellungen
    syscara_manager = SysCaraManager(syscara_service)

    #Auf Existenz der Config-Files ueberpruefen
    configChecker = ConfigChecker()

    configChecker.config_is_present(path_list)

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
    extractor = ExtractAttributes(attributes_customer_file_path)

    customer_data = extractor.extract_attributes(customer_data_list)

    # ----------------------------------------------------------------------------------------------------------------
    # Aufbereiten der Kundendaten
    # ----------------------------------------------------------------------------------------------------------------

    # Instanziieren der Klasse und Verarbeitung der Daten
    processed_customer_data = BuildCoreData(customer_data,attributes_customer_file_path)

    # ----------------------------------------------------------------------------------------------------------------
    # Erweitern der Kundendaten um Konstanten
    # ----------------------------------------------------------------------------------------------------------------

    # Annahme: extend_data ist eine Instanz von ExtendData
    extended_data_instance = ExtendData(processed_customer_data, extend_customer_data_file_path)

    # Daten aus der ExtendData-Instanz extrahieren
    data_for_csv = extended_data_instance.processed_data

    # print(data_for_csv)

    # ----------------------------------------------------------------------------------------------------------------
    # Speichern der Kundendaten als CSV
    # ----------------------------------------------------------------------------------------------------------------

    # Abspeichern der Daten in CSV
    conv_data_to_csv(data_for_csv,'import','customer_data_import')

    # Abspeichern der Daten in XLSX
    conv_csv_to_xlsx('customer_data_import','customer_data_import')

    #if os.path.isfile(os.path.join(base_dir,'import','customer_data_import.csv')):
        #process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'customer.bat'), base_dir,global_config['mandant']], shell=True, stdout=subprocess.PIPE,
        #                           stderr=subprocess.PIPE, text=True, encoding="latin1")

        #stdout, stderr = process.communicate()
        #process.wait()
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
    extractor = ExtractAttributes(attributes_vehicle_file_path)

    vehicle_data = extractor.extract_attributes(vehicle_data_list)

    # ----------------------------------------------------------------------------------------------------------------
    # Aufbereiten der Fahrzeugdaten
    # ----------------------------------------------------------------------------------------------------------------

    # Instanziieren der Klasse und Verarbeitung der Daten
    processed_vehicle_data = BuildCoreData(vehicle_data,attributes_vehicle_file_path)

    # Annahme: extend_data ist eine Instanz von ExtendData
    extended_data_instance = ExtendData(processed_vehicle_data, extend_vehicle_data_file_path)

    data_for_csv = extended_data_instance.processed_data

    # ----------------------------------------------------------------------------------------------------------------
    # Speichern der Fahrzeugdaten als CSV
    # ----------------------------------------------------------------------------------------------------------------

    # Abpeichern der Daten in CSV
    conv_data_to_csv(data_for_csv,'import','vehicle_data_import')

    # Abspeichern der Daten in XLSX
    conv_csv_to_xlsx("vehicle_data_import",'vehicle_data_import')

    #if os.path.isfile(os.path.join(base_dir,'import','vehicle_data_import.csv')):
        #process = subprocess.Popen([os.path.join(base_dir, 'erpadmin', 'vehicle.bat'), base_dir,global_config['mandant']], shell=True, stdout=subprocess.PIPE,
        #                           stderr=subprocess.PIPE, text=True, encoding="latin1")

        #stdout, stderr = process.communicate()
        #process.wait()

    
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
    extractor = ExtractAttributes(attributes_vehicle_doc_file_path)

    # Erhalten der Fahrzeug-Dokumente per Fahrzeug-ID
    vehicle_doc_data = extractor.extract_attributes(vehicle_doc_data_list)

    processed_vehicle_doc_data = BuildCoreData(vehicle_doc_data,attributes_vehicle_doc_file_path)

    print(f"Output: {vehicle_doc_data}")

    # Erhalten der Fahrzeug-Dokument-Dateien sofern vorhanden und Import der Dateien
    for vehicle_data in processed_vehicle_doc_data:
        # Abrufen der Datei-Daten
        b64_data = syscara_manager.get_vehicle_doc_file_by_id(vehicle_data['ID'])

        if b64_data:
            conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'])

            # Import der Fahrzeug-Dokument-Dateien
            filename = vehicle_data['name'] + vehicle_data['type']

            #process = subprocess.Popen(
            #    [os.path.join(base_dir, 'erpadmin', 'vehicle_doc.bat'), vehicle_data['vehicle_id'],
            #     filename, global_config['mandant'], base_dir], shell=True, stdout=subprocess.PIPE,
            #    stderr=subprocess.PIPE, text=True, encoding="latin1")

            #stdout, stderr = process.communicate()
            process.wait()

    # Aufraeumen der Files
    files = glob.glob(os.path.join(base_dir, 'files','*'))
    for f in files:
        os.remove(f)
    '''

    try:
        # Timestamp file vorhanden?
        is_timestamp_file_present(order_timestamp_path)

        now = datetime.now()
        print(now)
        with open(order_timestamp_path, 'r') as timestamp_file:
            prev_order_timestamp = timestamp_file.read().strip()

        with open(order_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d'))

    except Exception as e:
        print(f'Error at handling timestamp files: {e}')
        sys.exit()

        # Erhalten der Fahrzeug-Dokumente entspr. des Datums
    order_data_list = syscara_manager.get_sale_order_data_by_date(prev_order_timestamp)

    # Initialisieren einer Extraktor-Klasse entsprechend der Config-File
    extractor = ExtractAttributes(attributes_order_file_path)

    # Erhalten der Order Daten per Datum
    order_data = extractor.extract_attributes(order_data_list)

    processed_order_data = BuildCoreData(order_data, attributes_order_file_path)

    extended_data_instance = ExtendData(processed_order_data,extend_order_data_file_path)

    data_for_csv = extended_data_instance.processed_data

    conv_data_to_csv(data_for_csv, 'import', 'orders_data')

    print(f"Output: {extended_data_instance.processed_data}")