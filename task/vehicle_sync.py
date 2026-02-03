"""
Vehicle synchronization task module.

This module handles the synchronization of vehicle and vehicle document data
from the SysCara API to the BueroPlus ERP system.
"""
import glob
import os
from datetime import datetime

from task.sync_helper import fetch_data, read_ts, process_pipeline, conv_to_csv_file, update_ts, run_erp_export
from utils.convert_2_file import (conv_b64_to_image_file,)
from utils.erp_job_error import ERPJobError
from utils.helper import  cmp_ts_filter
from utils.paths import BASE_DIR, EXT, ATTR, TS, EXEC_DIR


class VehicleSync:
    """
    Orchestrates the vehicle data synchronization process.

    This class fetches vehicle and vehicle document data from SysCara API,
    processes it through the data pipeline, and imports it into the
    BueroPlus ERP system.

    Attributes:
        syscara_manager: Manager for SysCara API calls
        MANDANT: ERP tenant number
        STORE_ID: Store ID to filter vehicles by
        SYNC_DATE: Specific date to sync from (overrides timestamps)
        SYNC_OFFSET: Time offset in minutes for sync timestamp
        IMPORT_ACTIVE: Whether to actually import to ERP
        FULL_VEHICLE_SYNC: Whether to sync all vehicles regardless of store
    """

    def __init__(self, syscara_manager, config):
        """
        Initialize the VehicleSync processor.

        Args:
            syscara_manager: Manager for SysCara API calls
            config: Configuration dictionary with sync settings
        """
        self.syscara_manager = syscara_manager
        self.MANDANT = config['mandant']
        self.STORE_ID = config['store_id']
        self.SYNC_DATE = config['sync_date']
        self.SYNC_OFFSET = config['sync_offset']
        self.IMPORT_ACTIVE = config['import_active']
        self.FULL_VEHICLE_SYNC = config['full_vehicle_sync']

    def call(self):
        """
        Execute the vehicle synchronization process.

        This is the main entry point that coordinates:
        1. Vehicle data
        2. Vehicle documents
        """
        # Abrufen, Aufbereiten und Importieren der Fahrzeug Daten
        self.get_vehicles()

        # Abrufen, Aufbereiten und Importieren der Fahrzeug-Dokument Daten
        self.get_vehicle_doc()


    def get_vehicles(self):
        """
        Fetch, process, and import vehicle data.

        Reads vehicle data from SysCara API, processes it through the pipeline,
        and imports it to the BueroPlus ERP system.
        """

        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Vehicles started successfully")

        # Zeitstempel einlesen, (SYNC_DATE) wird priorisiert.
        vehicle_ts = self.SYNC_DATE or read_ts(TS['veh']) or ""

        print('Starte Abruf von Fahrzeug Daten...')

        # API-Abruf von Fahrzeug-Daten
        short_veh_ts = vehicle_ts.split(' ')[0] # Da API-Abruf nur mit Datum=YYYY-MM-DD erfolt
        if self.FULL_VEHICLE_SYNC: # Fahrzeuge von allen Standorten abrufen?
            vehicle_data_list = fetch_data(self.syscara_manager, 'get_vehicle_data_by_date',
                                                 [short_veh_ts, ''])
        else:
            vehicle_data_list = fetch_data(self.syscara_manager, 'get_vehicle_data_by_date',
                                                 [short_veh_ts, self.STORE_ID])



        if vehicle_data_list:
            print('Fahrzeug Daten wurden gefunden, starte Aufbereitung und Import...')

            # Fahrzeug-Daten verarbeiten
            final_veh_data = process_pipeline(mandant=self.MANDANT,data=vehicle_data_list, extract_data=True,
                                              build_data=True,extend_data=True, attributes_file_path=ATTR['veh'],
                                              operator_file_path=EXT['veh'], prev_timestamp=vehicle_ts,
                                              sync_offset=self.SYNC_OFFSET)

            print(f'Es werden {len(final_veh_data)} Fahrzeug-Daten importiert.')

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Vehicle import: {len(final_veh_data)}")

            if final_veh_data:
                # In Datei abspeichern
                conv_to_csv_file(final_veh_data, False ,True, 'import',
                                       'syscara_fahrzeuge_import')

                # Zeitstempel updaten
                update_ts(TS['veh'])

                # Abbrechen, sofern Import deaktiviert.
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Fahrzeuge mittels ERP nach B+ importieren
                    run_erp_export(mandant=self.MANDANT, job_type='import', import_file='syscara_fahrzeuge_import',
                                         bpl='_syscara_Fahrzeugliste_api_2_0.BPL',job_name='Import Syscara Fahrzeuge',
                                         flags=['/NoOKEMail','/NoLockError'])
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
                print('Es sind keine Fahrzeug Daten nach der Manipulation uebrig geblieben, welche importiert werden'
                      'sollen')
        else:
            print('Fahrzeug Daten wurden nicht geliefert.')



    def get_vehicle_doc(self):
        """
        Fetch and import vehicle document data.

        This method:
        1. Fetches vehicle document metadata from SysCara API
        2. Filters documents based on timestamp
        3. Downloads document files as base64
        4. Converts to image files
        5. Imports to ERP via insertDoc batch script
        6. Cleans up temporary files
        """
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write("\n Vehicle-Docs started successfully")

        # Zeitstempel einlesen
        veh_doc_ts = self.SYNC_DATE or read_ts(TS['veh_doc']) or ""

        print('Starte Abruf von Fahrzeug-Dokument Daten...')

        # API-Abruf von Fahrzeug-Dokument-Daten
        shorted_veh_doc_ts = veh_doc_ts.split(' ')[0] # Wegen API-Abruf - Datum:YYYY-MM-DD
        vehicle_doc_data_list = fetch_data(self.syscara_manager,'get_vehicle_doc_data_by_date',
                                                 [shorted_veh_doc_ts, ''])

        if vehicle_doc_data_list:
            print('Fahrzeug-Dokument Daten wurden gefunden, starte Aufbereitung und Import...')

            proc_veh_doc_data  = process_pipeline(mandant=self.MANDANT,data=vehicle_doc_data_list, extract_data=True,
                                                  build_data=True,attributes_file_path=ATTR['veh_doc'])

            doc_count = 0

            for vehicle_data in proc_veh_doc_data:
                if not vehicle_data.get('date'):
                    continue

                # sofern Daten vorhanden, diese behandeln wenn Aenderungszeitraum nach letztem Zeitstempel ist
                doc_is_older = cmp_ts_filter(veh_doc_ts, str(vehicle_data.get('date')), self.SYNC_OFFSET)

                if doc_is_older:
                    continue

                # Dokument per ID von der API abrufen
                b64_data = fetch_data(self.syscara_manager,'get_vehicle_doc_file_by_id',
                                      [vehicle_data.get('ID')])

                if not b64_data:
                    continue

                doc_count = doc_count + 1

                # Abbrechen sofern Import deaktiviert ist.
                if not self.IMPORT_ACTIVE:
                    continue

                # In Datei konvertieren
                conv_b64_to_image_file(b64_data, vehicle_data['name'], vehicle_data['type'], 'files')

                # Dateipfad verketten (dynamisch)
                filename = vehicle_data['name'] + vehicle_data['type']
                file_path = f'files\\{filename}'
                # Dokumente mittels ERP nach B+ importieren
                try:
                    run_erp_export(mandant=self.MANDANT,job_type='insertDoc',
                                   job_name='Fahrzeug-Dokumente importieren.', import_file=file_path,
                                   vehicle_id=vehicle_data.get('vehicle_id'), domain='Artikel')
                except ERPJobError as e:
                    print(str(e))
                    # Optional: show extra details for debugging
                    if e.cmd:
                        print("CMD:", e.cmd)
                    if e.stdout:
                        print("STDOUT:", e.stdout)
                    if e.stderr:
                        print("STDERR:", e.stderr)


            print(f'Es wurden {doc_count} Fahrzeug-Dokumente importiert.')

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Vehicle-Doc import: {doc_count}")

            # Zeitstempel updaten
            update_ts(TS['veh_doc'])

            # Dokumente bereinigen
            files = glob.glob(os.path.join(BASE_DIR, 'files', '*'))
            for f in files:
                try:
                    os.remove(f)
                except Exception as e:
                    print(f"WARNING: Could not remove {f}: {e}")
        else:
            print('Fahrzeug-Dokument Daten wurden nicht geliefert.')
