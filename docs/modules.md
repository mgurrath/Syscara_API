# Module Documentation

## Available Sync Modules

The SysCara API integration system includes four main sync modules, each responsible for synchronizing a specific type of data between SysCara CRM and BueroPlus ERP.

## Module Overview

| Module | Class | Data Type | Sources |
|--------|-------|-----------|---------|
| `customer` | CustomerSync | Customer addresses | Sale, Work, Rent orders |
| `vehicle` | VehicleSync | Vehicles & documents | Vehicle API |
| `sale` | SaleSync | Sale orders & sellers | Sale orders API |
| `work` | Work | Work orders & equipment | Work orders API |

## Customer Module (`task/customer_sync.py`)

### Purpose
Synchronizes customer address data embedded in orders from SysCara to BueroPlus ERP.

### Data Sources
- **Sale Orders**: Customers from sales transactions
- **Work Orders**: Customers from service/work orders
- **Rent Orders**: Customers from rental orders

### Process Flow

```
1. Read last sync timestamp from logs/timestamps/customer_timestamp.txt
2. Fetch orders updated since timestamp (all three types)
3. Extract unique customer IDs from orders
4. For each customer:
   - Fetch full customer data from SysCara API
   - Apply timestamp filter to skip already-synced records
5. Process data through pipeline:
   - ExtractAttributes: Map customer fields
   - BuildCoreData: Concatenate address components
   - ExtendData: Add tenant-specific data
6. Convert to CSV format
7. Update timestamp
8. Execute ERP-Admin batch jobs:
   - _syscara_Adressen_api_2_0.BPL (update existing)
   - _syscara_Adressen_api_2_0_NEU.BPL (new customers only)
```

### Configuration Files
- **Attributes**: `config/attributes_customer.json5`
- **Extend**: `config/extend_customer_data.json5`
- **Timestamp**: `logs/timestamps/customer_timestamp.txt`

### Key Features
- **Store Filtering**: Can filter by `store_id` or sync all addresses
- **Full Address Sync**: `full_address_sync` flag overrides store filtering
- **Timestamp Offset**: `sync_offset` allows adjustment of sync timestamp
- **Deduplication**: Automatically handles duplicate customers across order types

### Example Configuration

```json5
{
    "mandant": "001",
    "sync_date": "",           // Empty = use timestamp file
    "sync_offset": 5,          // 5 minute offset
    "store_id": "001",         // Only store 001
    "full_address_sync": false,// Don't sync all addresses
    "import_active": true
}
```

## Vehicle Module (`task/vehicle_sync.py`)

### Purpose
Synchronizes vehicle data and associated documents/images from SysCara to BueroPlus ERP.

### Data Sources
- **Vehicles**: Vehicle master data from sale/vehicles API
- **Documents**: Vehicle documents (metadata)
- **Images**: Document images (base64-encoded files)

### Process Flow

```
1. Read last sync timestamp from logs/timestamps/vehicle_timestamp.txt
2. Fetch vehicles updated since timestamp
3. For each vehicle:
   a. Fetch vehicle document metadata
   b. Fetch document images (base64)
   c. Decode base64 and save to files/ directory
   d. Attach image file paths to vehicle data
4. Process data through pipeline:
   - ExtractAttributes: Map vehicle fields
   - BuildCoreData: Process document references
   - ExtendData: Add tenant-specific data
5. Convert to CSV format
6. Update timestamp
7. Execute ERP-Admin batch jobs:
   - _syscara_Vehicles_api_2_0.BPL
```

### Configuration Files
- **Attributes**: `config/attributes_vehicle.json5`
- **Attributes (Docs)**: `config/attributes_vehicle_doc.json5`
- **Extend**: `config/extend_vehicle_data.json5`
- **Timestamp**: `logs/timestamps/vehicle_timestamp.txt`

### Key Features
- **Document Handling**: Fetches and processes vehicle documents
- **Image Decoding**: Decodes base64 images and saves to disk
- **File Management**: Organizes images in `files/` directory
- **Error Handling**: Continues on individual document failures

### Document Processing

```python
# For each vehicle:
1. Get document metadata from API
2. For each document:
   - Fetch base64-encoded image
   - Decode base64 to binary
   - Save to files/ directory with unique name
   - Add file path to vehicle data
```

### Example Vehicle Data

```json
{
    "vehicle_id": "12345",
    "make": "BMW",
    "model": "X5",
    "vin": "WB123456789",
    "documents": [
        {
            "doc_id": "doc001",
            "doc_type": "registration",
            "image_path": "files/vehicle_12345_doc001.jpg"
        }
    ]
}
```

## Sale Module (`task/sale_sync.py`)

### Purpose
Synchronizes sale orders and associated seller/user data from SysCara to BueroPlus ERP.

### Data Sources
- **Sale Orders**: Order header and line items
- **Sellers**: Salesperson/user information

### Process Flow

```
1. Read last sync timestamp from logs/timestamps/sale_timestamp.txt
2. Fetch sale orders updated since timestamp
3. For each sale order:
   a. Extract order data
   b. Fetch seller information by seller_id
   c. Merge seller data into order
4. Process data through pipeline:
   - ExtractAttributes: Map sale order fields
   - BuildCoreData: Process line items and seller data
   - ExtendData: Add tenant-specific data
5. Convert to CSV format
6. Update timestamp
7. Execute ERP-Admin batch jobs:
   - _syscara_Verkauf_api_2_0.BPL
```

### Configuration Files
- **Attributes**: `config/attributes_sale_order.json5`
- **Attributes (Disc)**: `config/attributes_sale_order_disc.json5` (discounts)
- **Attributes (Selector)**: `config/attributes_sale_order_selector.json5`
- **Attributes (Equip)**: `config/attributes_sale_order_equip.json5` (equipment)
- **Extend**: `config/extend_sale_order_data.json5`
- **Extend (Seller)**: `config/extend_order_seller_data.json5`
- **Timestamp**: `logs/timestamps/sale_timestamp.txt`

### Key Features
- **Seller Enrichment**: Fetches and merges seller/user data
- **Line Items**: Processes sale order line items
- **Equipment**: Handles vehicle equipment data
- **Discounts**: Processes discount information
- **Multiple Tables**: Can generate multiple CSV files for related data

### Sale Order Data Structure

```json
{
    "order_id": "SO12345",
    "order_date": "2025-01-15",
    "customer_id": "CUST001",
    "seller": {
        "seller_id": "USER001",
        "seller_name": "John Doe",
        "seller_email": "john@example.com"
    },
    "line_items": [
        {
            "item_id": "ITEM001",
            "quantity": 1,
            "price": 50000
        }
    ],
    "equipment": [
        {
            "equip_code": "NAV",
            "equip_name": "Navigation System"
        }
    ]
}
```

## Work Module (`task/work.py`)

### Purpose
Synchronizes work orders, equipment, and position data from SysCara to BueroPlus ERP.

### Data Sources
- **Work Orders**: Service/work order headers
- **Positions**: Line items/positions within work orders
- **Equipment**: Equipment associated with work orders

### Process Flow

```
1. Read last sync timestamp from logs/timestamps/work_timestamp.txt
2. Fetch work orders updated since timestamp
3. For each work order:
   a. Extract order data
   b. Process positions/line items
   c. Extract equipment information
4. Process data through pipeline:
   - ExtractAttributes: Map work order fields
   - BuildCoreData: Process positions and equipment
   - ExtendData: Add tenant-specific data
5. Convert to CSV format (possibly multiple files)
6. Update timestamp
7. Execute ERP-Admin batch jobs:
   - _syscura_Work_api_2_0.BPL
```

### Configuration Files
- **Attributes**: `config/attributes_work_order.json5`
- **Attributes (Position)**: `config/attributes_work_order_position.json5`
- **Attributes (Position ID)**: `config/attributes_work_order_position_id.json5`
- **Attributes (Equip)**: `config/attributes_work_order_equip.json5`
- **Extend**: `config/extend_work_order_data.json5`
- **Extend (Position)**: `config/extend_work_order_position_data.json5`
- **Extend (Equip)**: `config/extend_work_order_equip_data.json5`
- **Timestamp**: `logs/timestamps/work_timestamp.txt`

### Key Features
- **Position Processing**: Handles multiple positions per work order
- **Equipment Tracking**: Processes equipment associated with work orders
- **Multiple CSV Files**: Can generate separate files for different data types
- **Warranty Handling**: Processes warranty information

### Work Order Data Structure

```json
{
    "work_order_id": "WO12345",
    "work_date": "2025-01-15",
    "customer_id": "CUST001",
    "vehicle_id": "V12345",
    "positions": [
        {
            "position_id": "POS001",
            "description": "Oil Change",
            "quantity": 1,
            "price": 89.00
        },
        {
            "position_id": "POS002",
            "description": "Tire Rotation",
            "quantity": 1,
            "price": 45.00
        }
    ],
    "equipment": [
        {
            "equip_id": "EQ001",
            "equip_name": "Hydraulic Lift"
        }
    ]
}
```

## Module Activation

Modules are activated through the encrypted `module_key` in the configuration:

```python
# In main.py
module_access = authenticator.authenticate(MODULE_KEY).lower()
# Returns: "customer_vehicle_sale_work" or subset like "customer_work"

# Split and execute available modules
available_modules = module_access.split('_')
# ['customer', 'vehicle', 'sale', 'work']

for module in available_modules:
    if module in module_tasks:
        task = module_tasks[module](syscara_manager, config)
        task.call()
```

## Module Execution Order

Modules are executed in the order specified in `module_key`:

```
customer_vehicle_sale_work  →  customer, then vehicle, then sale, then work
```

This order can be important when modules have dependencies (e.g., customers should be synced before orders).

## Common Module Features

All modules share these common features:

### Timestamp Management
- Each module maintains its own timestamp file
- Timestamps track the last successful sync point
- Timestamps are updated after successful data processing

### Error Handling
- HTTP errors are logged but don't stop the sync
- Data processing errors are logged with traceback
- ERP job errors are logged but don't stop subsequent operations

### Configuration
- All modules use the same configuration structure
- Module-specific settings are passed via config dict
- Each module has its own attributes and extend configs

### File Output
- All modules generate CSV files in the `import/` directory
- Optional XLSX debug files can be generated
- Files are named: `syscara_{module}_data_import.csv`

### Shared Helpers
- Common sync logic lives in `task/sync_helper.py`
- Helpers cover timestamp read/update, pipeline processing, CSV conversion, ERP export, and API fetch delegation

### ERP Integration
- All modules execute ERP-Admin batch jobs
- Jobs are defined as `.BPL` files in the ERP-Admin directory
- Flags: `/NoFileNotExistError`, `/NoLockError` are commonly used

## Adding a New Module

To add a new sync module:

1. **Create Task Class**: `task/new_sync.py`
   ```python
   class NewSync:
       def __init__(self, syscara_manager, config):
           # Initialize
       def call(self):
           # Execute sync
   ```
   - Reuse shared helpers from `task/sync_helper.py` for timestamps, pipeline, CSV, and ERP export

2. **Create Configuration Files**:
   - `config/attributes_new_type.json5`
   - `config/extend_new_type_data.json5`

3. **Add to Module Tasks**: In `main.py`
   ```python
   module_tasks = {
       'customer': CustomerSync,
       'vehicle': VehicleSync,
       'sale': SaleSync,
       'work': Work,
       'new': NewSync  # Add new module
   }
   ```

4. **Create Timestamp File**:
   ```python
   TS['new'] = os.path.join(BASE_DIR, 'logs', 'timestamps', 'new_timestamp.txt')
   ```

5. **Update Module Key**: Include 'new' in the encrypted `module_key`
