# Optional mock-based test suite

This folder is kept separate from the application's normal `tests/` folder and is not referenced by the project documentation. It uses Python's built-in `unittest.mock` library to simulate SQL Server cursors/connections and MongoDB collections.

Run from the project root:

```bash
python -m unittest discover -s unittestmock -v
```

These are isolated unit tests. They do **not** connect to a live SQL Server or MongoDB instance and do not replace integration testing.
