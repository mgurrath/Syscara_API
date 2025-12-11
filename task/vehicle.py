import glob
from datetime import datetime
import os
import subprocess
import sys
import time

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from datetime import datetime, date, timezone, timedelta
from utils.convert_2_file import (
    conv_data_to_csv_0_header,
    conv_csv_to_xlsx,
    conv_b64_to_image_file,
    conv_data_to_csv,
)
from utils.helper import is_ts_present, cmp_ts_filter
from utils.paths import BASE_DIR, EXT, ATTR, TS, EXEC_DIR, ERP


class Vehicle:
    def __init__(self, syscara_manager, config):
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.STORE_ID = config['store_id']
        self.SYNC_DATE = config['sync_date']
        self.SYNC_OFFSET = config['sync_offset']
        self.IMPORT_ACTIVE = config['import_active']
        self.FULL_VEHICLE_SYNC = config['full_vehicle_sync']

    def call(self):

        # Abrufen, Aufbereiten und Importieren der Fahrzeug Daten
        self.get_vehicles()

        # Abrufen, Aufbereiten und Importieren der Fahrzeug-Dokument Daten
        self.get_vehicle_doc()


    def get_vehicles(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Fahrzeugdaten
        # ----------------------------------------------------------------------------------------------------------------

        # Fahrzeug-Timestamp einlesen und überschreiben
        try:
            now = datetime.now()

            if not is_ts_present(TS['veh']):
                prev_vehicle_timestamp = ''
            else:
                with open(TS['veh'], 'r') as timestamp_file:
                    prev_vehicle_timestamp = timestamp_file.read().strip()

            with open(TS['veh'], 'w') as timestamp_file:
                timestamp_file.write(str(now))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Fahrzeug Daten...')

        # API-Abruf von Fahrzeug-Daten
        if not self.SYNC_DATE:
            shorted_veh_timestamp = prev_vehicle_timestamp.split(' ')[0]
            if self.FULL_VEHICLE_SYNC:
                vehicle_data_list = self.syscara_manager.get_vehicle_data_by_date(shorted_veh_timestamp, '')
            else:
                vehicle_data_list = self.syscara_manager.get_vehicle_data_by_date(shorted_veh_timestamp, self.STORE_ID)
        else:
            if self.FULL_VEHICLE_SYNC:
                vehicle_data_list = self.syscara_manager.get_vehicle_data_by_date(self.SYNC_DATE, '')
            else:
                vehicle_data_list = self.syscara_manager.get_vehicle_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if vehicle_data_list:
            print('Fahrzeug Daten wurden gefunden, starte Aufbereitung und Import...')

            extractor = ExtractAttributes(ATTR['veh'])
            extr_veh_data = extractor.extract_attributes(vehicle_data_list)

            BuildCoreData_instance = BuildCoreData(extr_veh_data, ATTR['veh'])
            proc_veh_data = BuildCoreData_instance.processed_data

            # Fahrzeug-Daten verarbeiten und Aenderungsdatenabgleich abh. der Config mit/ohne festes Sync-Datum
            if not self.SYNC_DATE:
                extended_data_instance = ExtendData(proc_veh_data, EXT['veh'], self.MANDANT, prev_vehicle_timestamp,
                                                    self.SYNC_OFFSET)
            else:
                extended_data_instance = ExtendData(proc_veh_data, EXT['veh'], self.MANDANT, self.SYNC_DATE,
                                                    self.SYNC_OFFSET)

            final_veh_data = extended_data_instance.data

            print(f'Es werden {len(final_veh_data)} Fahrzeug-Daten importiert.')

            if final_veh_data:
                # Abspeichern und auslagern der Dateien fuer Import, Einsicht
                conv_data_to_csv_0_header(final_veh_data, 'import', 'syscara_api_import')

                # Auslagern der Daten fuer Einsicht
                conv_data_to_csv(final_veh_data, 'import', 'syscara_api_import_view')
                conv_csv_to_xlsx('import', 'syscara_api_import_view',
                                 'syscara_api_import')

                if not self.IMPORT_ACTIVE:
                    return

                csv_path = os.path.join(BASE_DIR, 'import', 'syscara_api_import.csv')
                if os.path.isfile(csv_path):
                    process = subprocess.Popen(
                        [
                            ERP['import'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'syscara_api_import',
                            '_syscara_Fahrzeugliste_api_2_0.BPL',
                            'Import Syscara Fahrzeuge',
                            '/NoOKEMail',
                            '/NoLockError',
                            '',
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()
            else:
                print('Es sind keine Fahrzeug Daten nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Fahrzeug Daten wurden nicht geliefert.')

    def get_vehicle_doc(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Fahrzeug-Dokument-Dateien
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            if not is_ts_present(TS['veh_doc']):
                prev_veh_doc_timestamp = ''
            else:
                with open(TS['veh_doc'], 'r') as timestamp_file:
                    prev_veh_doc_timestamp = timestamp_file.read().strip()

            with open(TS['veh_doc'], 'w') as timestamp_file:
                timestamp_file.write(str(now))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Fahrzeug-Dokument Daten...')

        if not self.SYNC_DATE:
            shorted_veh_doc_ts = prev_veh_doc_timestamp.split(' ')[0]
            vehicle_doc_data_list = self.syscara_manager.get_vehicle_doc_data_by_date(shorted_veh_doc_ts, self.STORE_ID)
        else:
            vehicle_doc_data_list = self.syscara_manager.get_vehicle_doc_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if vehicle_doc_data_list:
            print('Fahrzeug-Dokument Daten wurden gefunden, starte Aufbereitung und Import...')

            # Fahrzeugdaten nach Attr. filtern
            extractor = ExtractAttributes(ATTR['veh_doc'])
            extr_veh_doc_data = extractor.extract_attributes(vehicle_doc_data_list)

            # Erste Anpassungen, Concats ..
            BuildCoreData_instance = BuildCoreData(extr_veh_doc_data, ATTR['veh_doc'])
            proc_veh_doc_data = BuildCoreData_instance.processed_data

            doc_count = 0

            for vehicle_data in proc_veh_doc_data:
                if vehicle_data['date']:
                    # sofern Daten vorhanden, diese behandeln wenn Aenderungszeitraum nach letztem Zeitstempel ist
                    if self.SYNC_DATE:
                        doc_is_older = cmp_ts_filter(self.SYNC_DATE, str(vehicle_data['date']), self.SYNC_OFFSET)
                    else:
                        doc_is_older = cmp_ts_filter(prev_veh_doc_timestamp, str(vehicle_data['date']), self.SYNC_OFFSET)

                    if not doc_is_older:
                        # Dokument per ID von der API abrufen
                        b64_data = self.syscara_manager.get_vehicle_doc_file_by_id(vehicle_data['ID'])
                        # sofern vorhanden, diese importieren
                        if b64_data:
                            doc_count = doc_count + 1

                            if not self.IMPORT_ACTIVE:
                                continue

                            conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'], 'files')
                            filename = vehicle_data['name'] + vehicle_data['type']
                            file_path = f'files\\{filename}'
                            process = subprocess.Popen(
                                [
                                    ERP['insertDoc'],
                                    BASE_DIR,
                                    EXEC_DIR,
                                    self.MANDANT,
                                    vehicle_data['vehicle_id'],
                                    'Artikel',
                                    f'/Von:{vehicle_data["vehicle_id"]}',
                                    f'/Bis:{vehicle_data["vehicle_id"]}',
                                    '/DELETE',
                                    file_path
                                ],
                                shell=True,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                text=True,
                                encoding="latin1",
                            )
                            process.communicate()
                            process.wait()


            print(f'Es wurden {doc_count} Fahrzeug-Dokumente importiert.')

            # Dokumente lokal loeschen
            files = glob.glob(os.path.join(BASE_DIR, 'files', '*'))
            for f in files:
                os.remove(f)
        else:
            print('Fahrzeug-Dokument Daten wurden nicht geliefert.')
