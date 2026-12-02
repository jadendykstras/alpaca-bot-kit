# Remote checks, 2026-12-02 19:51

| step | status | last line |
|---|---|---|
| 00_install | ok | Successfully installed iniconfig-2.3.1 numpy-2.4.6 packaging-26.4 pandas-3.1.2 pluggy-1.7.0 pygments-2.21.0 pytest-9.2.0 python-dateutil-4.0 |
| 01_pytest | FAILED (exit 1) | 1 failed, 145 passed in 25.16s |
| 02_demo | ok | report: reports/demo_report.md |
| 02b_install_alpaca_py | ok | Successfully installed alpaca-py-0.45.0 annotated-types-0.8.0 certifi-2026.11.20 charset_normalizer-3.5.3 idna-3.20 msgpack-1.2.4 pydantic-2 |
| 03_alpaca_py_names | ok |  |
| 04_fetch_data | ok | DBC: 2745 daily bars, last 2026-12-02 |
| 05_validate_data | ok | OK | last bars: {'SPY': '2026-12-02', 'QQQ': '2026-12-02', 'IWM': '2026-12-02', 'EFA': '2026-12-02', 'EEM': '2026-12-02', 'VNQ': '2026-12-02 |
| 06_backtest | ok | report: reports/backtest_report.md |
| 07_gates | ok | report: reports/gates_report.md  (only a human can mark a module passed) |
