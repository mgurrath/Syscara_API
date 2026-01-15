from typing import Any

from utils.erp_job_error import ERPJobConfigError
from utils.paths import ERP, BASE_DIR, EXEC_DIR

def _require(payload: dict[str, Any], *keys) -> None:
    missing = [k for k in keys if payload.get(k) in (None, "")]
    if missing:
        raise ERPJobConfigError(f"Missing required fields: {', '.join(missing)}")

def build_import(mandant: str, p: dict[str, Any]) -> list[str]:
    _require(p, "import_file", "bpl", "job_name")
    flags = [f for f in p.get("flags", []) if f]
    return [
            ERP['import'],
            BASE_DIR,
            EXEC_DIR,
            mandant,
            p["import_file"],
            p["bpl"],
            p["job_name"],
            p["flag1"],
            *flags
        ]

def build_insertDoc(mandant: str, p: dict[str, Any]) -> list[str]:
    _require(p, "")


# Simple-Factory-Class for ERP Jobs
class ERPJobSpec:
    def __init__(self, job_type: str, mandant: str, import_file: str, bpl: str =None, job_name: str =None, flag1: str='',
                 flag2: str ='', flag3: str ='', vehicle_id=None, domain: str =None, db: str =None, input_column=None,
                 bplus_table_col: str = None):
        self.job_type = job_type
        self.mandant = mandant
        self.import_file = import_file
        self.bpl = bpl
        self.job_name = job_name
        self.flag1 = flag1
        self.flag2 = flag2
        self.flag3 = flag3
        self.vehicle_id = vehicle_id
        self.domain = domain
        self.db = db
        self.input_column = input_column
        self.bplus_table_col = bplus_table_col
        self.cmd = self.build_cmd_args(job_type)


    def build_cmd_args(self, job_type: str) -> list[str | Any] | None:
        # Gebe cmd werte und Reihenfolge als zurueck, je nach Job
        if job_type == 'import':
            return self.import_job()
        if job_type == 'insertDoc':
            return self.insertDoc_job()



    def import_job(self):
        return [
            ERP['import'],
            BASE_DIR,
            EXEC_DIR,
            self.mandant,
            self.import_file,
            self.bpl,
            self.job_name,
            self.flag1,
            self.flag2,
            self.flag3,
        ]


    def insertDoc_job(self):
        return [
                ERP['insertDoc'],
                BASE_DIR,
                EXEC_DIR,
                self.mandant,
                self.vehicle_id,
                self.domain,
                f'/Von:{self.vehicle_id}',
                f'/Bis:{self.vehicle_id}',
                '/DELETE',
                self.import_file
               ]


    def delete_job(self):
        return [
                ERP['delete'],
                BASE_DIR,
                EXEC_DIR,
                self.mandant,
                self.db,
                str(self.input_column),
                self.bplus_table_col,
                self.import_file,
                "import",
                ]


