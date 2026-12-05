# Changelog

## [0.2.0] - 2026-12-05

### Added

- Persistent printer profiles and label layouts.
- Configurable physical warehouse roots and location prefixes.
- Four-level physical warehouse hierarchy.
- Automatic loose-stock locations for new warehouse groups.
- Shared raster renderer for PDF, PNG and ZPL.
- Configurable barcode, QR code and text-only labels.
- Directional arrows and rendered label previews.
- Multiple CUPS print servers.
- Printer rotation and positional calibration.
- Direct printing for calibrated Brother tape profiles.
- Persistent print history and rendering snapshots.
- IPP print job status monitoring.
- Scheduled status updates.
- Unique request identifiers and duplicate submission protection.
- Concurrent print request handling.
- Dedicated application dashboard.
- Application logo and native dock and sidebar navigation.
- Extended German translations.

### Changed

- Improved label rendering and barcode positioning.
- Improved warehouse generation and hierarchy validation.
- Improved print configuration and batch printing dialogs.
- Improved permission-aware application navigation.

### Fixed

- Concurrent duplicate request handling.
- Stale database transaction handling after concurrent inserts.
- Dashboard compatibility with Frappe v16 aggregate queries.
- Dashboard HTTP request method.
- Duplicate print status columns.
- Label preview initialization and required-field handling.

### Validation

- Brother PT-P700 with 24 mm tape hardware tested.
- Concurrent request protection verified using independent
  processes and real database transactions.
- Native application navigation and German interface validated.

### Known limitations

- Additional tape widths require hardware calibration.
- Zebra hardware and physical barcode scanning remain untested.
- Uncertain CUPS submissions require manual verification.
- Direct printing is limited to the supported calibrated
  tape PDF workflow.

## v0.1.0

Initial functional release for ERPNext 16.

### Labels

- Item and warehouse barcode labels.
- Code 128 and QR code support.
- Single and batch label generation.
- PDF output for roll labels and A4 sheets.
- ZPL output for 203 and 300 dpi printers.
- Item and warehouse form and list integration.
- Warehouse tree integration.
- Native barcode resolution and permission checks.
- Configurable label dimensions and copy counts.

### Warehouse location generator

- Flat and hierarchical warehouse structures.
- Shelf, cabinet, drawer, box and container presets.
- Custom numbering patterns and start numbers.
- Stock account inheritance and selection.
- Preview before creation.
- Conflict detection and idempotent creation.
- Transactional warehouse creation.
- Optional label printing after creation.

### Localization

- English user interface.
- German translations.

### Known limitations

- Physical printer and scanner compatibility has not
  been fully validated.
- Mobile browser acceptance is pending.
- Long Code 128 symbols may require larger labels,
  higher print resolution or QR codes.
- Label height is currently limited to at least 25 mm.
- The generator supports up to 500 generated records,
  while the label dialog supports up to 100 selections
  per batch.
- Direct network printing is not implemented.
- Persistent printer profiles and label layouts are
  not implemented.
- Full localization and end-to-end browser acceptance
  are not yet complete.
- Advanced nested location generation and controlled
  warehouse renaming are not implemented.
