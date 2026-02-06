# SysCara API - Architecture Overview

## System Purpose

The SysCara API integration system synchronizes data between the **SysCara cloud-based CRM** and the **BueroPlus ERP system**. It fetches data (customers, vehicles, sale orders, work orders) from SysCara, processes it through a configurable pipeline, and imports it into the BueroPlus ERP system using ERP-Admin batch scripts.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Main Entry Point                                │
│                                 (main.py)                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Authentication                                  │
│                            (auth/authenticator.py)                           │
│  - Decrypts module access tokens using AES-256-GCM                          │
│  - Controls which sync modules are available                                │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                               Task Layer                                    │
│                    (task/customer_sync.py, sale_sync.py, etc.)              │
│  - Orchestrates sync operations for each data type                         │
│  - Manages timestamp tracking for incremental syncs                        │
│  - Executes ERP-Admin batch jobs                                            │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Manager Layer                                  │
│                         (manager/syscara_manager.py)                        │
│  - Orchestrates and delegates to service layer                             │
│  - Provides clean interface to task layer                                  │
│  - Handles cross-cutting concerns (logging, coordination)                  │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                               Service Layer                                 │
│                         (service/syscara_service.py)                        │
│  - Business logic and data operations                                      │
│  - Combines data from multiple order types                                 │
│  - Applies timestamp filtering and business rules                          │
│  - Coordinates data retrieval workflows                                    │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                               Client Layer                                  │
│                          (client/syscara_client.py)                         │
│  - HTTP client for SysCara REST API                                        │
│  - Handles authentication and error responses                              │
│  - Provides low-level data fetching methods                                │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SysCara REST API                                    │
│                   (api.syscara.com)                                         │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       │
                                       ▼ (after data fetch)
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Data Processing Pipeline                            │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐          │
│  │ ExtractAttributes│  │  BuildCoreData   │  │   ExtendData     │          │
│  │                  │  │                  │  │                  │          │
│  │ - Filter fields  │  │ - Concatenate    │  │ - Add tenant     │          │
│  │ - Map structure  │  │ - Shift columns  │  │   specific data  │          │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          File Conversion                                    │
│                    (utils/convert_2_file.py)                                │
│  - Convert data to CSV format                                              │
│  - Create XLSX debug files                                                 │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          ERP-Admin Import                                   │
│  - Execute .BPL batch scripts                                              │
│  - Import data into BueroPlus ERP                                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Key Components

### 1. Entry Point (`main.py`)
- Loads configuration files (supports multiple tenants)
- Iterates through configured modules (customer, vehicle, sale, work)
- Manages sync loop and intervals
- Cleans up temporary files

### 2. Authentication (`auth/`)
- **Authenticator**: Decrypts encrypted module access tokens
- Uses AES-256-GCM encryption with PBKDF2 key derivation
- Controls which sync modules are available for execution

### 3. Task Layer (`task/`)
Each sync type has a dedicated task class:
- **CustomerSync**: Syncs customer data from all order types
- **VehicleSync**: Syncs vehicle data and associated documents
- **SaleSync**: Syncs sale orders and seller information
- **Work**: Syncs work orders and associated equipment/positions

### 4. Client Layer (`client/`)
- **SyscaraClient**: HTTP client for SysCara API (Repository pattern)
  - Handles HTTP Basic Authentication
  - Makes raw API calls to SysCara REST API
  - Manages HTTP error responses
  - Returns raw data without business logic

### 5. Service Layer (`service/`)
- **SysCaraService**: Business logic and data operations
  - Combines data from multiple sources (e.g., customers from all order types)
  - Applies timestamp-based filtering and business rules
  - Coordinates data retrieval workflows
  - Processes data according to business requirements

### 6. Manager Layer (`manager/`)
- **SysCaraManager**: Orchestration and delegation
  - Provides clean interface to Task layer
  - Delegates to Service layer for business logic
  - Handles cross-cutting concerns (coordination, logging)
  - Orchestrates service calls

### 7. Data Processing (`data_processing/`)
Three-stage pipeline:
1. **ExtractAttributes**: Filters and maps fields based on configuration
2. **BuildCoreData**: Concatenates lists, shifts columns for legacy compatibility
3. **ExtendData**: Adds tenant-specific data and additional information

### 8. Utilities (`utils/`)
- **config.py**: Configuration file management
- **convert_2_file.py**: CSV/XLSX file conversion
- **paths.py**: Centralized path definitions
- **helper.py**: General helper functions (timestamp comparison, etc.)
- **erp_job_spec.py**: ERP-Admin batch job specification

### 8a. Task Helpers (`task/`)
- **sync_helper.py**: Shared task utilities (ERP export, timestamp read/update, data fetch, pipeline processing, CSV output)

### 9. Configuration (`config/`)
- **attributes_*.json5**: Field mapping and extraction rules
- **extend_*.json5**: Data extension and transformation rules
- **constants_config.json5**: Shared constants across configurations

## Data Flow

1. **Configuration Loading**: Load tenant-specific configuration
2. **Authentication**: Decrypt module access token
3. **Module Execution**: For each enabled module:
   a. Read last sync timestamp
   b. Fetch data from SysCara API (filtered by timestamp)
   c. Process data through pipeline (extract → build → extend)
   d. Convert to CSV format
   e. Update timestamp
   f. Execute ERP-Admin batch import (if enabled)
4. **Cleanup**: Remove temporary files
5. **Loop**: Process next tenant or wait for interval

## Supported Sync Modules

| Module | Description | Data Sources |
|--------|-------------|--------------|
| `customer` | Customer synchronization | Sale, Work, Rent orders |
| `vehicle` | Vehicle synchronization | Sale vehicles API |
| `sale` | Sale order synchronization | Sale orders API |
| `work` | Work order synchronization | Work orders API |

## Configuration Files

The system uses JSON5 configuration files for:
- **Field mapping**: Which fields to extract from API responses
- **Data transformation**: How to concatenate and format data
- **Tenant customization**: Per-tenant data adjustments

## Manager Responsibilities

The Manager layer follows the **orchestration pattern** and is responsible for:

### What Managers DO Handle:

1. **Orchestration and Delegation**
   - Coordinating between different services
   - Delegating to the appropriate service layer methods
   - Managing the flow of operations

2. **Cross-Cutting Concerns**
   - Logging and monitoring across service calls
   - Caching (if needed)
   - Transaction management (if needed)
   - Error handling and recovery coordination

3. **Interface Provision**
   - Providing a clean, simplified interface to the Task layer
   - Abstracting away service complexity
   - Facade pattern implementation

### What Managers DON'T Handle:

1. **Business Logic** (That's for the Service layer)
   - No data combining or transformation rules
   - No business rule implementation
   - No domain-specific operations

2. **Data Access** (That's for the Client layer)
   - No HTTP requests
   - No API communication
   - No raw data fetching

### Example: Proper Manager Usage

```python
# ✓ CORRECT: Manager delegates to service
class SysCaraManager:
    def get_customer_data_from_orders(self, update_date, store_id, sync_offset):
        return self.syscara_service.get_customer_data_from_orders(
            update_date, store_id, sync_offset
        )
```

### When to Add Logic to Manager vs Service:

| Scenario | Layer |
|----------|-------|
| Combining data from multiple sources | Service |
| Applying business rules (filtering, validation) | Service |
| Coordinating multiple service calls | Manager |
| Logging/tracking across operations | Manager |
| Making HTTP requests | Client |
| Handling authentication | Client |

### Key Principle

**Managers should be thin delegates.** If you find yourself adding business logic to a manager, consider moving it to the service layer instead.

## External Dependencies

- **SysCara API**: REST API for CRM data (api.syscara.com)
- **BueroPlus ERP**: Target ERP system for imported data
- **ERP-Admin**: Windows application for batch imports (.BPL scripts)
