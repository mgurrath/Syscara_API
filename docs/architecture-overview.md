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
│  - High-level orchestration of data retrieval                              │
│  - Combines data from multiple order types                                 │
│  - Applies timestamp filtering to avoid duplicates                         │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                               Service Layer                                 │
│                         (service/syscara_service.py)                        │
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

### 4. Manager Layer (`manager/`)
- **SysCaraManager**: High-level data orchestration
  - Fetches data from multiple order types
  - Applies timestamp-based filtering
  - Coordinates between different data sources

### 5. Service Layer (`service/`)
- **SysCaraService**: HTTP client for SysCara API
  - Handles HTTP Basic Authentication
  - Provides methods for all API endpoints
  - Manages HTTP error responses

### 6. Data Processing (`data_processing/`)
Three-stage pipeline:
1. **ExtractAttributes**: Filters and maps fields based on configuration
2. **BuildCoreData**: Concatenates lists, shifts columns for legacy compatibility
3. **ExtendData**: Adds tenant-specific data and additional information

### 7. Utilities (`utils/`)
- **config.py**: Configuration file management
- **convert_2_file.py**: CSV/XLSX file conversion
- **paths.py**: Centralized path definitions
- **helper.py**: General helper functions (timestamp comparison, etc.)
- **erp_job_spec.py**: ERP-Admin batch job specification

### 8. Configuration (`config/`)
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

## External Dependencies

- **SysCara API**: REST API for CRM data (api.syscara.com)
- **BueroPlus ERP**: Target ERP system for imported data
- **ERP-Admin**: Windows application for batch imports (.BPL scripts)
