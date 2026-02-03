"""
SysCara API Client module for HTTP communication with the SysCara REST API.

This module provides a low-level HTTP client for making requests to the
SysCara cloud-based CRM system. It handles authentication, HTTP requests,
and response parsing without any business logic.

This layer follows the Repository/Client pattern and should only contain:
- HTTP request/response handling
- Authentication setup
- Error handling for HTTP status codes
- Raw data retrieval from API endpoints
"""
import os.path
from datetime import datetime

import json5
import requests
from requests.auth import HTTPBasicAuth

from utils.paths import CONFIG_PATH, EXEC_DIR


class SyscaraClient:
    """
    HTTP Client for the SysCara REST API.

    This class handles low-level HTTP communication with the SysCara API.
    It provides methods to fetch raw data from various endpoints without
    applying any business logic or transformations.

    Responsibilities:
    - HTTP Basic Authentication
    - Making GET requests to SysCara API endpoints
    - Handling HTTP status codes (200, 404, 500, 502, 503, 504)
    - Returning raw JSON responses or error messages

    Note: This client does NOT contain business logic. All data processing,
    filtering, and transformation should be handled by the Service layer.
    """

    def __init__(self):
        """
        Initialize the SysCara Client by loading credentials from config.

        Reads the username and password from the config file and sets up
        HTTP Basic Authentication for all API requests.
        """
        # Laden der Konfiguration aus der JSON-Datei
        with open(CONFIG_PATH, 'r') as config_file:
            config = json5.load(config_file)

        self.username = config.get("username")
        self.password = config.get("password")

        # Logging der Config-Dateien bezgl. API-Abruf
        with open(os.path.join(EXEC_DIR, 'logs', 'temp', f'log-{str(datetime.now()).split(' ')[0]}.txt'), 'a') as f:
            f.write(f"\n API-Username: {self.username} | API-Password: {self.password}")

        self.auth = HTTPBasicAuth(self.username, self.password)

    def get_customer_data_by_id(self, customer_id):
        """
        Fetch customer data by their unique customer ID.

        Args:
            customer_id: The unique customer identifier

        Returns:
            dict or None: Customer data dictionary, or None if request fails

        Prints error messages for common HTTP status codes (404, 500, 502, 503, 504)
        """
        url = f"https://api.syscara.com/crm/customers/?customer_id={customer_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")

        except Exception as e:
            print(f"An error occurred at fetching customer data by id: {str(e)}")

    def get_customer_data_by_date(self, date, store_id):
        url = f"https://api.syscara.com/crm/customers/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching customer data by date: {str(e)}")

    def get_sale_orders_by_date(self, date, store_id):
        url = f"https://api.syscara.com/sale/orders/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching sale_order data by date: {str(e)}")

    def get_sale_orders_by_uid(self, uid):
        url = f"https://api.syscara.com/sale/orders/?uid={uid}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching sale_order data by date: {str(e)}")

    def get_work_orders_by_date(self, date, store_id):
        url = f"https://api.syscara.com/work/orders/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching work_order data by date: {str(e)}")


    def get_work_orders_by_id(self, uid):
        url = f"https://api.syscara.com/work/orders/?uid={uid}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching work_order data by id: {str(e)}")


    def get_rent_orders_by_date(self, date, store_id):
        url = f"https://api.syscara.com/rent/orders/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching rent_order data by date: {str(e)}")

    def get_vehicles_by_date(self, date, store_id):
        url = f"https://api.syscara.com/sale/vehicles/?update={date}&store={store_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching vehicle data by date: {str(e)}")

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

            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching document data by id: {str(e)}")

    def get_seller_by_id(self, seller_id):
        url = f"https://api.syscara.com/data/users/?user_id={seller_id}"
        try:
            response = requests.get(url, auth=self.auth)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print("Request failed [404]: The API endpoint was not found or may have changed.")

            elif response.status_code == 500:
                print("Request failed [500]: The server encountered an internal error. Please try again later.")

            elif response.status_code == 502:
                print("Request failed [502]: Bad gateway. The server received an invalid response from upstream.")

            elif response.status_code == 503:
                print("Request failed [503]: Service unavailable. The server is overloaded or down for maintenance.")

            elif response.status_code == 504:
                print("Request failed [504]: Gateway timeout. The server took too long to respond. "
                      "Please try again later.")
            else:
                print(f"Request failed with unexpected status code: {response.status_code}")
        except Exception as e:
            print(f"An error occurred at fetching seller data by id: {str(e)}")