import sys

from service.syscara_service import SysCaraService


class SysCaraManager:
    def __init__(self):
        self.syscara_service = SysCaraService()

    def get_customer_data_from_orders(self, update_date, store_id):
        print(f"Datum: {update_date}")
        customer_data_list = []  # Eine Liste, um die Kundeninformationen zu speichern

        # Sale Orders nach Datum abrufen
        sale_orders_data_by_date = self.syscara_service.get_sale_orders_by_date(update_date, store_id)
        if sale_orders_data_by_date:
            for sale_order_id, sale_order_data in sale_orders_data_by_date.items():
                if sale_order_data and 'customer' in sale_order_data:
                    customer_data = sale_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_service.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzuf?gen

        # Work Orders nach Datum abrufen
        work_orders_data_by_date = self.syscara_service.get_work_orders_by_date(update_date, store_id)
        if work_orders_data_by_date:
            for work_order_id, work_order_data in work_orders_data_by_date.items():
                if work_order_data and 'customer' in work_order_data:
                    customer_data = work_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_service.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzuf?gen

        # Rent Orders nach Datum abrufen
        rent_orders_data_by_date = self.syscara_service.get_rent_orders_by_date(update_date, store_id)
        if rent_orders_data_by_date:
            for rent_order_id, rent_order_data in rent_orders_data_by_date.items():
                if rent_order_data and 'customer' in rent_order_data:
                    customer_data = rent_order_data['customer']
                    if 'id' in customer_data:
                        customer_id = customer_data['id']

                        # Kundeninformationen nach ID abrufen
                        customer_data = self.syscara_service.get_customer_data_by_id(customer_id)

                        if customer_data:
                            customer_data_list.append(customer_data)  # Kundeninformationen zur Liste hinzuf?gen

        return customer_data_list  # Die Liste mit den Kundeninformationen zur?ckgeben


    def get_vehicle_data_by_date(self, update_date):
        print(f"Datum: {update_date}")
        try:
            vehicle_data_list = []

            vehicle_data_dict = self.syscara_service.get_vehicles_by_date(update_date)
            if not vehicle_data_dict:
                raise ValueError("No Data available")
            for key,value in vehicle_data_dict.items():
                vehicle_data_list.append(value)
            return vehicle_data_list

        except ValueError as e:
            print(f"Error at handling vehicle data by date: {e}")
            sys.exit(1)

    def get_vehicle_doc_data_by_date(self, update_date):
        try:
            vehicle_doc_data_list = []

            vehicle_data_from_date = self.get_vehicle_data_by_date(update_date)
            if not vehicle_data_from_date:
                raise ValueError("No Data available.")

            for vehicle_data in vehicle_data_from_date:
                 if 'id' in vehicle_data:
                    vehicle_id = vehicle_data['id']

                    # Dokumentendaten nach ID abrufen
                    vehicle_doc_data = self.syscara_service.get_documents_by_id(vehicle_id, 'sale/ads', '')

                    if vehicle_doc_data:
                        vehicle_doc_data_list.append(vehicle_doc_data[0]) # Fahrzeug-Dokument zur Liste hinzuf?gen

            return vehicle_doc_data_list
        except ValueError as e:
            print(f"Error at handling vehicle document data by date: {e}")
            sys.exit(1)

    def get_vehicle_doc_file_by_id(self, vehicle_id):
        b64_data = self.syscara_service.get_documents_by_id('', '', vehicle_id)
        return b64_data


    def get_sale_order_data_by_date(self,update_date, store_id):
        print(f"Datum: {update_date}")
        try:
            sale_order_data_list = []
            sale_order_data = self.syscara_service.get_sale_orders_by_date(update_date, store_id)

            if not sale_order_data:
                raise ValueError("No data available.")
            for key, value in sale_order_data.items():
                sale_order_data_list.append(value)

            return sale_order_data_list

        except ValueError as e:
            print(f"Error getting sale order data by date: {e}")
            sys.exit(1)


    def get_seller_data_by_id(self, seller_id):
        try:
            seller_data = self.syscara_service.get_seller_by_id(seller_id)

            if seller_data:
                return seller_data

        except Exception as e:
            print(f"Error something went wrong at fetching seller data")
            print(f"Error: {e}")
            sys.exit(1)

    def get_work_order_data_by_date(self,update_date, store_id):
        print(f"Datum: {update_date}")
        try:
            work_order_data_list = []
            work_order_data = self.syscara_service.get_work_orders_by_date(update_date, store_id)

            if not work_order_data:
                raise ValueError("No data available.")

            for key, value in work_order_data.items():
                work_order_data_list.append(value)

            return work_order_data_list

        except ValueError as e:
            print(f"Error getting work order data by date: {e}")
            sys.exit(1)


    def get_work_order_data_by_id(self, uid):
        try:
            work_order_data = self.syscara_service.get_work_orders_by_id(uid)

            return work_order_data

        except ValueError as e:
            print(f"Error getting work order data by id: {e}")
            sys.exit(1)
