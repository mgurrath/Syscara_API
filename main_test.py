from service.syscara_service import SysCaraConnector

# Beispielaufrufe der erweiterten Funktionen
if __name__ == "__main__":
    syscara_connector = SysCaraConnector()

    # Beispielaufruf nach Kunden-ID
    customer_id = "429110"
    data_by_id = syscara_connector.get_customer_data_by_id(customer_id)
    if data_by_id:
        print("Adressen nach Kunden-ID:")
        print(data_by_id)

    # Beispielaufruf nach Datum
    update_date = "2024-02-01"  # Passen Sie das Datum entsprechend an
    customer_data_by_date = syscara_connector.get_customer_data_by_date(update_date)
    if customer_data_by_date:
        print("Adressen nach Datum:")
        print(customer_data_by_date)

    sale_orders_by_date = syscara_connector.get_sale_orders_by_date(update_date)
    if sale_orders_by_date:
        print("Sale Orders nach Datum:")
        print(sale_orders_by_date)
