import subprocess
import sys
from datetime import datetime
from typing import Any

from data_processing.build_core_data import BuildCoreData
from data_processing.extend_data import ExtendData
from data_processing.extract_attributes import ExtractAttributes
from manager.syscara_manager import SysCaraManager
from utils.convert_2_file import conv_data_to_csv_0_header, conv_data_to_csv, conv_csv_to_xlsx
from utils.erp_job_error import ERPJobExecutionError
from utils.erp_job_spec import ERPJobSpec
from utils.helper import is_ts_present


def run_erp_export(mandant:str, job_type: str, job_name: str, **payload) -> tuple[int | Any, str, str]:
    """
    Execute an ERP-Admin batch script for importing data.

    Args:
        mandant: Tenant-Number
        job_type: Type of ERP job (e.g., 'import', 'posAddFile')
        job_name: Display name for the job
        **payload: Additional parameters for the ERP job

    Returns:
        tuple: (returncode, stdout, stderr)

    Raises:
        ERPJobExecutionError: If the ERP job fails to start or execute
    """
    payload.setdefault("job_name", job_name)

    cmd = ERPJobSpec(job_type=job_type, mandant=mandant, payload=payload).build_cmd_args()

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


def conv_to_csv_file(data: list[dict[str, Any]], header: bool, debug: bool, dest_dir: str ,file_name: str) -> None:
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
        conv_csv_to_xlsx(src_dir=dest_dir, input_filename=file_name + '_view', output_filename=file_name)


def fetch_data(syscara_manager: SysCaraManager, method_name: str, args: list[str | Any]):
    """
    Fetch data from SysCara API using the specified manager method.

    Args:
        syscara_manager: Syscara Manager Object
        method_name: Name of the method to call on syscara_manager
        args: Arguments to pass to the method

    Returns:
        The result of the API call
    """
    return getattr(syscara_manager, method_name)(*args)


def process_pipeline(mandant:str, data, extract_data=None, build_data=None, extend_data=None,
                      attributes_file_path=None, operator_file_path=None, prev_timestamp=None, sync_offset=None):
    """
    Process data through the extraction, building, and extension pipeline.

    Args:
        mandant: Tenant Number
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
        data = ExtendData(data, operator_file_path, mandant, prev_timestamp=prev_timestamp,
                          sync_offset=sync_offset).processed_data

    return data


def read_ts(ts_path: str) -> str | None:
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


def update_ts(ts_path: str) -> None:
    """
    Update timestamp file with current datetime.

    Only updates if SYNC_DATE is not set (manual sync mode).

    Args:
        ts_path: Path to the timestamp file to update
    """
    now = datetime.now()
    with open(ts_path, "w") as timestamp_file:
        timestamp_file.write(str(now))