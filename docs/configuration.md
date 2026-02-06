# Configuration Documentation

## Configuration File Structure

The SysCara API integration system uses a hierarchical configuration system with multiple types of configuration files.

```
config/
├── config.json5                      # Main configuration (credentials, API settings)
├── constants_config.json5            # Shared constants across all configs
├── attributes_*.json5                # Field extraction mappings
│   ├── attributes_customer.json5
│   ├── attributes_sale_order.json5
│   ├── attributes_work_order.json5
│   ├── attributes_vehicle.json5
│   └── ...
└── extend_*.json5                    # Data extension rules
    ├── extend_customer_data.json5
    ├── extend_sale_order_data.json5
    ├── extend_work_order_data.json5
    ├── extend_vehicle_data.json5
    └── ...
```

## Main Configuration (`config.json5`)

The main configuration file contains connection settings and operational parameters.

```json5
{
    // SysCara API credentials
    "username": "api_user@example.com",
    "password": "api_password",

    // Module access (encrypted token)
    "module_key": "base64_encrypted_token",

    // Master password for decrypting module_key
    "master_password": "master_password_here",

    // ERP tenant number
    "mandant": "001",

    // Sync settings
    "sync_date": "",              // Optional: Force sync from specific date (YYYY-MM-DD)
    "sync_offset": 5,             // Optional: Timestamp offset in minutes
    "store_id": "001",            // Store ID to filter by (empty = all stores)

    // Operational settings
    "loop": true,                 // Continuous loop mode
    "intervall": 60,              // Minutes between loops (when loop=true)
    "import_active": true,        // Actually execute ERP import (false = dry run)

    // Module-specific settings
    "full_address_sync": false,   // Sync all addresses regardless of store
}
```

### Configuration Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `username` | string | SysCara API username |
| `password` | string | SysCara API password |
| `module_key` | string | Encrypted token controlling available modules |
| `master_password` | string | Password to decrypt module_key |
| `mandant` | string | ERP tenant number (e.g., "001") |
| `sync_date` | string | Optional specific date to sync from (YYYY-MM-DD format) |
| `sync_offset` | integer | Time offset in minutes for timestamp comparison |
| `store_id` | string | Store ID to filter data (empty string for all stores) |
| `loop` | boolean | Enable continuous loop mode |
| `intervall` | integer | Minutes to wait between loop iterations |
| `import_active` | boolean | Execute actual ERP import (false = dry run only) |
| `full_address_sync` | boolean | Sync all customer addresses regardless of store |

**Note**: Sync tasks reuse shared helpers in `task/sync_helper.py` for timestamps, pipeline processing, CSV output, and ERP export.

## Attributes Configuration Files

Attributes configuration files define which fields to extract from API responses and how to structure them.

### Example: `attributes_customer.json5`

```json5
{
    "main_label": "Kundenstamm",
    "attributes": {
        "customer_id": {
            "label": "id",
            "path": "",
            "type": "string",
            "description": "Unique customer identifier"
        },
        "customer_name": {
            "label": "name",
            "path": "",
            "type": "string",
            "description": "Customer name"
        },
        "customer_street": {
            "label": "street",
            "path": "address",
            "type": "string",
            "description": "Street address from nested address object"
        },
        "customer_city": {
            "label": "city",
            "path": "address",
            "type": "string",
            "description": "City from nested address object"
        },
        "customer_phone": {
            "label": "phone",
            "path": "",
            "type": "list",
            "concat": "part0 / part1",
            "description": "Concatenated phone numbers"
        },
        "company_name_legacy": {
            "label": "company_legacy",
            "subName": "company_name",
            "name": "company_name_old",
            "shift_data": true,
            "description": "Legacy company name (data shifting)"
        }
    }
}
```

### Attributes Configuration Fields

| Field | Description |
|-------|-------------|
| `label` | Field name in API response |
| `path` | Nested path for extracting data (e.g., "address.city") |
| `type` | Data type: "string", "list", "number" |
| `concat` | Template for concatenating list values (e.g., "part0 / part1") |
| `subName` | Original field name for data shifting |
| `name` | New field name for shifted data |
| `shift_data` | Enable data shifting for legacy compatibility |

### Path Extraction

The `path` parameter allows extracting nested data:

```json5
// API Response:
{
    "id": "12345",
    "contact": {
        "email": "user@example.com",
        "phone": "+49 123 456"
    }
}

// Configuration:
{
    "customer_email": {
        "label": "email",
        "path": "contact"  // Extracts contact.email
    }
}
```

### List Concatenation

The `concat` parameter joins list values using a template:

```json5
// API Response:
{
    "phone_numbers": ["+49 123", "+49 456", "+49 789"]
}

// Configuration:
{
    "all_phones": {
        "label": "phone_numbers",
        "type": "list",
        "concat": "part0 / part1 / part2"
    }
}

// Result: "+49 123 / +49 456 / +49 789"
```

### Data Shifting

Data shifting preserves old values when new values are found:

```json5
// API Response:
{
    "company_name": "New Company Name",
    "old_company_field": "Old Company Name"
}

// Configuration:
{
    "company_name_legacy": {
        "label": "company_name",
        "subName": "old_company_field",
        "name": "company_name_archived",
        "shift_data": true
    }
}

// Result:
{
    "old_company_field": "New Company Name",  // Overwritten by new value
    "company_name_archived": "Old Company Name"  // Old value preserved
}
```

## Extend Configuration Files

Extend configuration files define additional data transformations and tenant-specific customizations.

### Example: `extend_customer_data.json5`

```json5
{
    "operators": [
        {
            "type": "add",
            "field": "mandant",
            "value": "001",
            "description": "Add tenant number"
        },
        {
            "type": "default",
            "field": "customer_type",
            "value": "STANDARD",
            "description": "Set default customer type"
        },
        {
            "type": "format",
            "field": "customer_phone",
            "format": "replace('+49', '0')",
            "description": "Format phone number"
        },
        {
            "type": "lookup",
            "field": "customer_status",
            "source": "constants_config",
            "key": "status_mapping",
            "description": "Map status code to description"
        }
    ]
}
```

### Extend Operation Types

| Type | Description | Example |
|------|-------------|---------|
| `add` | Add a new field with a constant value | `{"field": "mandant", "value": "001"}` |
| `default` | Set default value if field is missing/empty | `{"field": "type", "value": "STANDARD"}` |
| `format` | Apply string formatting | `{"format": "replace('+49', '0')"}` |
| `lookup` | Lookup value from constants config | `{"source": "constants_config", "key": "mapping"}` |

## Constants Configuration (`constants_config.json5`)

Centralized constants shared across all configuration files.

```json5
{
    "mandant_default": "001",
    "country_code": "DE",
    "status_mapping": {
        "ACTIVE": "Active Customer",
        "INACTIVE": "Inactive Customer",
        "PROSPECT": "Potential Customer"
    },
    "payment_terms": {
        "NET30": "Net 30 Days",
        "NET14": "Net 14 Days"
    }
}
```

Constants are referenced in attributes configuration using special syntax:

```json5
{
    "customer_status_desc": {
        "label": "$constants.status_mapping",
        "path": "",
        "type": "lookup"
    }
}
```

## Configuration Management

### Loading Configuration

**Location**: `utils/config.py`

```python
# Load all configuration files from config/ directory
cfg_list, cfg_size = load_all()

# Pick a specific configuration by index
config = pick(cfg_list, index)
```

### Multiple Tenants

The system supports multiple configuration files for different tenants:

```
config/
├── config.json5           # Default configuration
├── config_mandant02.json5 # Tenant 002 configuration
└── config_mandant03.json5 # Tenant 003 configuration
```

The main loop cycles through all configurations:

```python
# In main.py
idx = int(os.getenv("CONFIG_INDEX", 0)) % cfg_size

# Process current tenant
config = pick(cfg_list, idx)
# ... perform sync ...

# Move to next tenant
idx = (idx + 1) % cfg_size
os.environ["CONFIG_INDEX"] = str(idx)
```

### Creating a New Configuration

Run the application with the `--init` flag to create a default configuration:

```bash
python main.py --init
```

This creates `config.json5` with default values.

## Configuration Best Practices

1. **Security**: Never commit `config.json5` with real credentials to version control
2. **Constants**: Use `constants_config.json5` for shared values
3. **Validation**: Test configuration changes with `import_active: false` first
4. **Documentation**: Add descriptions to all configuration fields
5. **Backward Compatibility**: Use data shifting instead of deleting fields
6. **Timestamps**: Use `sync_date` for one-time historical syncs, not for regular operation
7. **Store Filtering**: Set `store_id` to empty string only when all-store sync is needed

## Configuration Troubleshooting

| Issue | Possible Cause | Solution |
|-------|----------------|----------|
| "Invalid token or wrong master password" | Incorrect `master_password` | Verify master password matches the one used to encrypt `module_key` |
| No data imported | `sync_date` set to future date | Clear `sync_date` or set to past date |
| Wrong tenant data imported | Incorrect `mandant` value | Verify `mandant` matches target ERP tenant |
| Import times out | Too much data due to empty `sync_date` | Set appropriate `sync_date` or use `sync_offset` |
| Module not executing | `module_key` doesn't include module | Update `module_key` to include required modules |
