import os
import re
import subprocess
import sys
from datetime import datetime
from typing import Any

import pandas as pd

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from utils.convert_2_file import conv_data_to_lock_file, conv_data_to_csv, conv_data_to_csv_0_header, conv_csv_to_xlsx
from utils.erp_job_error import ERPJobExecutionError, ERPJobError
from utils.erp_job_spec import ERPJobSpec
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class Work:
    def __init__(self, syscara_manager, config):
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.STORE_ID = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.SYNC_OFFSET = config['sync_offset']


    def call(self):

        # Abrufen, Aufbereiten und Importieren der Work_Order Daten
        foundDataLen = self.get_work_orders()

        # sofern Work-Vorgaenge vorhanden, weitere Work-Prozesse starten
        if foundDataLen > 0 and isinstance(foundDataLen, int):
            # Abrufen, Aufbereiten und Importieren der Work-Verkaeufer Daten
            self.get_work_seller()

            # Abrufen, Aufbereiten und Importieren der Work Ausruestung Daten
            self.get_work_equipment()

            # Abrufen, Aufbereiten und Importieren der Work Garantie Daten
            self.get_work_warranty()


    def get_work_orders(self):
        # Zeitstempel einlesen
        work_order_ts = self.SYNC_DATE or self._read_ts(TS['work']) or ""

        # Work Order Daten von API abrufen
        short_work_order_ts = work_order_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolt
        work_order_data_list = self._fetch_data('get_work_order_data_by_date',
                                                [short_work_order_ts, self.STORE_ID])

        if work_order_data_list:
            print('Work-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work Auftraege verarbeiten und geblockte Vorgaenge zurueckgeben
            work_order_lock_data = self._process_pipeline(work_order_data_list, extract_data=True,
                                                          build_data=True, extend_data=True,
                                                          attributes_file_path=ATTR['work'],
                                                          operator_file_path=EXT['work'],
                                                          prev_timestamp=work_order_ts,
                                                          sync_offset=self.SYNC_OFFSET)

            if work_order_lock_data:
                # Aufbereitete Daten als Datei abspeichern fuer spaeteres Behandeln (Blockieren von Vorgaengen)
                conv_data_to_lock_file(work_order_lock_data, 'import', 'syscara_work_orders')

            # Anzahl an Work Vorgaengen holen
            work_order_count = self._get_work_order_len('Vorgang_Import_work')
            print(f'Es werden {work_order_count} WORK Vorgaenge importiert.')

            # Zeitstempel updaten
            self._update_ts(TS['work'])

            # Abbrechen sofern Import deaktviert
            if not self.IMPORT_ACTIVE:
                return work_order_count

            # sofern Vorgaenge vorhanden:
            if work_order_count > 0:
                try:
                    # Work Vorgaenge mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='import', job_name='Import Syscara Werkstattauftraege',
                                         import_file='Vorgang_Import_work', bpl='_syscara_API_WORK_Vorgang_2_0.BPL')
                except ERPJobError as e:
                    print(str(e))
                    # Optional: show extra details for debugging
                    if e.cmd:
                        print("CMD:", e.cmd)
                    if e.stdout:
                        print("STDOUT:", e.stdout)
                    if e.stderr:
                        print("STDERR:", e.stderr)

            return work_order_count
        else:
            print('Work-Order-Daten wurden nicht geliefert')

        return 0


    def get_work_seller(self):

        print('Einlesen der Work-Verkaeufer Daten..')

        work_order_seller_file = os.path.join(BASE_DIR, '_work', 'syscara_work_orders_sellers_ID.csv')
        if os.path.isfile(work_order_seller_file):
            print('Work-Verkaeufer Daten wurden gefunden, starte Aufbereitung und Import...')

            # Einlesen der Work Verkaeufer Daten
            df = pd.read_csv(work_order_seller_file, sep=";", encoding="latin1")
            work_order_seller_data = df.to_dict(orient='records')

            # Work Verkaeufer Daten extrahieren
            filtered_order_sel_data = self._extract_work_seller_data(work_order_seller_data)

            # Verkaufer Daten aufbereiten fuer Import
            final_work_seller_data = self._process_pipeline(filtered_order_sel_data, extend_data=True,
                                                            operator_file_path=EXT['seller'])

            print(f'Es werden {len(final_work_seller_data)} WORK Verkaeufer Daten importiert.')

            # sofern welche bereit fuer Import, diese importieren
            if final_work_seller_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_work_seller_data, True, True, 'import',
                                       'syscara_order_sellers_work')

                # Abbrechen sofern Import deaktviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Work Verkaeufer mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='writeData', job_name='Import Syscara WORK Verkaeufer',
                                         table_name='Vorgang', search_index='BelegNr',
                                         file_name='syscara_order_sellers_work.csv')
                except ERPJobError as e:
                    print(str(e))
                    # Optional: show extra details for debugging
                    if e.cmd:
                        print("CMD:", e.cmd)
                    if e.stdout:
                        print("STDOUT:", e.stdout)
                    if e.stderr:
                        print("STDERR:", e.stderr)
            else:
                print('Es sind keine WORK Verkaeufer Daten nach der Manipulation uebrig geblieben, welche importiert '
                      'werden sollen')
        else:
            print('Work Verkaeufer Daten wurden nicht gefunden')


    def get_work_equipment(self):
        # Zeitstempel einlesen
        work_pos_ts = self.SYNC_DATE or self._read_ts(TS['work_equip']) or ""

        print('Starte Abruf von Work Ausruestung Daten...')

        # Work Vorgaenge von API abrufen
        work_pos_data_list = self._fetch_data('get_work_order_data_by_date',
                                              [work_pos_ts, self.STORE_ID])

        if work_pos_data_list:
            print('Work Ausruestung Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work Vorgaenge nach Work Positionen verarbeiten
            final_work_pos_data = self._process_pipeline(work_pos_data_list, extract_data=True,
                                                         build_data=True, extend_data=True,
                                                         attributes_file_path=ATTR['work_equip'],
                                                         operator_file_path=EXT['work_equip'])

            print(f'Es werden {len(final_work_pos_data)} WORK Ausruestungs-Daten importiert.')

            # sofern welche vorhanden fuer Import, diese importieren
            if final_work_pos_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_work_pos_data, True, True, 'import',
                                       'Vorgang_Position_Import_work')

                # Zeitstempel updaten
                self._update_ts(TS['work_equip'])

                # Abbrechen sofern Import deaktiviert
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    self._run_erp_export(job_type='posAddFile', )

                csv_path = os.path.join(BASE_DIR, 'import', 'Vorgang_Position_Import_work.csv')
                if os.path.isfile(csv_path):
                    process = subprocess.Popen(
                        [
                            ERP['posAddFile'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Vorgang_Position_Import_work',
                            'import',
                            'Import Syscara Werkstattauftraege Positionen',
                            '/DeletePos',
                            '/NoSort',
                            '/NoLockError',
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()

                work_lock_file = os.path.join(BASE_DIR, 'import', 'syscara_work_orders.lock')
                # sofern Positionen zum blocken vorhanden
                if os.path.exists(work_lock_file):
                    file_content = open(work_lock_file, encoding='latin-1', errors='ignore').read()
                    if os.path.isfile(work_lock_file) and re.search(r'[A-Za-z]', file_content):
                        process = subprocess.Popen(
                            [
                                ERP['writeData'],
                                BASE_DIR,
                                EXEC_DIR,
                                self.MANDANT,
                                'Vorgang',
                                'BelegNr',
                                'syscara_work_orders.lock',
                                'import',
                                'Import Syscara Werkstattauftraege Positionen',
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
                print('Es sind keine WORK Ausruestungs Daten nach der Manipulation uebrig geblieben, welche importiert'
                      'werden sollen')
        else:
            print('Work Ausruestung Daten wurden nicht geliefert')


    def get_work_warranty(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der WORK Garantie Daten
        # ----------------------------------------------------------------------------------------------------------------

        try:
            now = datetime.now()

            if not is_ts_present(TS['warr']):
                prev_work_warr_timestamp = ''
            else:
                with open(TS['warr'], 'r') as timestamp_file:
                    prev_work_warr_timestamp = timestamp_file.read().strip()

            with open(TS['warr'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))

        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf der Work Garantie Daten')

        if not self.SYNC_DATE:
            work_warr_data_list = self.syscara_manager.get_work_order_data_by_date(prev_work_warr_timestamp, self.STORE_ID)
        else:
            work_warr_data_list = self.syscara_manager.get_work_order_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if work_warr_data_list:
            print('Work Garantie Daten wurden gefunden, starte Aufbereitung und Import...')

            # Work-Garantie Attr. extrahieren
            extractor = ExtractAttributes(ATTR['pos'])
            extr_work_warr_data = extractor.extract_attributes(work_warr_data_list)

            # Erste Anpassungen der Daten zb Konkatenierungen
            BuildCoreData_instance = BuildCoreData(extr_work_warr_data, ATTR['pos'])
            proc_work_warr_data = BuildCoreData_instance.processed_data

            # Daten werden aufbereitet (Positionen mit Garantie werden gefetched),
            # Liste erstellen nur mit Garantie-Auftraegen
            extended_data_instance = ExtendData(proc_work_warr_data, EXT['pos'], self.MANDANT)
            final_work_warr_data = extended_data_instance.processed_data

            if final_work_warr_data:

                conv_data_to_csv(final_work_warr_data, '_work', 'syscara_work_orders_warranty_get_heads')

                # Garantie-Auftraege werden per API mit Auftragsnummer gezielt abgerufen
                work_order_list = []
                for order in final_work_warr_data:
                    order_data = self.syscara_manager.get_work_order_data_by_id(order['VPo.AuftrNr'])
                    if order_data:
                        work_order_list.append(order_data)

                # Garantie Auftraege werden mit Attr. gefiltert
                extractor = ExtractAttributes(ATTR['pos_id'])
                extr_work_pos_data = extractor.extract_attributes(work_order_list)

                # Daten werden wieder angepasst
                BuildCoreData_instance = BuildCoreData(extr_work_pos_data, ATTR['pos_id'])
                proc_work_pos_data = BuildCoreData_instance.processed_data

                # Daten werden wieder manipuliert und aufbereitet fuer den Import
                extended_data_instance = ExtendData(proc_work_pos_data, EXT['pos_id'], self.MANDANT)
                final_work_pos_data = extended_data_instance.processed_data

                print(f'Es werden {len(final_work_pos_data)} WORK Garantie Daten importiert.')

                # sofern GarantieAuftraege fuer den Import vorhanden, diese importieren
                if final_work_pos_data:
                    conv_data_to_csv_0_header(final_work_pos_data,'import',
                                              'syscara_work_orders_warranty_head_import')

                    # Auslagern der Daten fuer Einsicht
                    conv_csv_to_xlsx('import', 'syscara_work_orders_warranty_positions_import',
                                     'syscara_work_orders_warranty_positions_import')
                    conv_data_to_csv(final_work_pos_data, 'import',
                                              'syscara_work_orders_warranty_head_import_view')

                    conv_csv_to_xlsx('import', 'syscara_work_orders_warranty_head_import_view',
                                     'syscara_work_orders_warranty_head_import')

                    if not self.IMPORT_ACTIVE:
                        return

                    csv_path = os.path.join(BASE_DIR, 'import', 'syscara_work_orders_warranty_head_import.csv')
                    if os.path.isfile(csv_path):
                        process = subprocess.Popen(
                            [
                                ERP['import'],
                                BASE_DIR,
                                EXEC_DIR,
                                self.MANDANT,
                                'syscara_work_orders_warranty_head_import',
                                '_syscara_API_WORK_Vorgang_2_0.BPL',
                                'Import Syscara Werkstattauftraege',
                                '/NoLockError',
                                '/NoOKEMail',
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

                    csv_pos_path = os.path.join(
                        BASE_DIR,
                        'import',
                        'syscara_work_orders_warranty_positions_import.csv'
                    )
                    if os.path.isfile(csv_pos_path):
                        process = subprocess.Popen(
                            [
                                ERP['posAddFile'],
                                BASE_DIR,
                                EXEC_DIR,
                                self.MANDANT,
                                'syscara_work_orders_warranty_positions_import',
                                'import',
                                'Import Syscara Werkstattauftraege Positionen',
                                '/DeletePos',
                                '/NoSort',
                                '/NoLockError',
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
                print('Es sind keine WORK Garantie Daten nach der Manipulation uebrig geblieben, welche importiert '
                      'werden sollen')
        else:
            print('Work Garantie Daten wurden nicht geliefert')


    def _extract_work_seller_data(self, data):
        filtered_order_seller_data = []
        # ueber Verkaeufer Daten iterieren
        for entry in data:
            # sofern Verkaeufer noch nicht in Array vorhanden, neuen Tupel erstellen
            if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_seller_data):
                seller_dict = {'BelegNr': entry['Vog.BelegNr']}
                # API-Call auf Verkaeufer machen um Daten zu erhalten
                seller_data = self.syscara_manager.get_seller_data_by_id(entry['User_Id'])
                # sofer Daten vorhanen, diese einlesen und in Array abspeichern
                if seller_data:
                    for value in seller_data.values():
                        seller_dict['Verk'] = value['initials']
                    filtered_order_seller_data.append(seller_dict)

        return filtered_order_seller_data


    def _get_work_order_len(self, file_name: str):
        # Anzahl an WORK Vorgaengen ausgeben
        work_order_path = os.path.join(BASE_DIR, 'import', file_name + '.csv')
        work_order_count = 0
        if os.path.exists(work_order_path):
            df = pd.read_csv(work_order_path, encoding='latin-1', sep=';', header=None)
            work_order_count = len(df)
            # Daten in Datei auslagern fuer manuelles Ueberpruefen
            conv_csv_to_xlsx('import', file_name + '_view',file_name)

        return work_order_count

    def _run_erp_export(self, job_type: str, job_name: str, **payload) -> tuple[int | Any, str, str]:

        payload.setdefault("job_name", job_name)

        cmd = ERPJobSpec(job_type=job_type, mandant=self.MANDANT, payload=payload).build_cmd_args()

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
                job_name=job_name,
                cmd=cmd,
                returncode=p.returncode,
                stdout=out,
                stderr=err,
            )

        return p.returncode, out, err



    @staticmethod
    def _conv_to_csv_file(data: list[dict[str, Any]], header: bool, debug: bool, dest_dir: str,file_name: str) -> None:
        # Abspeichern der Daten in CSV
        if not header:
            conv_data_to_csv_0_header(data, dest_dir, file_name)
        else:
            conv_data_to_csv(data, dest_dir, file_name)

        if debug:
            # Auslagern der Daten fuer Debug
            conv_data_to_csv(data, dest_dir, file_name + '_view')
            # Abspeichern der Daten in XLSX
            conv_csv_to_xlsx(src_dir=dest_dir, input_filename=file_name + '_view', output_filename=file_name)


    def _fetch_data(self, method_name: str, args: list[str | Any]):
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


    def _update_ts(self, ts_path: str) -> None:
        if not self.SYNC_DATE:
            now = datetime.now()
            with open(ts_path, "w") as timestamp_file:
                timestamp_file.write(str(now))
