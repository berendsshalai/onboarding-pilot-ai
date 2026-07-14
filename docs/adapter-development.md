# Adapter Development

Source adapters implement `fetch_records()` and return immutable `Record` objects. Adapters must validate configuration, avoid credential logging and never execute workflow-provided code.
