# Data Flow Documentation

## End-to-End Data Flow

This document describes how data flows through the SysCara API integration system from source to destination.

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   SysCara CRM    │────▶│   SyscaraClient  │────▶│  SysCaraService  │
│   (Cloud API)    │     │  (HTTP Client)   │     │ (Business Logic) │
└──────────────────┘     └──────────────────┘     └──────────────────┘
                                                          │
                                                          ▼
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│  BueroPlus ERP   │◀────│   Task Module    │◀────│ SysCaraManager  │
│  (Final Import)  │     │  (Sync Logic)    │     │  (Orchestrator)  │
└──────────────────┘     └──────────────────┘     └──────────────────┘
                                │
                                ▼
                        ┌──────────────────┐
                        │ Data Processing  │
                        │     Pipeline     │
                        └──────────────────┘
                                │
                ┌───────────────┼───────────────┐
                ▼               ▼               ▼
        ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
        │   Extract    │ │    Build     │ │    Extend    │
        │  Attributes  │ │  Core Data   │ │     Data     │
        └──────────────┘ └──────────────┘ └──────────────┘
```

## Detailed Flow by Component

### 1. HTTP Communication (Client Layer)

**Location**: `client/syscara_client.py`

The client layer makes raw HTTP requests to the SysCara REST API:

```python
# Example: Fetching sale orders
url = "https://api.syscara.com/sale/orders/?update=2025-01-15&store=001"
response = requests.get(url, auth=HTTPBasicAuth(username, password))
```

**Key Methods**:
- `get_customer_data_by_id()` - Fetch single customer
- `get_sale_orders_by_date()` - Fetch sale orders by date
- `get_work_orders_by_date()` - Fetch work orders by date
- `get_vehicles_by_date()` - Fetch vehicles by date
- `get_documents_by_id()` - Fetch vehicle documents
- `get_rent_orders_by_date()` - Fetch rent orders by date
- `get_seller_by_id()` - Fetch seller/user data

**Error Handling**: All methods handle common HTTP status codes (404, 500, 502, 503, 504)

**Responsibilities**:
- HTTP Basic Authentication
- Making HTTP requests
- Parsing HTTP responses
- No business logic

### 2. Business Logic (Service Layer)

**Location**: `service/syscara_service.py`

The service layer implements business logic and coordinates data retrieval:

```python
# Example: Getting customers from multiple order types
def get_customer_data_from_orders(self, update_date, store_id, sync_offset):
    # 1. Use client to fetch from sale orders
    sale_orders = self.syscara_client.get_sale_orders_by_date(...)

    # 2. Use client to fetch from work orders
    work_orders = self.syscara_client.get_work_orders_by_date(...)

    # 3. Use client to fetch from rent orders
    rent_orders = self.syscara_client.get_rent_orders_by_date(...)

    # 4. Extract unique customer IDs and fetch full customer data
    # 5. Apply timestamp filtering (business rule)
    # 6. Combine and process data
    return customer_data_list
```

**Key Responsibilities**:
- Combines data from multiple sources
- Applies timestamp filtering (business rule)
- Handles nested data extraction (e.g., customers from orders)
- Coordinates data retrieval workflows
- Processes data according to business requirements

### 3. Orchestration (Manager Layer)

**Location**: `manager/syscara_manager.py`

The manager layer provides orchestration and delegation:

```python
# Example: Manager delegates to service layer
def get_customer_data_from_orders(self, update_date, store_id, sync_offset):
    # Simply delegate to service layer
    return self.syscara_service.get_customer_data_from_orders(
        update_date, store_id, sync_offset
    )
```

**Key Responsibilities**:
- Delegates to Service layer for business logic
- Provides clean interface to Task layer
- Handles cross-cutting concerns (coordination, logging)
- Orchestrates service calls if needed

**Note**: The manager layer is intentionally simple and focuses on delegation,
not business logic implementation.

### 4. Task Orchestration (Task Layer)

**Location**: `task/customer_sync.py`, `task/vehicle_sync.py`, etc.

Shared task helpers live in `task/sync_helper.py` and are reused across all sync modules.

Each task module implements a consistent pattern:

```python
class CustomerSync:
    def call(self):
        # 1. Read timestamp (last sync point)
        customer_ts = read_ts(TS['cust'])

        # 2. Fetch data from manager
        cust_data_list = fetch_data(self.syscara_manager, 'get_customer_data_from_orders', [...])

        # 3. Process through pipeline
        final_cust_data = process_pipeline(
            mandant=self.MANDANT,
            data=cust_data_list,
            extract_data=True,
            build_data=True,
            extend_data=True,
            attributes_file_path=ATTR['cust'],
            operator_file_path=EXT['cust']
        )

        # 4. Convert to CSV
        conv_to_csv_file(final_cust_data, ...)

        # 5. Update timestamp
        update_ts(TS['cust'])

        # 6. Execute ERP import (if enabled)
        if self.IMPORT_ACTIVE:
            run_erp_export(...)
```

### 4. Data Processing Pipeline

**Location**: `data_processing/`

#### Stage 1: Extract Attributes

**File**: `data_processing/extract_attributes.py`

Extracts specific fields from raw API data based on configuration:

```python
# Input: Raw API data with many fields
{
    "id": "12345",
    "name": "John Doe",
    "address": { "street": "Main St", "city": "Berlin" },
    "custom_field_1": "...",
    "custom_field_2": "..."
}

# Output: Only configured fields
{
    "customer_id": "12345",
    "customer_name": "John Doe",
    "customer_city": "Berlin"
}
```

#### Stage 2: Build Core Data

**File**: `data_processing/build_core_data.py`

Transforms extracted data:

```python
# Concatenation: Join list values
"phone_numbers": ["+49 123", "+49 456"]
# With config: concat = "part0 / part1"
# Becomes: "+49 123 / +49 456"

# Data Shifting: Move old values to new columns
"company_name": "New Company"
"old_company": "Old Company"
# With config: shift_data enabled
# Becomes: "company_name": "New Company", "old_company": "New Company", "old_company_legacy": "Old Company"
```

#### Stage 3: Extend Data

**File**: `data_processing/extend_data.py`

Adds tenant-specific and computed data:

```python
# Adds:
# - Mandant (tenant number)
# - Default values for missing fields
# - Computed fields (e.g., status codes)
# - Additional data from other sources
```

### 5. File Conversion

**Location**: `utils/convert_2_file.py`

Converts processed data to import format:

```python
# Input: List of dictionaries
[
    {"field1": "value1", "field2": "value2"},
    {"field1": "value3", "field2": "value4"}
]

# Output: CSV file (no header for ERP-Admin)
# value1,value2
# value3,value4

# Optional: XLSX debug file with headers
```

### 6. ERP Import

**Location**: `utils/erp_job_spec.py`

Generates and executes ERP-Admin batch job commands:

```python
# Command structure
ERPAdmin.exe /M=001 /I="import\syscara_customers_data_import.csv"
    /J="_syscara_Adressen_api_2_0.BPL"
    /NoFileNotExistError /NoLockError
```

## Timestamp Management

The system tracks the last sync point to avoid re-importing data:

```
logs/timestamps/
├── customer_timestamp.txt    # Last customer sync
├── vehicle_timestamp.txt     # Last vehicle sync
├── sale_timestamp.txt        # Last sale order sync
└── work_timestamp.txt        # Last work order sync
```

**Timestamp Comparison** (`utils/helper.py:cmp_ts_filter`):
- Compares last sync timestamp with data update timestamp
- Returns `True` if data should be skipped (already synced)
- Supports optional offset in minutes

## Error Handling Flow

```
┌─────────────────┐
│  Data Fetch     │──HTTP Error──▶ Print error message, return None
└─────────────────┘
        │
        ▼
┌─────────────────┐
│ Data Processing │──Config Error──▶ Print error, traceback, exit(1)
└─────────────────┘
        │
        ▼
┌─────────────────┐
│ File Conversion │──File Error──▶ PermissionError, exit(1)
└─────────────────┘
        │
        ▼
┌─────────────────┐
│   ERP Import    │──Job Error──▶ Print error details, continue
└─────────────────┘
```

## Data Flow Examples

### Customer Sync Example

```
1. Read timestamp: "2025-01-15 10:30:00"
2. Fetch sale orders updated since "2025-01-15"
3. Fetch work orders updated since "2025-01-15"
4. Extract customer IDs from orders
5. For each customer:
   - Check if order.update_timestamp > customer_timestamp
   - If yes, fetch full customer data
6. Process customers through pipeline
7. Save to CSV
8. Update timestamp to current datetime
9. Execute ERP-Admin import job
```

### Vehicle Sync Example

```
1. Read timestamp: "2025-01-15 10:30:00"
2. Fetch vehicles updated since "2025-01-15"
3. For each vehicle:
   - Fetch vehicle documents
   - Fetch document images (base64)
   - Decode and save images to files/
4. Process vehicles through pipeline
5. Save to CSV
6. Update timestamp
7. Execute ERP-Admin import job
```
