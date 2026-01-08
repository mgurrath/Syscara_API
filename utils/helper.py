import sys
from datetime import datetime, timedelta
import os.path
from zoneinfo import ZoneInfo

from utils.paths import EXEC_DIR


def is_ts_present(file_path):
    if not os.path.exists(file_path):
        return False
    return True

def load_ts_structure():
    # Logdateien-Struktur anlegen, sofern nicht vorhanden
    os.makedirs(os.path.join(EXEC_DIR, 'logs', 'timestamps'), exist_ok=True)

def cmp_ts_filter(sync_ts:str, last_modified_at: str, sync_offset = None) -> bool:
    # Timestamps einlesen, comparable machen
    BERLIN = ZoneInfo("Europe/Berlin")

    def parse_iso_assume_tz(s: str, assume_tz=BERLIN) -> datetime:
        try:
            dt = datetime.fromisoformat(s)
        except ValueError:
            print(f'Warning: An invalid timestamp was submitted, will be replaced with Today.')
            now = datetime.now()
            dt = datetime.fromisoformat(now.strftime('%Y-%m-%d'))

        if dt.tzinfo is None:  # handle old, tz-less strings
            dt = dt.replace(tzinfo=assume_tz)
        return dt

    parsed_data_ts = parse_iso_assume_tz(last_modified_at)  # stays aware (+02), or becomes Berlin-aware
    parsed_sync_ts = parse_iso_assume_tz(sync_ts)

    # Sync-Zeit nach hinten schieben, sofern gewollt
    if sync_offset:
        try:
            sync_offset = timedelta(minutes=int(sync_offset))
        except Exception as e:
            print(f'Error: Input for SYNC_OFFSET is invalid, please insert only valid numbers in the config')
            sys.exit(1)

        parsed_sync_ts = parsed_sync_ts - sync_offset

    if parsed_sync_ts > parsed_data_ts:
        return True

    return False

