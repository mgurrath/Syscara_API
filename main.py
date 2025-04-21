import os.path
import sys
from datetime import datetime

from data_processing.build_core_data import BuildCoreData
from utils.config_checker import ConfigChecker
from utils.helper import is_timestamp_file_present
from service.syscara_service import SysCaraService
from manager.syscara_manager import SysCaraManager
from data_processing.extract_attributes import ExtractAttributes
from convert_2_file import Convert2File
from data_processing.extend_data import ExtendData

# Runtime in Editor oder EXE
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    base_dir = sys.executable
    # Timestamp (Editor)
    customer_timestamp_path = os.path.join(sys._MEIPASS, 'logs', 'timestamps', 'customer_timestamp.txt')
    vehicle_timestamp_path = os.path.join(sys._MEIPASS, 'logs', 'timestamps', 'vehicle_timestamp.txt')

else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    #Timestamp (Editor)
    customer_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','customer_timestamp.txt')
    vehicle_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','vehicle_timestamp.txt')

#Config-Paths
attributes_customer_file_path = os.path.join(base_dir, 'config', 'attributes_customer.json')
attributes_vehicle_file_path = os.path.join(base_dir, 'config', 'attributes_vehicle.json')

extend_customer_data_file_path = os.path.join(base_dir, 'config', 'extend_customer_data.json')
extend_vehicle_data_file_path = os.path.join(base_dir, 'config', 'extend_vehicle_data.json')

# Liste der config-paths zum überprüfen
path_list = [attributes_customer_file_path, attributes_vehicle_file_path, extend_customer_data_file_path,
             extend_vehicle_data_file_path]

if __name__ == "__main__":
    # Initialisierung des SysCaraConnector für die Verbindung zum System
    syscara_service = SysCaraService()

    # Initialisierung des SysCaraManager-Objekts zum Abrufen von Kundendaten aus Bestellungen
    syscara_manager = SysCaraManager(syscara_service)

    #Auf Existenz der Config-Files überprüfen
    configChecker = ConfigChecker()

    configChecker.config_is_present(path_list)

    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der Kundendaten
    # ----------------------------------------------------------------------------------------------------------------

    # Customer-Timestamp einlesen und überschreiben
    try:
        # Timestamp file vorhanden?
        is_timestamp_file_present(customer_timestamp_path)

        now = datetime.now()
        with open(customer_timestamp_path, 'r') as timestamp_file:
            prev_customer_timestamp = timestamp_file.read().strip()

        with open(customer_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d-%H-%M-%S'))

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

    #print(extended_data_instance.processed_data)

    # Daten aus der ExtendData-Instanz extrahieren
    data_for_csv = extended_data_instance.processed_data

    # print(data_for_csv)

    # ----------------------------------------------------------------------------------------------------------------
    # Speichern der Kundendaten als CSV
    # ----------------------------------------------------------------------------------------------------------------

    # Instanziieren Sie die Convert2File-Klasse mit den Daten
    converter = Convert2File(data_for_csv)

    # Konvertieren Sie die Daten in CSV
    converter.Convert2CSV('customer_data_import')

    # Konvertieren Sie die Daten in XLSX
    converter.Convert2XLSX('customer_data_import')

    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der Fahrzeugdaten
    # ----------------------------------------------------------------------------------------------------------------

    # Customer-Timestamp einlesen und überschreiben
    try:
        # Timestamp file vorhanden?
        is_timestamp_file_present(vehicle_timestamp_path)

        now = datetime.now()
        with open(vehicle_timestamp_path, 'r') as timestamp_file:
            prev_vehicle_timestamp = timestamp_file.read().strip()

        with open(vehicle_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d-%H-%M-%S'))

    except Exception as e:
        print(f'Error at handling timestamp files: {e}')
        sys.exit()


    vehicle_data_list = syscara_manager.get_vehicle_data_from_date(prev_vehicle_timestamp)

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

    # Instanziieren Sie die Convert2File-Klasse mit den Daten
    converter = Convert2File(data_for_csv)

    # Konvertieren Sie die Daten in CSV
    converter.Convert2CSV('vehicle_data_import')

    # Konvertieren Sie die Daten in XLSX
    converter.Convert2XLSX('vehicle_data_import')