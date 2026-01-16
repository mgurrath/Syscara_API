"""
SysCara API Service module for business logic and data operations.

This module provides the service layer for the SysCara API integration.
It contains business logic for fetching, processing, and combining data
from the SysCara cloud-based CRM system.

This layer sits between the Client (HTTP operations) and Manager (orchestration)
and is responsible for:
- Business logic and data operations
- Combining data from multiple sources (e.g., customers from different order types)
- Applying business rules (timestamp filtering, data deduplication)
- Coordinating data retrieval workflows
- Processing and transforming data for business use cases

The service layer uses SyscaraClient for actual HTTP communication.
"""
import os
import sys

import json5
import requests
import json
from requests.auth import HTTPBasicAuth

from client.syscara_client import SyscaraClient
from utils.helper import cmp_ts_filter
from utils.paths import CONFIG_PATH


class SysCaraService:
    """
    Service class for SysCara API business logic operations.

    This class contains business logic for fetching and processing data from
    the SysCara CRM system. It coordinates data retrieval from multiple sources,
    applies business rules (filtering, combining, transforming), and provides
    high-level data operations to the Manager layer.

    Key Responsibilities:
    - Combining data from multiple API endpoints (e.g., customers from all order types)
    - Applying timestamp-based filtering for incremental syncs
    - Implementing business rules for data retrieval
    - Coordinating complex data retrieval workflows
    - Processing data according to business requirements

    This class delegates HTTP operations to SyscaraClient and focuses on
    business logic and data orchestration.

    Architecture Layer: Service Layer (Business Logic)
    - Uses: SyscaraClient for HTTP requests
    - Used by: SysCaraManager for orchestration
    """

    def __init__(self):
        """Initialize the SysCara Service with a Client instance."""
        self.syscara_client = SyscaraClient()

    def get_customer_data_from_orders(self, update_date, store_id, sync_offset = None):
        """
        Retrieve customer data from all order types (Sale, Work, Rent).

        Fetches customer information embedded in orders and applies timestamp
        filtering to avoid re-importing unchanged data.

        Args:
            update_date: The last sync timestamp for filtering
            store_id: Store ID to filter orders by (empty string for all stores)
            sync_offset: Optional offset in minutes to adjust the sync timestamp

        Returns:
            list: List of customer data dictionaries
        """
        print(f"Datum: {update_date}")
        customer_data_list = []  # Eine Liste, um die Kundeninformationen zu speichern
        shorted_timestamp = update_date.split(' ')[0] # short-timestamp fuer API-Abfrage

        # Sale Orders nach Datum abrufen
        sale_orders_data_by_date = self.syscara_client.get_sale_orders_by_date(shorted_timestamp, store_id)
        if sale_orders_data_by_date:
            for sale_order_id, sale_order_data in sale_orders_data_by_date.items():
                if sale_order_data and 'customer' in sale_order_data:
                    # Vorgangs Timestamp mit Sync abgleichen und ggf. ueberspringen
                    if cmp_ts_filter(update_date, sale_order_data['date']['update'], sync_offset):
                            continue

                    customer_data = sale_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_client.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzuf?gen

        # Work Orders nach Datum abrufen
        work_orders_data_by_date = self.syscara_client.get_work_orders_by_date(shorted_timestamp, store_id)
        if work_orders_data_by_date:
            for work_order_id, work_order_data in work_orders_data_by_date.items():
                if work_order_data and 'customer' in work_order_data:
                    # Vorgangs Timestamp mit Sync abgleichen und ggf. ueberspringen
                    if cmp_ts_filter(update_date, work_order_data['date']['update'], sync_offset):
                        continue

                    customer_data = work_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_client.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzuf?gen

        # Rent Orders nach Datum abrufen
        rent_orders_data_by_date = self.syscara_client.get_rent_orders_by_date(shorted_timestamp, store_id)
        if rent_orders_data_by_date:
            for rent_order_id, rent_order_data in rent_orders_data_by_date.items():
                if rent_order_data and 'customer' in rent_order_data:
                    # Vorgangs Timestamp mit Sync abgleichen und ggf. ueberspringen
                    if cmp_ts_filter(update_date, rent_order_data['date']['update'], sync_offset):
                        continue

                    customer_data = rent_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_client.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzuf?gen

        return customer_data_list  # Die Liste mit den Kundeninformationen zur?ckgeben

    def get_vehicle_data_by_date(self, update_date, store_id):
        """
        Retrieve vehicle data for a specific date and store.

        Args:
            update_date: Date string (YYYY-MM-DD format)
            store_id: Store ID to filter by

        Returns:
            list: List of vehicle data dictionaries

        Raises:
            Exception: If data retrieval fails
        """
        print(f"Datum: {update_date}")
        try:
            vehicle_data_list = []

            vehicle_data = self.syscara_client.get_vehicles_by_date(update_date, store_id)

            if vehicle_data:
                for key,value in vehicle_data.items():
                    vehicle_data_list.append(value)

                return vehicle_data_list

        except Exception as e:
            print(f"Error at handling vehicle data by date: {e}")
            sys.exit(1)

    def get_vehicle_doc_data_by_date(self, update_date, store_id):
        """
        Retrieve vehicle document metadata for vehicles updated on a specific date.

        Args:
            update_date: Date string (YYYY-MM-DD format)
            store_id: Store ID to filter by

        Returns:
            list: List of vehicle document metadata dictionaries

        Raises:
            Exception: If data retrieval fails
        """
        try:
            vehicle_doc_data_list = []

            vehicle_data_from_date = self.get_vehicle_data_by_date(update_date, store_id)

            if vehicle_data_from_date:
                for vehicle_data in vehicle_data_from_date:
                     if 'id' in vehicle_data:
                        vehicle_id = vehicle_data['id']

                        # Dokumentendaten nach ID abrufen
                        vehicle_doc_data = self.syscara_client.get_documents_by_id(vehicle_id, 'sale/ads', '')

                        if vehicle_doc_data:
                            vehicle_doc_data_list.append(vehicle_doc_data[0]) # Fahrzeug-Dokument zur Liste hinzuf?gen

                return vehicle_doc_data_list
        except Exception as e:
            print(f"Error at handling vehicle document data by date: {e}")
            sys.exit(1)

    def get_vehicle_doc_file_by_id(self, vehicle_id):
        """
        Retrieve a vehicle document file as base64-encoded data.

        Args:
            vehicle_id: The document ID to retrieve

        Returns:
            str: Base64-encoded document file content
        """
        b64_data = self.syscara_client.get_documents_by_id('', '', vehicle_id)
        return b64_data

    def get_sale_order_data_by_date(self,update_date, store_id):
        """
        Retrieve sale order data for a specific date and store.

        Args:
            update_date: Date string (YYYY-MM-DD format)
            store_id: Store ID to filter by

        Returns:
            list: List of sale order data dictionaries

        Raises:
            Exception: If data retrieval fails
        """
        print(f"Datum: {update_date}")
        try:
            sale_order_data_list = []
            sale_order_data = self.syscara_client.get_sale_orders_by_date(update_date, store_id)

            if sale_order_data:
                for key, value in sale_order_data.items():
                    sale_order_data_list.append(value)

            return sale_order_data_list

        except Exception as e:
            print(f"Error at handling sale order data by date: {e}")
            sys.exit(1)

    def get_sale_order_data_by_uid(self, uid):
        """
        Retrieve a sale order by its unique identifier.

        Args:
            uid: Unique identifier of the sale order

        Returns:
            dict or None: Sale order data dictionary, or None if not found

        Raises:
            Exception: If data retrieval fails
        """
        try:
            sale_order_data = self.syscara_client.get_sale_orders_by_uid(uid)

            if sale_order_data:
                return sale_order_data
            else:
                return None

        except Exception as e:
            print(f"Error something went wrong at fetching sale order data by uid")
            print(f"Error: {e}")
            sys.exit(1)

    def get_seller_data_by_id(self, seller_id):
        """
        Retrieve seller/user data by their ID.

        Args:
            seller_id: The seller's user ID

        Returns:
            dict or None: Seller data dictionary, or None if not found

        Raises:
            Exception: If data retrieval fails
        """
        try:
            seller_data = self.syscara_client.get_seller_by_id(seller_id)

            if seller_data:
                return seller_data
            else:
                return None

        except Exception as e:
            print(f"Error something went wrong at fetching seller data per Id")
            print(f"Error: {e}")
            sys.exit(1)

    def get_work_order_data_by_date(self,update_date, store_id):
        """
        Retrieve work order data for a specific date and store.

        Args:
            update_date: Date string (YYYY-MM-DD format)
            store_id: Store ID to filter by

        Returns:
            list: List of work order data dictionaries

        Raises:
            Exception: If data retrieval fails
        """
        print(f"Datum: {update_date}")
        try:
            work_order_data_list = []
            work_order_data = self.syscara_client.get_work_orders_by_date(update_date, store_id)

            if work_order_data:
                for key, value in work_order_data.items():
                    work_order_data_list.append(value)

            return work_order_data_list
        except Exception as e:
            print(f'Error at handling work order data by date: {e}')
            sys.exit(1)

    def get_work_order_data_by_id(self, uid):
        """
        Retrieve a work order by its unique identifier.

        Args:
            uid: Unique identifier of the work order

        Returns:
            dict or None: Work order data dictionary, or None if not found

        Raises:
            Exception: If data retrieval fails
        """
        try:
            work_order_data = self.syscara_client.get_work_orders_by_id(uid)

            if work_order_data:
                return work_order_data
            else:
                return None
        except Exception as e:
            print(f"Error at handlin work order data by id: {e}")
            sys.exit(1)


