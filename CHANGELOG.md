# Changelog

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
