from dataclasses import dataclass
from typing import Any, Callable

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
        *flags
    ]


def build_insert_doc(mandant: str, p: dict[str, Any]) -> list[str]:
    _require(p, "vehicle_id", "domain", "import_file")
    vid = str(p["vehicle_id"])
    return [
        ERP['insertDoc'],
        BASE_DIR,
        EXEC_DIR,
        mandant,
        vid,
        p["domain"],
        f'/Von:{vid}',
        f'/Bis:{vid}',
        "/DELETE",
        p["import_file"]
    ]


def build_delete(mandant: str, p: dict[str, Any]) -> list[str]:
    _require(p, "db", "input_column", "bplus_table_col", "import_file")
    return [
        ERP['delete'],
        BASE_DIR,
        EXEC_DIR,
        mandant,
        p["db"],
        str(p["input_column"]),
        p["bplus_table_col"],
        p["import_file"],
        "import",
    ]


def build_pos_add_file(mandant: str, p: dict[str, Any]) -> list[str]:
    _require(p, 'import_name', 'job_name')
    flags = [f for f in p.get('flags', []) if f]
    return [
        ERP['posAddFile'],
        BASE_DIR,
        EXEC_DIR,
        mandant,
        p['import_name'],
        'import',
        p['job_name'],
        *flags
    ]


def build_write_data_from_file(mandant: str, p: dict[str, Any]) -> list[str]:
    _require(p, 'table_name', 'search_index', 'file_name', 'job_name')
    return [
        ERP['writeData'],
        BASE_DIR,
        EXEC_DIR,
        mandant,
        p['table_name'],
        p['search_index'],
        p['file_name'],
        'import',
        p['job_name'],
    ]

BUILDERS: dict[str, Callable[[str, dict[str, Any]], list[str]]] = {
    "import": build_import,
    "insertDoc": build_insert_doc,
    "delete": build_delete,
    "posAddFile": build_pos_add_file,
    "writeData": build_write_data_from_file
}


# Simple-Factory-Class for ERP Jobs
@dataclass
class ERPJobSpec:
    job_type: str
    mandant: str
    payload: dict[str, Any]

    def build_cmd_args(self) -> list[str]:
        try:
            builder = BUILDERS[self.job_type]
        except KeyError:
            raise ERPJobConfigError(f"Unknown job_type: {self.job_type}")
        cmd = builder(self.mandant, self.payload)
        return [str(x) for x in cmd]
