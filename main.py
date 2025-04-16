import os.path
import sys
from datetime import datetime

from data_processing.build_vehicle_data import BuildCoreData
from service.syscara_service import SysCaraService
from manager.syscara_manager import SysCaraManager
from data_processing.extract_attributes import ExtractAttributes
from data_processing.build_customer_data import BuildCustomerData
from convert_2_file import Convert2File
from data_processing.extend_data import ExtendData

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    base_dir = os.path.join(sys._MEIPASS)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))

customer_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','customer_timestamp.txt')
vehicle_timestamp_path = os.path.join(base_dir, 'logs', 'timestamps','vehicle_timestamp.txt')

if __name__ == "__main__":

    # Initialisierung des SysCaraConnector für die Verbindung zum System
    syscara_service = SysCaraService()

    # Initialisierung des SysCaraManager-Objekts zum Abrufen von Kundendaten aus Bestellungen
    syscara_manager = SysCaraManager(syscara_service)

    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der Kundendaten
    # ----------------------------------------------------------------------------------------------------------------

    # Customer-Timestamp einlesen und überschreiben
    try:
        now = datetime.now()
        with open(customer_timestamp_path, 'r') as timestamp_file:
            prev_customer_timestamp = timestamp_file.read().strip()

        with open(customer_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d-%H-%M-%S'))

    except FileNotFoundError:
        print('Customer timestamp not found')
        sys.exit()


    # Erhalten der Kundendaten basierend auf dem angegebenen Datum
    customer_data_list = syscara_manager.get_customer_data_from_orders(prev_customer_timestamp)

    # Name der Attributsklasse (Teil des Dateinamens)
    attributes_class = 'attributes_customer'

    # Erstellen eines ExtractAttributes-Objekts zum Extrahieren von Attributen
    extractor = ExtractAttributes(attributes_class)

    customer_data = extractor.extract_attributes(customer_data_list)

    # ----------------------------------------------------------------------------------------------------------------
    # Aufbereiten der Kundendaten
    # ----------------------------------------------------------------------------------------------------------------

    # Instanziieren der Klasse und Verarbeitung der Daten
    processed_customer_data = BuildCustomerData(customer_data)

    #print(processed_customer_data)

    # ----------------------------------------------------------------------------------------------------------------
    # Erweitern der Kundendaten um Konstanten
    # ----------------------------------------------------------------------------------------------------------------

    # Name der Attributsklasse, die in der Konfigurationsdatei definiert ist
    attributes_class = "extend_customer_data"

    # Annahme: extend_data ist eine Instanz von ExtendData
    extended_data_instance = ExtendData(processed_customer_data, attributes_class)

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
        now = datetime.now()
        with open(vehicle_timestamp_path, 'r') as timestamp_file:
            prev_vehicle_timestamp = timestamp_file.read().strip()

        with open(vehicle_timestamp_path, "w") as timestamp_file:
            timestamp_file.write(now.strftime('%Y-%m-%d-%H-%M-%S'))

    except FileNotFoundError:
        print('Vehicle timestamp not found')
        sys.exit()


    vehicle_data_list = syscara_manager.get_vehicle_data_from_date(prev_vehicle_timestamp)

    # Name der Attributsklasse (Teil des Dateinamens)
    attributes_class = 'attributes_vehicle'

    # Erstellen eines ExtractAttributes-Objekts zum Extrahieren von Attributen
    extractor = ExtractAttributes(attributes_class)

    vehicle_data = extractor.extract_attributes(vehicle_data_list)

    # ----------------------------------------------------------------------------------------------------------------
    # Aufbereiten der Fahrzeugdaten
    # ----------------------------------------------------------------------------------------------------------------

    # Instanziieren der Klasse und Verarbeitung der Daten
    processed_vehicle_data = BuildCoreData(vehicle_data,attributes_class)

    # Name der Attributsklasse, die in der Konfigurationsdatei definiert ist
    attributes_class = "extend_vehicle_data"

    # Annahme: extend_data ist eine Instanz von ExtendData
    extended_data_instance = ExtendData(processed_vehicle_data, attributes_class)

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