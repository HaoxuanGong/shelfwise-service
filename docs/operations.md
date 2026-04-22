# Operations

## Storage

`JsonStore` writes through a temporary file and replaces the target file after
serialization succeeds. This avoids partially written JSON documents after most
single-process failures.

The current store does not coordinate concurrent writers. Run only one process
against a given JSON file unless a storage adapter with locking or transactions
is introduced.

## Catalog Imports

Catalog import data should use normalized product ids, integer prices in cents,
and non-negative stock counts. Older exports may include `is_active` instead of
`discontinued`; the model and migration helper both understand that shape.

## Authentication

Development tokens live in `auth.py`. Production deployments should replace
this with a real identity provider or an application-specific token store.

## Backups

Back up the JSON state file before running manual catalog changes. Audit log
entries are stored in the same document as products and orders.
