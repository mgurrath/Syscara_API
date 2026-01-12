from typing import Any

from utils.paths import ERP, BASE_DIR, EXEC_DIR


# Factory-Class for ERP Jobs
class ERPJobSpec:
    def __init__(self, erp_job: str, mandant: str, import_file, bpl=None, job_name=None, flag1='',
                 flag2='', flag3='', vehicle_id=None, domain=None):
        self.job_name = erp_job
        self.mandant = mandant
        self.import_file = import_file
        self.bpl = bpl
        self.job_name = job_name
        self.flag1 = flag1
        self.flag2 = flag2
        self.flag3 = flag3
        self.vehicle_id = vehicle_id
        self.domain = domain
        self.cmd = self.build_cmd_args(erp_job)


    def build_cmd_args(self, erp_job: str) -> list[str | Any] | None:
        # Gebe cmd werte und Reihenfolge als zurueck, je nach Job
        if erp_job == 'import':
            return self.import_job()
        if erp_job == 'insertDoc':
            return self.insert_doc()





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


    def insert_doc(self):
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


