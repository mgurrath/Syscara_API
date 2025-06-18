import glob
from datetime import datetime
import os
import subprocess
import sys
import time

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.config import load_config
from utils.convert_2_file import conv_data_to_csv_0_header, conv_csv_to_xlsx, conv_b64_to_image_file, conv_data_to_csv
from utils.helper import is_timestamp_file_present
from utils.paths import BASE_DIR, EXT, ATTR, TS


cfg = load_config()

MANDANT = cfg['mandant']
SYNC_DATE = cfg['sync_date']


class Vehicle:
    def __init__(self, syscara_manager):
        self.syscara_manager = syscara_manager

    def call(self):
        start = time.perf_counter()

        # Abrufen, Aufbereiten und Importieren der Fahrzeug Daten
        substart = time.perf_counter()
        self.get_vehicles()
        subend = time.perf_counter()
        elapsed = subend - substart
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"get_vehicles took: {minutes} minute(s) and {seconds:.3f} second(s)")

        # Abrufen, Aufbereiten und Importieren der Fahrzeug-Dokument Daten
        substart = time.perf_counter()
        self.get_vehicle_doc()
        subend = time.perf_counter()
        elapsed = subend - substart
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"get_vehicle_doc took: {minutes} minute(s) and {seconds:.3f} second(s)")

        end = time.perf_counter()
        elapsed = end - start
        minutes = int(elapsed // 60)
        seconds = elapsed % 60
        print(f"Vehicles total took: {minutes} minute(s) and {seconds:.3f} second(s)")



    def get_vehicles(self):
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
            vehicle_data_list = self.syscara_manager.get_vehicle_data_by_date(prev_vehicle_timestamp)
            print(f'Anzahl an Fahrzeug Daten nach Abruf: {len(vehicle_data_list)}')
        else:
            vehicle_data_list = self.syscara_manager.get_vehicle_data_by_date(SYNC_DATE)

        # Wenn Fahrzeug-Daten vorhanden:
        if vehicle_data_list:

            print('Fahrzeug Daten wurden gefunden, starte Aufbereitung und Import...')

            # ExtractAttributes-Objekt auf Fahrzeugdaten init.
            extractor = ExtractAttributes(ATTR['veh'])

            # Fahrzeugdaten auf rel. Attr. filtern
            extr_veh_data = extractor.extract_attributes(vehicle_data_list)

            # ----------------------------------------------------------------------------------------------------------------
            # Aufbereiten der Fahrzeugdaten
            # ----------------------------------------------------------------------------------------------------------------

            # Instanziieren eines Buildcore-Objekts auf Fahrzeugdaten
            BuildCoreData_instance = BuildCoreData(extr_veh_data, ATTR['veh'])

            # Erste Anpassung und Konkatenierung der Fahrzeugdaten
            proc_veh_data = BuildCoreData_instance.processed_data

            # Ext_Data-Objekt auf Fahrzeugdaten init.
            extended_data_instance = ExtendData(proc_veh_data, EXT['veh'])

            # Aufbereitete Fahrzeugdaten zurueckgeben
            final_veh_data = extended_data_instance.data

            print(f'Anzahl an Fahrzeug Daten nach Aufbereitung: {len(final_veh_data)}')

            # sofern Fahrzeugdaten nach Aufbereiung vorhanden, diese importieren
            if final_veh_data:

                # Abpeichern der Daten in CSV
                conv_data_to_csv_0_header(final_veh_data, 'import', 'vehicle_data_import')

                # Abspeichern der Daten in XLSX
                conv_csv_to_xlsx('import', "vehicle_data_import", 'vehicle_data_import')

                if os.path.isfile(os.path.join(BASE_DIR, 'import', 'vehicle_data_import.csv')):
                    process = subprocess.Popen([os.path.join(BASE_DIR, 'erpadmin', 'import.bat'), BASE_DIR, MANDANT,
                                                'vehicle_data_import', '_syscara_Fahrzeugliste_api.BPL',
                                                'Import Syscara Fahrzeuge', '/NoOKEMail',
                                                '/NoLockError', ''], shell=True, stdout=subprocess.PIPE,
                                               stderr=subprocess.PIPE, text=True, encoding="latin1")

                    stdout, stderr = process.communicate()
                    process.wait()
        else:
            print('Fahrzeug Daten wurden nicht geliefert.')


    def get_vehicle_doc(self):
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
            vehicle_doc_data_list = self.syscara_manager.get_vehicle_doc_data_by_date(prev_veh_doc_timestamp)
            print(f'Anzahl an Fahrzeug Dokument Daten nach Abruf: {len(vehicle_doc_data_list)}')
        else:
            vehicle_doc_data_list = self.syscara_manager.get_vehicle_doc_data_by_date(SYNC_DATE)

        # sofern Fahrzeug_Dok. Daten vorhanden:
        if vehicle_doc_data_list:

            print('Fahrzeug-Dokument Daten wurden gefunden, starte Aufbereitung und Import...')

            # ExtractAttributes-Objekt auf Fahrzeug_Dok. Daten init.
            extractor = ExtractAttributes(ATTR['veh_doc'])

            # Erhalten der Fahrzeug-Dokumente per Fahrzeug-ID
            extr_veh_doc_data = extractor.extract_attributes(vehicle_doc_data_list)

            # Instanziieren eines Buildcore-Objekts auf Fahrzeug_Dok. Daten
            BuildCoreData_instance = BuildCoreData(extr_veh_doc_data, ATTR['veh_doc'])

            # Aufbereitete Fahrzeug_Dok. Daten zurueckgeben
            proc_veh_doc_data = BuildCoreData_instance.processed_data

            print(f'Anzahl an Fahrzeug-Dokument Daten nach Aufbereitung: {len(proc_veh_doc_data)}')

            # Erhalten der Fahrzeug-Dokument-Dateien sofern vorhanden und Import der Dateien
            for vehicle_data in proc_veh_doc_data:
                if vehicle_data['date']:

                    # darauf pruefen, ob Dokument seit letztem Zeitpunkt, veraendert wurden
                    doc_date = str(vehicle_data['date']).split('T')[0]

                    if doc_date >= prev_veh_doc_timestamp:

                        # Abrufen der Datei-Daten
                        b64_data = self.syscara_manager.get_vehicle_doc_file_by_id(vehicle_data['ID'])

                        # Sofern vorhanden, Dateien  einfuegen
                        if b64_data:
                            conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'], 'files')

                            # Import der Fahrzeug-Dokument-Dateien
                            filename = vehicle_data['name'] + vehicle_data['type']

                            process = subprocess.Popen(
                                [os.path.join(BASE_DIR, 'erpadmin', 'InsertDocument.bat'), BASE_DIR, MANDANT,
                                 vehicle_data['vehicle_id'], 'Artikel', f'/Von:{vehicle_data['vehicle_id']}',
                                 f'/Bis:{vehicle_data['vehicle_id']}', '/DELETE', 'Fahrzeug', filename, 'files'],
                                shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="latin1")

                            stdout, stderr = process.communicate()
                            process.wait()

            files = glob.glob(os.path.join(BASE_DIR, 'files', '*'))
            for f in files:
                os.remove(f)

        else:
            print('Fahrzeug-Dokument Daten wurden nicht geliefert.')
