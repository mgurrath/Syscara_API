class SysCaraManager:
    def __init__(self, syscara_service):
        self.syscara_service = syscara_service

    def get_customer_data_from_orders(self, update_date):
        print(f"Datum: {update_date}")
        customer_data_list = []  # Eine Liste, um die Kundeninformationen zu speichern

        # Sale Orders nach Datum abrufen
        sale_orders_data_by_date = self.syscara_service.get_sale_orders_by_date(update_date)
        if sale_orders_data_by_date:
            for sale_order_id, sale_order_data in sale_orders_data_by_date.items():
                if sale_order_data and 'customer' in sale_order_data:
                    customer_data = sale_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_service.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzufügen

        # Work Orders nach Datum abrufen
        work_orders_data_by_date = self.syscara_service.get_work_orders_by_date(update_date)
        if work_orders_data_by_date:
            for work_order_id, work_order_data in work_orders_data_by_date.items():
                if work_order_data and 'customer' in work_order_data:
                    customer_data = work_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_service.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzufügen

        # Rent Orders nach Datum abrufen
        rent_orders_data_by_date = self.syscara_service.get_rent_orders_by_date(update_date)
        if rent_orders_data_by_date:
            for rent_order_id, rent_order_data in rent_orders_data_by_date.items():
                if rent_order_data and 'customer' in rent_order_data:
                    customer_data = rent_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_service.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzufügen

        return customer_data_list  # Die Liste mit den Kundeninformationen zurückgeben

    def get_vehicle_data_from_date(self, date):
        vehicle_data_list = []

        vehicle_data_dict = self.syscara_service.get_vehicles_by_date(date)

        for key,value in vehicle_data_dict.items():
            vehicle_data_list.append(value)

        return vehicle_data_list