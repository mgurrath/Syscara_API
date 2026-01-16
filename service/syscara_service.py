# syscara_connector
"""
SysCara API Service module for interacting with the SysCara REST API.

This module provides methods for fetching various types of data from the
SysCara cloud-based CRM system including customers, sale orders, work orders,
vehicles, and documents.
"""
import os
import sys

import json5
import requests
import json
from requests.auth import HTTPBasicAuth

from utils.paths import CONFIG_PATH


class SysCaraService:
    """
    Service class for making HTTP requests to the SysCara API.

    This class handles authentication and provides methods to fetch data
    from various SysCara API endpoints. All methods use HTTP Basic Auth
    and handle common HTTP error codes.
    """

    def __init__(self):
        """
        Initialize the SysCara Service by loading credentials from config.

        Reads the username and password from the config file and sets up
        HTTP Basic Authentication for all API requests.
        """
        # Laden der Konfiguration aus der JSON-Datei
        with open(CONFIG_PATH, 'r') as config_file:
            config = json5.load(config_file)

        self.username = config.get("username")
        self.password = config.get("password")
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

