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
from utils.erp_job_error import ERPJobExecutionError
from utils.erp_job_spec import ERPJobSpec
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
        if self.FULL_VEHICLE_SYNC: # Fahrzeuge von allen Standorten abrufen?
            vehicle_data_list = self._fetch_data('get_vehicle_data_by_date',
                                                 [short_veh_ts, ''])
        else:
            vehicle_data_list = self._fetch_data('get_vehicle_data_by_date',
                                                 [short_veh_ts, self.STORE_ID])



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

                # Abbrechen, sofern Import deaktiviert.
                if not self.IMPORT_ACTIVE:
                    return

                # Fahrzeuge mittels ERP nach B+ importieren
                self._run_erp_export(job_type='import', import_name='syscara_fahrzeuge_import',
                                     bpl='_syscara_Fahrzeugliste_api_2_0.BPL',job_name='Import Syscara Fahrzeuge',
                                     flag1='/NoFileNotExistError',flag2='/NoLockError',)

            else:
                print('Es sind keine Fahrzeug Daten nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Fahrzeug Daten wurden nicht geliefert.')

        # Zeitstempel updaten
        self._update_ts(TS['veh'])


    def get_vehicle_doc(self):
        # Zeitstempel einlesen

        veh_doc_ts = self.SYNC_DATE or self._read_ts(TS['veh_doc']) or ""

        print('Starte Abruf von Fahrzeug-Dokument Daten...')

        # API-Abruf von Fahrzeug-Dokument-Daten
        shorted_veh_doc_ts = veh_doc_ts.split(' ')[0] # Wegen API-Abruf - Datum:YYYY-MM-DD
        vehicle_doc_data_list = self._fetch_data('get_vehicle_doc_data_by_date',
                                                 [shorted_veh_doc_ts, ''])

        if vehicle_doc_data_list:
            print('Fahrzeug-Dokument Daten wurden gefunden, starte Aufbereitung und Import...')

            proc_veh_doc_data  = self._process_pipeline(vehicle_doc_data_list, extract_data=True, build_data=True,
                                   attributes_file_path=ATTR['veh_doc'],)

            doc_count = 0

            for vehicle_data in proc_veh_doc_data:
                if not vehicle_data.get('date'):
                    continue

                # sofern Daten vorhanden, diese behandeln wenn Aenderungszeitraum nach letztem Zeitstempel ist
                doc_is_older = cmp_ts_filter(veh_doc_ts, str(vehicle_data.get('date')), self.SYNC_OFFSET)

                if doc_is_older:
                    continue

                # Dokument per ID von der API abrufen
                b64_data = self._fetch_data('get_vehicle_doc_file_by_id', [vehicle_data.get('ID')])

                if not b64_data:
                    continue

                doc_count = doc_count + 1

                if not self.IMPORT_ACTIVE:
                    continue



                if not doc_is_older:
                    # Dokument per ID von der API abrufen
                    b64_data = self.syscara_manager.get_vehicle_doc_file_by_id(vehicle_data['ID'])
                    # sofern vorhanden, diese importieren
                    if b64_data:
                        doc_count = doc_count + 1

                        # Abbrechen sofern Import deaktiviert
                        if not self.IMPORT_ACTIVE:
                            continue

                        # In Datei konvertieren
                        conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'], 'files')

                        # Dateipfad verketten (dynamisch)
                        filename = vehicle_data['name'] + vehicle_data['type']
                        file_path = f'files\\{filename}'
                        # Dokumente mittels ERP nach B+ importieren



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

    def _run_erp_export(self, job_type: str, job_name: str, import_file: str, bpl: str, flag1='', flag2='',
                        flag3='') -> tuple[int | Any, str, str]:

        cmd = ERPJobSpec(job_type=job_type, mandant=self.MANDANT, import_file=import_file, bpl=bpl, job_name=job_name,
                         flag1=flag1, flag2=flag2, flag3=flag3).cmd

        try:
            p = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="latin1",
            )
            out, err = p.communicate()
        except Exception as e:
            raise ERPJobExecutionError(
                message="Failed to start ERP import job",
                job_name=job_name,
                cmd=cmd,
            ) from e

        if p.returncode != 0:
            raise ERPJobExecutionError(
                message="ERP import job failed",
                job_name="import",
                cmd=cmd,
                returncode=p.returncode,
                stdout=out,
                stderr=err,
            )

        return p.returncode, out, err



    @staticmethod
    def _conv_to_csv_file(data: list[dict[str, Any]], debug: bool, file_name: str) -> None:
        # Abspeichern der Daten in CSV
        conv_data_to_csv_0_header(data, 'import', file_name)

        if debug:
            # Auslagern der Daten fuer Debug
            conv_data_to_csv(data, 'import', file_name + '_view')
            # Abspeichern der Daten in XLSX
            conv_csv_to_xlsx('import', file_name + '_view', file_name)

    def _fetch_data(self, method_name: str, args: list[str | Any]) -> list[dict[str, Any]]:
            return getattr(self.syscara_manager, method_name)(*args)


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
