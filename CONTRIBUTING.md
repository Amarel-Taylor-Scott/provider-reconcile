# Contributing

Thanks for helping improve **provider-reconcile**!

## Dev setup

```bash
pip install -e ".[dev]"      # core + pytest/ruff (no network needed)
pytest -q                    # the suite runs fully offline
```

## Where things live

- **Normalizers** -> `provider_reconcile/model.py`
- **Entity resolution** -> `provider_reconcile/match.py`
- **Golden record + proposals** -> `provider_reconcile/reconcile.py`
- **Pipeline + verifier escalation** -> `provider_reconcile/pipeline.py`
- **Reporting** -> `provider_reconcile/report.py`
- **CSV/JSON loading** -> `provider_reconcile/io_sources.py`

Keep the core dependency-free; bring an LLM/human only via the `verifier` hook.

## Quality bar

- Add/extend tests in `tests/` (use `build_demo_records()` or small fixtures).
- `pytest -q` passes and `python -m compileall provider_reconcile` is clean.
