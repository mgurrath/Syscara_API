from service.syscara_service import SysCaraService
from data_processing.get_customer_data_from_orders import GetCustomerDataFromOrders
from data_processing.extract_attributes import ExtractAttributes
from data_processing.build_core_data import BuildCustomerData
from convert_2_file import Convert2File
from data_processing.extend_data import ExtendData

if __name__ == "__main__":
    # Initialisierung des SysCaraConnector für die Verbindung zum System
    syscara_service = SysCaraService()

    # Beispielaufruf nach Datum
    update_date = "2025-03-01"  # Passen Sie das Datum entsprechend an

    # Initialisierung des GetCustomerDataFromOrders-Objekts zum Abrufen von Kundendaten aus Bestellungen
    customer_data_getter = GetCustomerDataFromOrders(syscara_service)

    # ----------------------------------------------------------------------------------------------------------------
    # Abruf der Kundendaten
    # ----------------------------------------------------------------------------------------------------------------

    # Erhalten der Kundendaten basierend auf dem angegebenen Datum
    customer_data_list = customer_data_getter.get_customer_data_from_orders(update_date)

    # Name der Attributsklasse (Teil des Dateinamens)
    attributes_class = 'attributes_customer'

    # Erstellen eines ExtractAttributes-Objekts zum Extrahieren von Attributen
    extractor = ExtractAttributes(attributes_class)

    customer_data = extractor.extract_attributes_customer(customer_data_list)

    #print(customer_data)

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
