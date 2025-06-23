# syscara_connector
import os
import sys

import requests
import json
from requests.auth import HTTPBasicAuth

class SysCaraService:
    def __init__(self):
        if getattr(sys, 'frozen', False):  # If running as EXE
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        config_path = os.path.join(base_dir, 'config', 'config.json')

        # Laden der Konfiguration aus der JSON-Datei
        with open(config_path, 'r') as config_file:
            config = json.load(config_file)

        self.username = config.get("username")
        self.password = config.get("password")
        self.auth = HTTPBasicAuth(self.username, self.password)

    def get_customer_data_by_id(self, customer_id):
        url = f"https://api.syscara.com/crm/customers/?customer_id={customer_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")

    def get_customer_data_by_date(self, date, store_id):
        date = "2025-06-01"
        url = f"https://api.syscara.com/crm/customers/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")

    def get_sale_orders_by_date(self, date, store_id):
        date = "2025-06-01"
        url = f"https://api.syscara.com/sale/orders/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()  # Wandeln Sie die Serverantwort in ein Python-Dictionary um
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")

    def get_work_orders_by_date(self, date, store_id):
        date = "2025-06-01"
        url = f"https://api.syscara.com/work/orders/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()  # Wandeln Sie die Serverantwort in ein Python-Dictionary um
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")


    def get_work_orders_by_id(self, uid):
        url = f"https://api.syscara.com/work/orders/?uid={uid}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()  # Wandeln Sie die Serverantwort in ein Python-Dictionary um
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")


    def get_rent_orders_by_date(self, date, store_id):
        date = "2025-06-01"
        url = f"https://api.syscara.com/rent/orders/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()  # Wandeln Sie die Serverantwort in ein Python-Dictionary um
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")

    def get_vehicles_by_date(self, date):
        date = "2025-06-01"
        url = f"https://api.syscara.com/sale/vehicles/?update={date}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()  # Wandeln Sie die Serverantwort in ein Python-Dictionary um
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")

    def get_documents_by_id(self, ad_id, mod, doc_id):
        url = f"https://api.syscara.com/data/docs/?ad_id={ad_id}&mod={mod}&doc_id={doc_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                # Serverantwort umwandeln und zur?ckgeben abh. der Req.
                if mod != '': # sofern Anfrage auf Vehicle_Docs abh eines Moduls
                    return response.json()
                else: # Anfrage auf b64-Inhalt eines Dokuments (Bild)
                    return response.text
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")

    def get_seller_by_id(self, seller_id):
        url = f"https://api.syscara.com/data/users/?user_id={seller_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()  # Wandeln Sie die Serverantwort in ein Python-Dictionary um
            else:
                print(f"Request failed with status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred: {str(e)}")