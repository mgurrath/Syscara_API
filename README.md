# SysCara API Integration - Documentation

## Welcome

This documentation covers the SysCara API integration system that synchronizes data between the SysCara cloud-based CRM and the BueroPlus ERP system.

## Quick Start

1. **Installation**: See [Deployment Guide](docs/deployment.md#installation)
2. **Configuration**: See [Configuration](docs/configuration.md#main-configuration-configjson5)
3. **Running**: `python main.py`

## Documentation Index

### Overview

**[Architecture Overview](docs/architecture-overview.md)**
- High-level system architecture
- Component descriptions
- Data flow diagram
- Key concepts

### Data Flow

**[Data Flow Documentation](docs/data-flow.md)**
- End-to-end data flow
- Component-level flow details
- Timestamp management
- Error handling flow
- Real-world examples

### Configuration

**[Configuration Documentation](docs/configuration.md)**
- Configuration file structure
- Main configuration parameters
- Attributes configuration
- Extend configuration
- Constants management
- Multi-tenant setup
- Troubleshooting

### Modules

**[Module Documentation](docs/modules.md)**
- Customer sync module
- Vehicle sync module
- Sale sync module
- Work order sync module
- Module activation
- Adding new modules

### API Reference

**[API Reference](docs/api-reference.md)**
- SysCara REST API endpoints
- Authentication
- Data structures
- Error handling
- Service/manager implementation

### Operations

**[Deployment and Operations](docs/deployment.md)**
- System requirements
- Installation guide
- Running the application
- Building executables
- Configuration management
- Troubleshooting
- Security considerations
- Performance optimization

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Main Entry Point                         │
│                          (main.py)                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        Authentication                            │
│                   (auth/authenticator.py)                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Task Modules (4 types)                       │
│        customer │ vehicle │ sale │ work                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Manager Layer                               │
│               (manager/syscara_manager.py)                      │
│              - Orchestration & Delegation                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Service Layer                               │
│               (service/syscara_service.py)                      │
│              - Business Logic & Data Operations                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Client Layer                                │
│                (client/syscara_client.py)                       │
│              - HTTP Client (Repository Pattern)                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   SysCara REST API                              │
│                  (api.syscara.com)                              │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Reference

### Directory Structure

```
SysCara_API/
├── auth/                 # Authentication module
├── client/               # HTTP client layer (repository pattern)
├── config/               # Configuration files
├── data_processing/      # Data pipeline (extract, build, extend)
├── docs/                 # Documentation (this directory)
├── import/               # CSV import files
├── files/                # Vehicle document images
├── _work/                # Temporary files
├── logs/                 # Application logs
│   └── timestamps/       # Sync timestamp tracking
├── manager/              # Manager layer (orchestration)
├── service/              # Service layer (business logic)
├── task/                 # Sync task modules
├── utils/                # Utility functions
└── main.py               # Application entry point
```

### Key Files

| File | Purpose |
|------|---------|
| `main.py` | Application entry point |
| `config.json5` | Main configuration |
| `auth/authenticator.py` | Token decryption |
| `client/syscara_client.py` | HTTP client (API calls) |
| `service/syscara_service.py` | Business logic layer |
| `manager/syscara_manager.py` | Orchestration layer |
| `task/*_sync.py` | Sync task implementations |
| `task/sync_helper.py` | Shared sync task helpers (timestamps, pipeline, ERP export, CSV output) |
| `utils/convert_2_file.py` | CSV/XLSX conversion |

### Configuration Parameters

```json5
{
    "username": "api_user",           // SysCara API username
    "password": "api_password",       // SysCara API password
    "module_key": "encrypted_token",  // Encrypted module access
    "master_password": "master_key",  // Key for module_key
    "mandant": "001",                 // ERP tenant number
    "sync_date": "",                  // Optional: specific sync date
    "sync_offset": 5,                 // Timestamp offset (minutes)
    "store_id": "001",                // Store filter
    "loop": true,                     // Continuous mode
    "intervall": 60,                  // Loop interval (minutes)
    "import_active": true             // Execute ERP import
}
```

### Sync Modules

| Module | Description | Config Files |
|--------|-------------|--------------|
| `customer` | Customer addresses | attributes_customer.json5 |
| `vehicle` | Vehicles & documents | attributes_vehicle.json5 |
| `sale` | Sale orders & sellers | attributes_sale_order.json5 |
| `work` | Work orders & equipment | attributes_work_order.json5 |

### Common Commands

```bash
# Create default configuration
python main.py --init

# Run application
python main.py

# Run without console (Windows)
pythonw main.py

# Build executable
pyinstaller --onefile --add-data "config;config" --name "Syscara" main.py
```

## Getting Help

1. **Documentation**: Start with the relevant topic in this index
2. **Logs**: Check `logs/timestamps/` for sync status
3. **Configuration**: Verify `config.json5` settings
4. **API**: Test connectivity to api.syscara.com
5. **ERP-Admin**: Verify .BPL batch scripts are present

## Version Information

See `version.txt` for current version details.

## Changelog

Refer to `_History/` directory for change history.
