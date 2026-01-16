"""
Test module for SysCara API connector.

This module provides example usage and testing of the SysCara API service methods.
It demonstrates how to fetch customer data, sale orders, and other data from the
SysCara cloud CRM system.
"""
from service.syscara_service import SysCaraConnector


def main():
    """
    Main test function demonstrating SysCara API usage.

    This function:
    1. Creates a SysCara connector instance
    2. Fetches customer data by ID
    3. Fetches customer data by date
    4. Fetches sale orders by date
    """
    # Initialize the SysCara connector
    syscara_connector = SysCaraConnector()

    # Example: Fetch customer by ID
    customer_id = "429110"
    data_by_id = syscara_connector.get_customer_data_by_id(customer_id)
    if data_by_id:
        print("Adressen nach Kunden-ID:")
        print(data_by_id)

    # Example: Fetch customer data by date
    update_date = "2024-02-01"  # Adjust date as needed
    customer_data_by_date = syscara_connector.get_customer_data_by_date(update_date)
    if customer_data_by_date:
        print("Adressen nach Datum:")
        print(customer_data_by_date)

    # Example: Fetch sale orders by date
    sale_orders_by_date = syscara_connector.get_sale_orders_by_date(update_date)
    if sale_orders_by_date:
        print("Sale Orders nach Datum:")
        print(sale_orders_by_date)


if __name__ == "__main__":
    main()
