# API Reference

## Architecture Layers

The SysCara API integration system uses a three-layer architecture for API communication:

### 1. Client Layer (`client/`)
- **File**: `client/syscara_client.py`
- **Purpose**: HTTP client for making raw API calls
- **Responsibilities**:
  - HTTP Basic Authentication
  - Making GET requests to SysCara API endpoints
  - Handling HTTP status codes and errors
  - Returning raw JSON responses
- **No business logic** - pure HTTP communication

### 2. Service Layer (`service/`)
- **File**: `service/syscara_service.py`
- **Purpose**: Business logic and data operations
- **Responsibilities**:
  - Combining data from multiple sources
  - Applying business rules (timestamp filtering, etc.)
  - Coordinating data retrieval workflows
  - Processing data according to business requirements
- **Uses**: Client layer for HTTP operations

### 3. Manager Layer (`manager/`)
- **File**: `manager/syscara_manager.py`
- **Purpose**: Orchestration and delegation
- **Responsibilities**:
  - Delegates to Service layer
  - Provides clean interface to Task layer
  - Handles cross-cutting concerns
- **Uses**: Service layer for business logic

### Task Helpers (`task/`)
- **File**: `task/sync_helper.py`
- **Purpose**: Shared task utilities for ERP export, timestamps, pipeline processing, and CSV output

## SysCara REST API

The SysCara API integration system communicates with the SysCara cloud-based CRM system via a REST API.

## Base URL

```
https://api.syscara.com
```

## Authentication

All API requests use **HTTP Basic Authentication**.

```python
from requests.auth import HTTPBasicAuth

auth = HTTPBasicAuth(username, password)
response = requests.get(url, auth=auth)
```

### Credentials
- **Username**: Configured in `config.json5`
- **Password**: Configured in `config.json5`
- **Encoding**: Standard HTTP Basic Auth (Base64-encoded)

## API Endpoints

### Customer Endpoints

#### Get Customer by ID

Fetch a single customer by their unique identifier.

```
GET /crm/customers/?customer_id={customer_id}
```

**Parameters**:
- `customer_id` (string): Unique customer identifier

**Response**: `200 OK`
```json
{
    "id": "12345",
    "name": "John Doe",
    "address": {
        "street": "Hauptstraße 1",
        "city": "Berlin",
        "zip": "10115",
        "country": "DE"
    },
    "contact": {
        "email": "john.doe@example.com",
        "phone": "+49 30 12345678"
    },
    "date": {
        "created": "2025-01-10 10:00:00",
        "update": "2025-01-15 14:30:00"
    }
}
```

**Implementation**: `client/syscara_client.py:get_customer_data_by_id()`

#### Get Customers by Date

Fetch customers updated on or after a specific date.

```
GET /crm/customers/?update={date}&store={store_id}
```

**Parameters**:
- `update` (string): Date in YYYY-MM-DD format
- `store` (string): Store ID to filter by (empty = all stores)

**Response**: `200 OK`
```json
{
    "CUST001": {
        "id": "CUST001",
        "name": "John Doe",
        ...
    },
    "CUST002": {
        "id": "CUST002",
        "name": "Jane Smith",
        ...
    }
}
```

**Implementation**: `service/syscara_service.py:get_customer_data_by_date()`

### Sale Order Endpoints

#### Get Sale Orders by Date

Fetch sale orders updated on or after a specific date.

```
GET /sale/orders/?update={date}&store={store_id}
```

**Parameters**:
- `update` (string): Date in YYYY-MM-DD format
- `store` (string): Store ID to filter by

**Response**: `200 OK`
```json
{
    "SO001": {
        "uid": "SO001",
        "date": {
            "created": "2025-01-10 10:00:00",
            "update": "2025-01-15 14:30:00"
        },
        "customer": {
            "id": "CUST001"
        },
        "seller_id": "USER001",
        "items": [...]
    }
}
```

**Implementation**: `service/syscara_service.py:get_sale_orders_by_date()`

#### Get Sale Order by UID

Fetch a specific sale order by its unique identifier.

```
GET /sale/orders/?uid={uid}
```

**Parameters**:
- `uid` (string): Sale order unique identifier

**Response**: `200 OK`
```json
{
    "uid": "SO001",
    "date": {...},
    "customer": {...},
    "items": [...]
}
```

**Implementation**: `service/syscara_service.py:get_sale_orders_by_uid()`

### Work Order Endpoints

#### Get Work Orders by Date

Fetch work orders updated on or after a specific date.

```
GET /work/orders/?update={date}&store={store_id}
```

**Parameters**:
- `update` (string): Date in YYYY-MM-DD format
- `store` (string): Store ID to filter by

**Response**: `200 OK`
```json
{
    "WO001": {
        "uid": "WO001",
        "date": {
            "created": "2025-01-10 10:00:00",
            "update": "2025-01-15 14:30:00"
        },
        "customer": {
            "id": "CUST001"
        },
        "vehicle_id": "V12345",
        "positions": [...]
    }
}
```

**Implementation**: `service/syscara_service.py:get_work_orders_by_date()`

#### Get Work Order by ID

Fetch a specific work order by its identifier.

```
GET /work/orders/?uid={uid}
```

**Parameters**:
- `uid` (string): Work order unique identifier

**Response**: `200 OK`
```json
{
    "uid": "WO001",
    "date": {...},
    "customer": {...},
    "positions": [...]
}
```

**Implementation**: `service/syscara_service.py:get_work_orders_by_id()`

### Rent Order Endpoints

#### Get Rent Orders by Date

Fetch rent orders updated on or after a specific date.

```
GET /rent/orders/?update={date}&store={store_id}
```

**Parameters**:
- `update` (string): Date in YYYY-MM-DD format
- `store` (string): Store ID to filter by

**Response**: `200 OK`
```json
{
    "RO001": {
        "uid": "RO001",
        "date": {
            "created": "2025-01-10 10:00:00",
            "update": "2025-01-15 14:30:00"
        },
        "customer": {
            "id": "CUST001"
        },
        "vehicle_id": "V12345",
        "rent_start": "2025-01-15",
        "rent_end": "2025-01-20"
    }
}
```

**Implementation**: `service/syscara_service.py:get_rent_orders_by_date()`

### Vehicle Endpoints

#### Get Vehicles by Date

Fetch vehicles updated on or after a specific date.

```
GET /sale/vehicles/?update={date}&store={store_id}
```

**Parameters**:
- `update` (string): Date in YYYY-MM-DD format
- `store` (string): Store ID to filter by

**Response**: `200 OK`
```json
{
    "V001": {
        "id": "V001",
        "vin": "WB123456789",
        "make": "BMW",
        "model": "X5",
        "year": 2024,
        "price": 75000,
        "date": {
            "created": "2025-01-10 10:00:00",
            "update": "2025-01-15 14:30:00"
        }
    }
}
```

**Implementation**: `service/syscara_service.py:get_vehicles_by_date()`

### Document Endpoints

#### Get Documents

Fetch document metadata or file content.

```
GET /data/docs/?ad_id={ad_id}&mod={mod}&doc_id={doc_id}
```

**Parameters**:
- `ad_id` (string): Vehicle/asset ID
- `mod` (string): Module (e.g., "sale/ads")
- `doc_id` (string): Document ID (empty for metadata query)

**Response - Metadata** (`mod` provided): `200 OK`
```json
[
    {
        "doc_id": "DOC001",
        "doc_type": "registration",
        "filename": "registration.jpg",
        "created": "2025-01-10 10:00:00"
    }
]
```

**Response - File Content** (`mod` empty): `200 OK`
```
(base64-encoded image data)
```

**Implementation**: `service/syscara_service.py:get_documents_by_id()`

### User/Seller Endpoints

#### Get User by ID

Fetch user/seller information.

```
GET /data/users/?user_id={user_id}
```

**Parameters**:
- `user_id` (string): User identifier

**Response**: `200 OK`
```json
{
    "user_id": "USER001",
    "username": "jdoe",
    "name": "John Doe",
    "email": "john.doe@example.com",
    "role": "Salesperson"
}
```

**Implementation**: `service/syscara_service.py:get_seller_by_id()`

## HTTP Status Codes

### Success Responses

| Code | Description |
|------|-------------|
| `200 OK` | Request successful, data returned |

### Error Responses

| Code | Description | Handling |
|------|-------------|----------|
| `404 Not Found` | Endpoint or resource not found | Log error, return None |
| `500 Internal Server Error` | Server encountered an error | Log error, return None |
| `502 Bad Gateway` | Invalid upstream response | Log error, return None |
| `503 Service Unavailable` | Server overloaded or maintenance | Log error, return None |
| `504 Gateway Timeout` | Server response timeout | Log error, return None |

### Error Handling Implementation

All service methods implement consistent error handling:

```python
def get_customer_data_by_id(self, customer_id):
    url = f"https://api.syscara.com/crm/customers/?customer_id={customer_id}"
    try:
        response = requests.get(url, auth=self.auth)
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404:
            print("Request failed [404]: The API endpoint was not found...")
        elif response.status_code == 500:
            print("Request failed [500]: The server encountered an internal error...")
        # ... additional status codes
    except Exception as e:
        print(f"An error occurred: {str(e)}")
```

## Data Structures

### Date Object

All entities include a `date` object with timestamps:

```json
{
    "date": {
        "created": "2025-01-10 10:00:00",  // Entity creation timestamp
        "update": "2025-01-15 14:30:00"    // Last update timestamp
    }
}
```

**Usage**: The `update` timestamp is used for incremental synchronization.

### Customer Object

```json
{
    "id": "CUST001",
    "name": "John Doe",
    "type": "PRIVATE",
    "address": {
        "street": "Hauptstraße 1",
        "city": "Berlin",
        "zip": "10115",
        "country": "DE"
    },
    "contact": {
        "email": "john.doe@example.com",
        "phone": ["+49 30 12345678", "+49 171 1234567"]
    },
    "date": {
        "created": "2025-01-10 10:00:00",
        "update": "2025-01-15 14:30:00"
    }
}
```

### Order Object (Sale/Work/Rent)

All order types share a common structure:

```json
{
    "uid": "ORDER001",
    "date": {
        "created": "2025-01-10 10:00:00",
        "update": "2025-01-15 14:30:00"
    },
    "customer": {
        "id": "CUST001"
    },
    "store_id": "001",
    // Order-specific fields
}
```

## API Rate Limits

The SysCara API may implement rate limiting. If you encounter `429 Too Many Requests` responses:

1. Increase the `intervall` in `config.json5`
2. Reduce the number of concurrent API calls
3. Implement exponential backoff

## API Versioning

The current implementation uses SysCara API version documented in **ERPAdmin Dokumentation V 3.46.pdf**.

API endpoints may change over time. Monitor for:
- Endpoint path changes
- Response structure changes
- New fields or deprecated fields

## Service Layer Implementation

**Location**: `service/syscara_service.py`

The `SysCaraService` class wraps all API calls:

```python
class SysCaraService:
    def __init__(self):
        # Load credentials from config
        with open(CONFIG_PATH, 'r') as config_file:
            config = json5.load(config_file)
        self.username = config.get("username")
        self.password = config.get("password")
        self.auth = HTTPBasicAuth(self.username, self.password)

    # API methods...
```

## Manager Layer Implementation

**Location**: `manager/syscara_manager.py`

The `SysCaraManager` class orchestrates complex data retrieval:

```python
class SysCaraManager:
    def __init__(self):
        self.syscara_service = SysCaraService()

    def get_customer_data_from_orders(self, update_date, store_id, sync_offset):
        # Fetch from multiple order types
        # Apply timestamp filtering
        # Return consolidated customer data
```

## Testing API Connectivity

To test API connectivity independently:

```python
import requests
from requests.auth import HTTPBasicAuth

url = "https://api.syscara.com/crm/customers/?customer_id=TEST"
auth = HTTPBasicAuth("username", "password")

response = requests.get(url, auth=auth)
print(f"Status: {response.status_code}")
print(f"Response: {response.text}")
```
