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
from utils.convert_2_file import conv_data_to_csv, conv_data_to_csv_0_header, conv_csv_to_xlsx
from utils.helper import is_ts_present
from utils.paths import TS, ATTR, EXT, BASE_DIR, EXEC_DIR, ERP


class Sale:
    def __init__(self, syscara_manager, config):
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.SYNC_DATE = config['sync_date']
        self.SYNC_OFFSET = config['sync_offset']
        self.STORE_ID = config['store_id']
        self.IMPORT_ACTIVE = config['import_active']
        self.SALE_POS_IMPORT = config['sale_pos_import']

    def call(self):

        # Abrufen, Aufbereiten und Importieren der Sale-Order Daten
        foundDataLen = self.get_sale_orders()

        # sofern nach Aufbereitung noch Vorgaene vorhanden, diese importieren
        if foundDataLen > 0 and isinstance(foundDataLen, int):
            if self.SALE_POS_IMPORT:
                self.get_sale_equipment()

            # Abrufen, Aufbereiten und Importieren der Sale-Verkaeufer Daten
            self.get_sale_seller()

            # Abrufen, Aufbereiten und Importieren der Sale-Selektionen Daten
            self.get_sale_selectors()

            # Abrufen, Aufbereiten und Importieren der Sale-Rabatt Daten
            self.get_sale_disc()
        else:
            print(f'Es wurden keine Sale Vorgaenge gefunden, welche behandelt werden muessen, '
                  f'daher SALE-Block ueberspringen')


    def get_sale_orders(self):
        # Zeitstempel einlesen, (SYNC_DATE) wird priorisiert
        sale_order_ts = self.SYNC_DATE or self._read_ts(TS['sale']) or ""

        print('Starte Abruf von Sale-Order-Daten...')

        # API-Abruf von Sale Vorgaengen
        short_sale_order_ts = sale_order_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolt
        sale_order_data_list = self._fetch_data('get_sale_order_data_by_date', [short_sale_order_ts,
                                                                                self.STORE_ID])

        if sale_order_data_list:
            print('Sale-Order-Daten wurden gefunden, starte Aufbereitung und Import...')

            # Sale Vorgaenge verarbeiten
            final_sale_data = self._process_pipeline(sale_order_data_list, extract_data=True, build_data=True,
                                                     extend_data=True, attributes_file_path=ATTR['sale'],
                                                     operator_file_path=EXT['sale'], prev_timestamp=sale_order_ts,
                                                     sync_offset=self.SYNC_OFFSET)

            print(f'Es werden {len(final_sale_data)} SALE Vorgaenge importiert.')

            if final_sale_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_sale_data, True, )

                conv_data_to_csv(final_sale_data, '_work', 'syscara_sale_orders_head')
                conv_data_to_csv_0_header(final_sale_data, "import", 'Vorgang_Import_sale')

                # Auslagern der Daten fuer Einsicht
                conv_data_to_csv(final_sale_data, "import", 'Vorgang_Import_sale_view')
                conv_csv_to_xlsx('import', 'Vorgang_Import_sale_view',
                                 'Vorgang_Import_sale')

                # Loeschen der alten Positionen
                conv_data_to_csv(final_sale_data, 'import', 'delete')
                conv_csv_to_xlsx('import', 'delete', 'delete')

                if not self.IMPORT_ACTIVE:
                    return len(final_sale_data)

                sale_order_file = os.path.join(BASE_DIR, 'import', 'Vorgang_Import_sale.csv')
                if os.path.isfile(sale_order_file):
                    process = subprocess.Popen(
                        [
                            ERP['import'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Vorgang_Import_sale',
                            '_syscara_API_Vorgang_2_0.BPL',
                            'Import von Sales-Order Daten',
                            '/NoOKEMail',
                            '',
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

                input_column_index = list(final_sale_data[0]).index("Vog.BelegNr") + 1
                delete_csv = os.path.join(BASE_DIR, 'import', 'delete.csv')
                if os.path.isfile(delete_csv):
                    process = subprocess.Popen(
                        [
                            ERP['delete'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'VorgangPosition',
                            str(input_column_index),
                            "BelegNr",
                            "delete",
                            "import",
                        ],
                        shell=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="latin1",
                    )
                    process.communicate()
                    process.wait()

                # Sale Vorgang Positionen importieren mittels PosAddFile
                # Datei fuer PosAddFile kompatibel machen
                sale_order_file = os.path.join(BASE_DIR, 'import', 'Vorgang_Import_sale_view.csv')
                df = pd.read_csv(sale_order_file, sep=';', encoding='latin1')
                sale_order_data = df.to_dict(orient='records')

                # Spalten fuer Import formatieren
                allowed = {'Vog.BelegNr', 'VPo.ArtNr', 'VPO.Mge'}
                sale_order_data = [
                    {k: v for k, v in item.items() if k in allowed}
                    for item in sale_order_data
                ]
                for entry in sale_order_data:
                    entry['VPo.Einh'] = 'Stk.'
                    entry['VPo.Mge'] = entry['VPO.Mge']
                    del entry['VPO.Mge']

                conv_data_to_csv(sale_order_data, 'import', 'Vorgang_Import_sale')

                if os.path.isfile(sale_order_file):
                    process = subprocess.Popen(
                        [
                            ERP['posAddFile'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Vorgang_Import_sale',
                            'import',
                            'Import Syscara Fahrzeug Auftragsbestaetigungen',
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

            return len(final_sale_data)

        else:
            print('Sale-Order Daten wurden nicht geliefert.')

        return 0


    def get_sale_equipment(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der SALE Ausruestung Position Daten
        # ----------------------------------------------------------------------------------------------------------------
        print('Einlesen von Sale Position Daten...')

        sale_equip_file = os.path.join(BASE_DIR, '_work', 'syscara_sale_order_positions.csv')
        if os.path.isfile(sale_equip_file):
            print('Sale Position Daten gefunden')

            # Position-Daten einlesen
            df = pd.read_csv(sale_equip_file, sep=';', encoding='latin1')
            sale_order_data = df.to_dict(orient='records')

            sale_equip_data = []
            for entry in sale_order_data:
                if not any(d['Vog.BelegNr'] == entry['Vog.BelegNr'] for d in sale_equip_data):
                    # Order-Daten per UID abrufen
                    order_data = self.syscara_manager.get_sale_order_data_by_uid(entry['uid'])
                    # Positionen erstellen
                    if order_data:
                        for attr in order_data.values():
                            for equip_attr in attr['equipment']:
                                sale_pos_dict = {'Vog.BelegNr': entry['Vog.BelegNr']}
                                sale_pos_dict['VPo.ArtNr'] = equip_attr['code']
                                sale_pos_dict['VPo.Bez'] = equip_attr['name']
                                sale_pos_dict['VPo.Mge'] = 1
                                sale_pos_dict['VPo.EPrBt'] = equip_attr['price']
                                sale_pos_dict['DUMMY'] = equip_attr['category']
                                sale_equip_data.append(sale_pos_dict)

            extended_data_instance = ExtendData(sale_equip_data, EXT['sale_equip'], self.MANDANT)
            final_sale_equip_data = extended_data_instance.processed_data

            print(f'Es werden {len(final_sale_equip_data)} SALE Positionen importiert')

            if final_sale_equip_data:
                conv_data_to_csv(final_sale_equip_data, 'import', 'Vorgang_Position_Import_sale')
                conv_csv_to_xlsx('import', 'Vorgang_Position_Import_sale',
                                 'Vorgang_Position_Import_sale')

                if not self.IMPORT_ACTIVE:
                    return

                sale_equip_pos_path = os.path.join(BASE_DIR, 'import', 'Vorgang_Position_Import_sale.csv')
                if os.path.isfile(sale_equip_pos_path):
                    process = subprocess.Popen(
                        [
                            ERP['posAddFile'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Vorgang_Position_Import_sale',
                            'import',
                            'Import Syscara Werkstattauftraege Positionen',
                            '/NoSort',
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


    def get_sale_seller(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der SALE Verkaeufer Daten
        # ----------------------------------------------------------------------------------------------------------------
        print('Einlesen von Sale Verkaeufer Daten...')

        sale_seller_id_file = os.path.join(BASE_DIR, '_work', 'syscara_orders_sellers_ID.csv')
        if os.path.isfile(sale_seller_id_file):
            print('Sale Verkaeufer Daten wurden gefunden.')

            df = pd.read_csv(sale_seller_id_file, sep=";", encoding="latin1")
            sale_order_sel_data = df.to_dict(orient='records')

            filtered_order_sel_data = []
            for entry in sale_order_sel_data:
                if not any(d['BelegNr'] == entry['Vog.BelegNr'] for d in filtered_order_sel_data):
                    seller_data = self.syscara_manager.get_seller_data_by_id(entry['User_Id'])
                    if seller_data:
                        seller_dict = {'BelegNr': entry['Vog.BelegNr']}
                        for value in seller_data.values():
                            seller_dict['Verk'] = value['initials']
                        filtered_order_sel_data.append(seller_dict)

            extended_data_instance = ExtendData(filtered_order_sel_data, EXT['seller'], self.MANDANT)
            final_sale_sel_data = extended_data_instance.processed_data

            print(f'Es werden {len(final_sale_sel_data)} SALE Verkaeufer Daten importiert.')

            if final_sale_sel_data:
                conv_data_to_csv(final_sale_sel_data, 'import', 'syscara_order_sellers_sale')
                conv_csv_to_xlsx('import', 'syscara_order_sellers_sale',
                                 'syscara_order_sellers_sale')
                
                if not self.IMPORT_ACTIVE:
                    return

                process = subprocess.Popen(
                    [
                        ERP['writeData'],
                        BASE_DIR,
                        EXEC_DIR,
                        self.MANDANT,
                        'Vorgang',
                        'BelegNr',
                        'syscara_order_sellers_sale.csv',
                        'import',
                        'Import Syscara Vorgaenge Selektionen',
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
                print('Es sind keine SALE Verkaeufer Daten nach der Manipulation uebrig geblieben, welche importieren'
                      ' werden sollen')
        else:
            print('Sale Verkaeufer Daten wurden nicht geliefert.')


    def get_sale_selectors(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sale-Order-Selektoren Daten
        # ----------------------------------------------------------------------------------------------------------------
        try:
            now = datetime.now()
            if not is_ts_present(TS['sel']):
                prev_order_selector_timestamp = ''
            else:
                with open(TS['sel'], 'r') as timestamp_file:
                    prev_order_selector_timestamp = timestamp_file.read().strip()
            with open(TS['sel'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale Selektoren Daten...')

        if not self.SYNC_DATE:
            sale_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_order_selector_timestamp, self.STORE_ID)
        else:
            sale_data_list = self.syscara_manager.get_sale_order_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if sale_data_list:
            print('Sale Selektoren Daten wurden gefunden, starte Aufbereitung und Import...')

            extractor = ExtractAttributes(ATTR['sel'])
            extr_sale_data = extractor.extract_attributes(sale_data_list)

            BuildCoreData_instance = BuildCoreData(extr_sale_data, ATTR['sel'])
            proc_order_data = BuildCoreData_instance.processed_data

            extended_data_instance = ExtendData(proc_order_data, EXT['sel'], self.MANDANT)
            final_sale_selec_data = extended_data_instance.processed_data

            print(f'Es werden {len(final_sale_selec_data)} SALE Selektionen importiert.')

            if final_sale_selec_data:
                conv_data_to_csv(final_sale_selec_data, 'import', 'syscara_oders_sel')
                conv_csv_to_xlsx('import', 'syscara_oders_sel',
                                 'syscara_oders_sel')
                
                if not self.IMPORT_ACTIVE:
                    return

                process = subprocess.Popen(
                    [
                        ERP['writeData'],
                        BASE_DIR,
                        EXEC_DIR,
                        self.MANDANT,
                        'Vorgang',
                        'BelegNr',
                        'syscara_oders_sel.csv',
                        'import',
                        'Import Syscara Vorgaenge Selektionen',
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
                print('Es sind keine SALE Selektionen nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Sale Selekt. Daten wurden nicht geliefert.')


    def get_sale_disc(self):
        # ----------------------------------------------------------------------------------------------------------------
        # Abruf der Sale Order Rabatt Daten
        # ----------------------------------------------------------------------------------------------------------------
        try:
            now = datetime.now()
            if not is_ts_present(TS['disc']):
                prev_order_disc_timestamp = ''
            else:
                with open(TS['disc'], 'r') as timestamp_file:
                    prev_order_disc_timestamp = timestamp_file.read().strip()
            with open(TS['disc'], 'w') as timestamp_file:
                timestamp_file.write(now.strftime('%Y-%m-%d'))
        except Exception as e:
            print(f'Error at handling timestamp files: {e}')
            sys.exit()

        print('Starte Abruf von Sale Rabatt-Daten...')

        if not self.SYNC_DATE:
            sale_disc_data_list = self.syscara_manager.get_sale_order_data_by_date(prev_order_disc_timestamp, self.STORE_ID)
        else:
            sale_disc_data_list = self.syscara_manager.get_sale_order_data_by_date(self.SYNC_DATE, self.STORE_ID)

        if sale_disc_data_list:
            print('Sale Rabatt Daten wurden gefunden, starte Aufbereitung und Import...')

            extractor = ExtractAttributes(ATTR['disc'])
            extr_sale_disc_data = extractor.extract_attributes(sale_disc_data_list)

            BuildCoreData_instance = BuildCoreData(extr_sale_disc_data, ATTR['disc'])
            proc_sale_disc_data = BuildCoreData_instance.processed_data

            extended_data_instance = ExtendData(proc_sale_disc_data, EXT['disc'], self.MANDANT)
            final_sale_disc_data = extended_data_instance.processed_data

            print(f'Es werden {len(final_sale_disc_data)} SALE Rabatte importiert.')

            if final_sale_disc_data:
                conv_data_to_csv(final_sale_disc_data, "import", "Discount_Import")
                conv_csv_to_xlsx('import', 'Discount_Import',
                                 'Discount_Import')

                if not self.IMPORT_ACTIVE:
                    return

                csv_discount = os.path.join(BASE_DIR, 'import', 'Discount_Import.csv')
                if os.path.isfile(csv_discount):
                    process = subprocess.Popen(
                        [
                            ERP['posAddFile'],
                            BASE_DIR,
                            EXEC_DIR,
                            self.MANDANT,
                            'Discount_Import',
                            'import',
                            'Import Syscara Fahrzeug Auftragsbestaetigungen',
                            '/NoSort',
                            '',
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
                print('Es sind keine SALE Rabatt Daten nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Sale Rabatt Daten wurden nicht geliefert.')


    def _run_erp_export(self, job_type: str, job_name: str, import_file: str, bpl: str = None, flag1='', flag2='',
                        flag3='', vehicle_id=None, domain=None) -> tuple[int | Any, str, str]:

        cmd = ERPJobSpec(job_type=job_type, mandant=self.MANDANT, import_file=import_file, bpl=bpl, job_name=job_name,
                         flag1=flag1, flag2=flag2, flag3=flag3, vehicle_id=vehicle_id, domain=domain).cmd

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

