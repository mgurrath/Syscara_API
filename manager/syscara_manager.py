"""
SysCara Manager module for orchestrating data operations.

This module provides the manager layer for the SysCara API integration.
It acts as an orchestrator that coordinates between the Service layer
(business logic) and the Task layer (application use cases).

The Manager layer follows the orchestration pattern and should NOT contain
business logic or data access code. Instead, it delegates to the Service layer
and handles cross-cutting concerns.

Typical Manager Responsibilities:
- Orchestration and delegation to services
- Cross-cutting concerns (logging, caching, transactions if needed)
- Coordination between multiple service calls
- Providing a clean interface to the Task/Application layer
- NOT business logic (that's for the Service layer)
- NOT data access/HTTP calls (that's for the Client layer)
"""
import sys

from service.syscara_service import SysCaraService
from utils.helper import cmp_ts_filter


class SysCaraManager:
    """
    Manager for orchestrating SysCara API data operations.

    This class provides a high-level orchestration layer that delegates
    to the Service layer for actual business logic. It serves as a facade
    that coordinates service operations and provides a clean interface
    to the Task layer.

    Architecture Layer: Manager Layer (Orchestration)
    - Uses: SysCaraService for business logic operations
    - Used by: Task modules (CustomerSync, VehicleSync, etc.)
    - Role: Delegation and orchestration, not business logic

    Note: In a properly layered architecture:
    - Client layer handles HTTP/data access
    - Service layer handles business logic
    - Manager layer handles orchestration/delegation
    """

    def __init__(self):
        """Initialize the SysCara Manager with a service instance."""
        self.syscara_service = SysCaraService()


    def get_customer_data_from_orders(self, update_date, store_id, sync_offset = None):
        return self.syscara_service.get_customer_data_from_orders(update_date, store_id, sync_offset)


    def get_vehicle_data_by_date(self, update_date, store_id):
        return self.syscara_service.get_vehicle_data_by_date(update_date, store_id)


    def get_vehicle_doc_data_by_date(self, update_date, store_id):
        return self.syscara_service.get_vehicle_doc_data_by_date(update_date, store_id)


    def get_vehicle_doc_file_by_id(self, vehicle_id):
        return self.syscara_service.get_vehicle_doc_file_by_id(vehicle_id)


    def get_sale_order_data_by_date(self,update_date, store_id):
        return self.syscara_service.get_sale_order_data_by_date(update_date, store_id)


    def get_sale_order_data_by_uid(self, uid):
        return self.syscara_service.get_sale_order_data_by_uid(uid)


    def get_seller_data_by_id(self, seller_id):
        return self.syscara_service.get_seller_data_by_id(seller_id)


    def get_work_order_data_by_date(self,update_date, store_id):
        return self.syscara_service.get_work_order_data_by_date(update_date, store_id)


    def get_work_order_data_by_id(self, uid):
        return self.syscara_service.get_work_order_data_by_id(uid)
