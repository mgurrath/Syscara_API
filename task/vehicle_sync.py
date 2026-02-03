"""
Vehicle synchronization task module.

This module handles the synchronization of vehicle and vehicle document data
from the SysCara API to the BueroPlus ERP system.
"""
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
from utils.erp_job_error import ERPJobExecutionError, ERPJobError
from utils.erp_job_spec import ERPJobSpec
from utils.helper import is_ts_present, cmp_ts_filter
from utils.paths import BASE_DIR, EXT, ATTR, TS, EXEC_DIR, ERP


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

            with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
                f.write(f"\n Vehicle import: {len(final_veh_data)}")

            if final_veh_data:
                # In Datei abspeichern
                self._conv_to_csv_file(final_veh_data, False ,True, 'import',
                                       'syscara_fahrzeuge_import')

                # Zeitstempel updaten
                self._update_ts(TS['veh'])

                # Abbrechen, sofern Import deaktiviert.
                if not self.IMPORT_ACTIVE:
                    return

                try:
                    # Fahrzeuge mittels ERP nach B+ importieren
                    self._run_erp_export(job_type='import', import_file='syscara_fahrzeuge_import',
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
                    self._run_erp_export(job_type='insertDoc', job_name='Fahrzeug-Dokumente importieren.',
                                         import_file=file_path, vehicle_id=vehicle_data.get('vehicle_id'),
                                         domain='Artikel')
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
            self._update_ts(TS['veh_doc'])

            # Dokumente bereinigen
            files = glob.glob(os.path.join(BASE_DIR, 'files', '*'))
            for f in files:
                try:
                    os.remove(f)
                except Exception as e:
                    print(f"WARNING: Could not remove {f}: {e}")
        else:
            print('Fahrzeug-Dokument Daten wurden nicht geliefert.')

    def _run_erp_export(self, job_type: str, job_name: str, **payload) -> tuple[int | Any, str, str]:
        """
        Execute an ERP-Admin batch script for importing data.

        Args:
            job_type: Type of ERP job (e.g., 'import', 'insertDoc')
            job_name: Display name for the job
            **payload: Additional parameters for the ERP job

        Returns:
            tuple: (returncode, stdout, stderr)

        Raises:
            ERPJobExecutionError: If the ERP job fails to start or execute
        """
        payload.setdefault("job_name", job_name)

        cmd = ERPJobSpec(job_type=job_type, mandant=self.MANDANT, payload=payload).build_cmd_args()

        try:
            p = subprocess.Popen(
                cmd,
                shell=False,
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
    def _conv_to_csv_file(data: list[dict[str, Any]], header: bool, debug: bool, dest_dir: str, file_name: str) -> None:
        """
        Convert data to CSV file format.

        Args:
            data: List of dictionaries to convert
            header: Whether to include header row in CSV
            debug: Whether to create debug files (XLSX view)
            dest_dir: Destination directory name
            file_name: Output filename without extension
        """
        # Abspeichern der Daten in CSV
        if not header:
            conv_data_to_csv_0_header(data, dest_dir, file_name)
        else:
            conv_data_to_csv(data, dest_dir, file_name)

        if debug:
            # Auslagern der Daten fuer Debug
            conv_data_to_csv(data, dest_dir, file_name + '_view')
            # Abspeichern der Daten in XLSX
            conv_csv_to_xlsx(dest_dir, file_name + '_view', file_name)


    def _fetch_data(self, method_name: str, args: list[str | Any]):
        """
        Fetch data from SysCara API using the specified manager method.

        Args:
            method_name: Name of the method to call on syscara_manager
            args: Arguments to pass to the method

        Returns:
            The result of the API call
        """
        return getattr(self.syscara_manager, method_name)(*args)


    def _process_pipeline(self, data, extract_data=None, build_data=None, extend_data=None,
                          attributes_file_path=None, operator_file_path=None, prev_timestamp=None, sync_offset=None):
        """
        Process data through the extraction, building, and extension pipeline.

        Args:
            data: Raw data to process
            extract_data: Whether to extract attributes
            build_data: Whether to build core data structure
            extend_data: Whether to apply data transformations
            attributes_file_path: Path to attributes configuration
            operator_file_path: Path to extend data configuration
            prev_timestamp: Previous sync timestamp for filtering
            sync_offset: Time offset in minutes for sync

        Returns:
            list: Processed data ready for import
        """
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
        """
        Read timestamp from file.

        Args:
            ts_path: Path to the timestamp file

        Returns:
            str or None: Timestamp string, or None if file doesn't exist

        Exits:
            If an error occurs reading the file
        """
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
        """
        Update timestamp file with current datetime.

        Only updates if SYNC_DATE is not set (manual sync mode).

        Args:
            ts_path: Path to the timestamp file to update
        """
        now = datetime.now()
        with open(ts_path, "w") as timestamp_file:
            timestamp_file.write(str(now))
