# Deployment and Operations Guide

## System Requirements

### Software Requirements

- **Python**: 3.8 or higher
- **ERP-Admin**: BueroPlus ERP-Admin application (Windows)
- **Operating System**: Windows (ERP-Admin is Windows-specific)

### Python Dependencies

```
requests         # HTTP client for API calls
json5            # JSON5 configuration file support
cryptography     # AES encryption for authentication
openpyxl         # XLSX file generation
```

Install dependencies:
```bash
pip install requests json5 cryptography openpyxl
```

## Installation

### 1. Clone or Extract Repository

```bash
git clone <repository-url>
cd SysCara_API
```

Or extract the archive to a directory.

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually:
```bash
pip install requests json5 cryptography openpyxl
```

### 4. Create Configuration File

```bash
python main.py --init
```

This creates `config.json5` with default values.

### 5. Edit Configuration

Edit `config.json5` with your settings:

```json5
{
    "username": "your_syscara_username",
    "password": "your_syscara_password",
    "module_key": "encrypted_module_key",
    "master_password": "master_password_for_key",
    "mandant": "001",
    "loop": true,
    "intervall": 60,
    "import_active": true
}
```

### 6. Verify Directory Structure

Ensure required directories exist:

```
SysCara_API/
├── config/          # Configuration files
├── import/          # CSV import files
├── files/           # Vehicle document images
├── _work/           # Temporary files
├── logs/            # Log files
│   └── timestamps/  # Timestamp tracking
├── auth/            # Authentication modules
├── service/         # API service layer
├── manager/         # Manager layer
├── task/            # Sync task modules (shared helpers in sync_helper.py)
├── data_processing/ # Data pipeline
└── utils/           # Utility functions
```

## Running the Application

### Interactive Execution

Run the application manually:

```bash
python main.py
```

The application will:
1. Load configuration
2. Authenticate module access
3. Execute enabled sync modules
4. Clean up temporary files
5. Loop (if configured) or exit

### Background Execution (Windows)

#### Method 1: Pythonw (No Console Window)

```bash
pythonw main.py
```

#### Method 2: Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., Daily at specific time)
4. Set action to `python main.py`
5. Start in: `C:\Users\mg\Documents\PycharmProjects\Erp-Admin\SysCara_API`

#### Method 3: Windows Service

Use tools like NSSM (Non-Sucking Service Manager):

```bash
nssm install SysCaraSync "C:\path\to\python.exe" "C:\path\to\main.py"
nssm start SysCaraSync
```

### Continuous Loop Mode

Configure in `config.json5`:

```json5
{
    "loop": true,
    "intervall": 60  // Minutes between loops
}
```

The application will:
1. Process all configured tenants
2. Wait for specified interval
3. Repeat

## Building Executable

### Using PyInstaller

Build a single executable:

```bash
pyinstaller --onefile \
  --add-data "config;config" \
  --add-data "_work;_work" \
  --add-data "import;import" \
  --add-data "files;files" \
  --name "Syscara" \
  --version-file version.txt \
  main.py
```

The executable will be in `dist/Syscara.exe`.

### Building with Logs

Build with logging enabled:

```bash
pyinstaller Syscara_log.spec
```

## Configuration Management

### Single Tenant Deployment

For a single ERP tenant:

1. Create `config.json5` with tenant settings
2. Run application normally

### Multi-Tenant Deployment

For multiple ERP tenants:

1. Create multiple config files:
   ```
   config/
   ├── config.json5
   ├── config_mandant02.json5
   └── config_mandant03.json5
   ```

2. Application will loop through all configs automatically

3. Or use environment variable to select specific config:
   ```bash
   set CONFIG_INDEX=1  # Use second config file
   python main.py
   ```

### Configuration Best Practices

1. **Security**: Never commit `config.json5` with real credentials
2. **Backup**: Keep backup copies of configuration files
3. **Version Control**: Use `.gitignore` to exclude `config.json5`
4. **Testing**: Use `import_active: false` for testing
5. **Documentation**: Document tenant-specific settings

## Operations

### Monitoring

#### Log Files

Check application logs:

```
logs/
└── timestamps/
    ├── customer_timestamp.txt    # Last customer sync
    ├── vehicle_timestamp.txt     # Last vehicle sync
    ├── sale_timestamp.txt        # Last sale sync
    └── work_timestamp.txt        # Last work sync
```

#### Timestamp Format

Timestamps are stored as:
```
2025-01-15 14:30:45
```

### Troubleshooting

#### Issue: "Invalid token or wrong master password"

**Cause**: Incorrect `master_password`

**Solution**:
1. Verify `master_password` in `config.json5`
2. Ensure `master_password` matches the one used to encrypt `module_key`

#### Issue: No data imported

**Cause**: Multiple possible causes

**Solutions**:
1. Check `sync_date` - clear if set to future date
2. Check `store_id` - ensure correct store filter
3. Check timestamps - verify correct sync point
4. Enable debug output with `import_active: false`
5. Check API connectivity manually

#### Issue: Import times out

**Cause**: Too much data to process

**Solutions**:
1. Set appropriate `sync_date` to limit data range
2. Use `sync_offset` to skip recent changes
3. Increase `intervall` between sync cycles
4. Run during off-peak hours

#### Issue: Module not executing

**Cause**: Module not included in `module_key`

**Solution**:
1. Verify `module_key` includes required modules
2. Update `module_key` with correct modules
3. Check authentication output for enabled modules

#### Issue: Permission errors

**Cause**: Files locked by ERP-Admin or other applications

**Solutions**:
1. Close ERP-Admin before running sync
2. Check for open CSV or XLSX files
3. Ensure file permissions are correct
4. Close any debug/_work files

#### Issue: API connection errors

**Cause**: Network or credential issues

**Solutions**:
1. Verify SysCara API credentials
2. Check network connectivity
3. Verify API endpoint availability
4. Check firewall/proxy settings

### Maintenance

#### Regular Maintenance Tasks

1. **Clean up temporary files**:
   ```bash
   del _work\*
   del import\*.csv
   ```

2. **Archive old timestamps** (if needed):
   ```bash
   move logs\timestamps\* logs\archive\
   ```

3. **Review logs** for errors or warnings

4. **Update configuration** as needed

5. **Test connectivity** periodically

#### Updating the Application

1. **Backup configuration**:
   ```bash
   copy config.json5 config.json5.backup
   ```

2. **Update code**:
   ```bash
   git pull
   # or extract new version
   ```

3. **Update dependencies**:
   ```bash
   pip install -r requirements.txt --upgrade
   ```

4. **Test with dry run**:
   Set `import_active: false` in config

5. **Restore configuration** if needed

## Security Considerations

### Credential Management

1. **Environment Variables**: Store credentials in environment variables
   ```bash
   set SYSCARA_USERNAME=api_user@example.com
   set SYSCARA_PASSWORD=secure_password
   ```

2. **Secrets Management**: Use tools like:
   - Azure Key Vault
   - AWS Secrets Manager
   - HashiCorp Vault

3. **File Permissions**: Restrict access to `config.json5`:
   ```bash
   icacls config.json5 /inheritance:r
   icacls config.json5 /grant:r %USERNAME%:F
   ```

### Module Access Control

The `module_key` uses AES-256-GCM encryption:
- Encrypts available module list
- Requires `master_password` for decryption
- Prevents unauthorized module activation

### Network Security

1. **HTTPS**: All API calls use HTTPS
2. **Proxy Support**: Configure proxy if required
3. **Firewall**: Allow outbound HTTPS to api.syscara.com

### Audit Logging

Consider implementing:
- API call logging
- Data change tracking
- User activity logging

## Performance Optimization

### Batch Size Optimization

For large datasets:
1. Use `sync_date` to limit range
2. Process during off-peak hours
3. Increase `intervall` between loops

### API Rate Limiting

If encountering rate limits:
1. Increase `intervall` in config
2. Implement exponential backoff
3. Contact SysCara for rate limit increases

### Database Performance

ERP-Admin import performance depends on:
- Database size
- Server resources
- Network latency

Optimize by:
- Running during off-peak hours
- Indexing database tables
- Optimizing .BPL batch scripts

## Backup and Recovery

### Configuration Backup

Backup configuration files regularly:
```bash
copy config.json5 backup\config_%DATE%.json5
```

### Timestamp Backup

Timestamps track sync points - backup regularly:
```bash
xcopy logs\timestamps backup\timestamps\ /E /I
```

### Recovery Procedure

1. **Restore configuration** from backup
2. **Restore timestamps** to resume from last sync
3. **Verify connectivity** before running
4. **Test with dry run** first

## Support and Resources

### Documentation

- **SysCara API**: `ERPAdmin Dokumentation V 3.46.pdf`
- **Project docs**: `docs/` directory

### Contact Support

For issues or questions:
1. Check documentation
2. Review logs for error details
3. Contact system administrator

### Version Information

Check version:
```bash
type version.txt
```
