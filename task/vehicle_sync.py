import glob
from datetime import datetime
import os
import subprocess
import sys
import time
from typing import Any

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


class VehicleSync:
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
        # Zeitstempel einlesen, (SYNC_DATE) wird priorisiert.
        vehicle_ts = self.SYNC_DATE or self._read_ts(TS['veh']) or ""

        print('Starte Abruf von Fahrzeug Daten...')

        # API-Abruf von Fahrzeug-Daten
        short_veh_ts = vehicle_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolt
        vehicle_data_list = self._fetch_data(short_veh_ts, 'get_vehicle_data_by_date',
                                             self.FULL_VEHICLE_SYNC)

        if vehicle_data_list:
            print('Fahrzeug Daten wurden gefunden, starte Aufbereitung und Import...')

            # Fahrzeug-Daten verarbeiten
            final_veh_data = self._process_pipeline(vehicle_data_list, extract_data=True, build_data=True,
                                                    extend_data=True, attributes_file_path=ATTR['veh'],
                                                    operator_file_path=EXT['veh'], prev_timestamp=vehicle_ts,
                                                    sync_offset=self.SYNC_OFFSET)

            print(f'Es werden {len(final_veh_data)} Fahrzeug-Daten importiert.')

            if final_veh_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_veh_data, True, 'syscara_fahrzeuge_import')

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

    @staticmethod
    def _conv_to_csv_file(data: list[dict[str, Any]], debug: bool, file_name: str) -> None:
        # Abspeichern der Daten in CSV
        conv_data_to_csv_0_header(data, 'import', file_name)

        if debug:
            # Auslagern der Daten fuer Debug
            conv_data_to_csv(data, 'import', file_name + '_view')
            # Abspeichern der Daten in XLSX
            conv_csv_to_xlsx('import', file_name + '_view', file_name)

    def _fetch_data(self, vehicles_ts: str, method_name: str, full_sync=None) -> list[dict[str, Any]]:
        if full_sync:
            return getattr(self.syscara_manager, method_name)(vehicles_ts, '')
        else:
            return getattr(self.syscara_manager, method_name)(vehicles_ts, self.STORE_ID)

    def _process_pipeline(self, data, extract_data=None, build_data=None, extend_data=None,
                          attributes_file_path=None, operator_file_path=None, prev_timestamp=None, sync_offset=None):
        # Relevante Attribute extrahieren
        if extract_data:
            data = ExtractAttributes(attributes_file_path).extract_attributes(data)
        # Datenstruktur bilden
        if build_data:
            data = BuildCoreData(data, attributes_file_path).processed_data
        # Daten manipulieren
        if extend_data:
                data = ExtendData(data, operator_file_path, self.MANDANT, prev_timestamp=prev_timestamp,
                              sync_offset=sync_offset).processed_data

        return data

    @staticmethod
    def _read_ts(ts_path: str) -> str | None:
        try:
            if is_ts_present(ts_path):
                with open(ts_path, 'r') as timestamp_file:
                    return timestamp_file.read().strip()
            else:
                return None
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit(1)

    @staticmethod
    def _update_ts(ts_path: str) -> None:
        now = datetime.now()
        with open(ts_path, "w") as timestamp_file:
            timestamp_file.write(str(now))
