<div align="center">

<img src="warehouse_labels/public/images/logo.svg" width="100" alt="Warehouse Labels">

# Warehouse Labels

**Integrated warehouse management and label printing for ERPNext**

![Version](https://img.shields.io/badge/version-0.2.0-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Frappe](https://img.shields.io/badge/Frappe-v16-blue)
![ERPNext](https://img.shields.io/badge/ERPNext-v16-blue)

</div>

Warehouse Labels is an open-source Frappe application that
extends ERPNext with hierarchical storage location management,
configurable barcode labels, flexible export formats and
integrated network printing.

It is designed for workshops, warehouses, spare parts inventories
and businesses that need reliable physical identification of
items and storage locations.

## Features

### Warehouse location management

- Hierarchical physical storage locations
- Up to four physical hierarchy levels
- Configurable location prefixes and naming patterns
- Bulk creation of storage locations
- Automatic loose-stock locations for newly created groups
- Preview before creating warehouse records
- Native ERPNext Warehouse integration

### Label generation

- Item and warehouse labels
- Code 128 barcodes and QR codes
- Text-only labels
- Configurable label dimensions and fonts
- Optional descriptions and human-readable barcode text
- Directional arrows with individual or shared settings
- Geometrically centered barcodes
- Rendered label previews
- Batch generation and multiple copies

### Export formats

- PDF for individual labels and sheets
- PNG images and ZIP archives for batches
- Raster-based ZPL for compatible thermal printers

### Printer management

- Persistent printer profiles
- Configurable media dimensions and margins
- Configurable printer resolution
- Multiple independent CUPS print servers
- Printer rotation and offset calibration
- Direct printing for supported, calibrated tape profiles
- IPP-based print job status monitoring

### Print history and reliability

- Persistent print job records
- Stored label references and rendering parameters
- Request fingerprints and PDF checksums
- Unique request identifiers
- Duplicate submission protection
- Concurrent request handling
- No automatic resubmission after uncertain CUPS responses
- Scheduled print status updates

### User interface

- Dedicated application dashboard
- Native Frappe dock and sidebar navigation
- Integration with Item and Warehouse views
- Permission-aware configuration and dashboard access
- English and German translations

## Compatibility

| Component | Support |
| --- | --- |
| Frappe Framework | Version 16 |
| ERPNext | Version 16 |
| Python | 3.14 |
| PDF and PNG | Implemented |
| ZPL export | Implemented |
| CUPS / IPP | Implemented |
| Brother PT-P700, 24 mm tape | Hardware tested |
| Other Brother tape widths | Profiles supported, calibration required |
| Zebra-compatible printers | ZPL export, hardware validation pending |

Other framework versions and printer models have not been
validated.

## Installation

An existing Frappe and ERPNext v16 installation is required.

From your Bench directory:

```bash
bench get-app --branch v0.2.0 \
    https://github.com/bebbo666/warehouse-labels.git

bench --site YOUR_SITE install-app warehouse_labels
bench --site YOUR_SITE migrate
bench build --app warehouse_labels
bench --site YOUR_SITE clear-cache
```

Restart the application processes using the process manager
configured for your installation.

For direct printing on Debian or Ubuntu, install the CUPS
client utilities on the application server:

```bash
sudo apt install cups-client cups-ipp-utils
```

A local CUPS daemon is not required when using a remote
CUPS print server.

## Getting started

1. Open Warehouse Labels from the Frappe application screen.
2. Configure physical warehouse roots and location prefixes.
3. Create printer profiles for your printers and media.
4. Create label layouts and configure their default settings.
5. Open an Item or Warehouse record.
6. Generate and preview the desired labels.
7. Export the labels or configure direct printing.

Existing warehouse structures are not automatically reorganized.

## Direct printing

Direct printing is disabled by default.

To configure direct printing:

1. Configure a reachable CUPS print server.
2. Create a Label Print Server record.
3. Configure the printer queue in a Label Printer Profile.
4. Set the actual printer resolution and media dimensions.
5. Calibrate rotation, margins and positional offsets.
6. Enable direct printing for the calibrated profile.
7. Enable direct printing in Warehouse Label Settings.

Printer profiles must be calibrated for the actual printer,
driver and media combination.

Direct printing is restricted to authorized administrators.
The application does not require sudo privileges for printing.

## Security

- Native Frappe document permissions
- Restricted direct printing and printer administration
- Explicitly configured print server destinations
- Validated printer queue names
- No shell execution for print commands
- No automatic retry of uncertain print submissions
- Database-enforced unique print request identifiers

Restrict network access to CUPS servers using appropriate
firewall rules and server-side access controls.

Print history can contain business information, including
item identifiers, warehouse references and printer configuration.
Apply appropriate access controls and retention policies.

## Known limitations

- Hardware validation currently covers the Brother PT-P700
  with 24 mm tape.
- Other tape widths require individual calibration.
- Narrow media may not accommodate readable barcodes.
- Zebra hardware has not yet been tested.
- Physical barcode scanning has not yet been validated.
- Direct printing currently supports the calibrated Brother
  tape PDF workflow.
- CUPS job acceptance does not guarantee physical printing.
- IPP completion counters may differ from actual label counts.
- An uncertain print submission requires manual verification.
- Existing stock-bearing warehouses are not automatically
  converted into warehouse groups.

## Development

Warehouse Labels is implemented as a standalone Frappe app
without modifying ERPNext or Frappe core files.

The application separates:

- Warehouse location services
- Label configuration
- Raster rendering
- Output adapters
- Printer calibration
- CUPS submission and IPP monitoring
- Frappe user interface integration

Automated tests cover rendering, calibration and output
generation. Integration validation includes permissions,
warehouse creation, print history and concurrent print requests.

## Contributing

Bug reports, feature suggestions and contributions are welcome.

When reporting printer-related issues, include the printer model,
driver, media dimensions, resolution and relevant error messages.

Do not include credentials, private business data or internal
network information in public issues.

## License

MIT License. See [license.txt](license.txt).
