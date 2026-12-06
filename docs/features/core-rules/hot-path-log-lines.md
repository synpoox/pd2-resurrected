# core-rules hook list: Hot-path log lines (#1609)

Part of the [core-rules hook list](README.md) index.
<!-- split by docs/features/core-rules/_split.py (#2867) -->

## Hot-path log lines (#1609)

A log line per hit, arrow, missile, kill or drop stalls the game thread (D2RLoader flushes each line to disk, about 5 ms), so the plugins write none (#2101): a game check reads the item or unit state, a status counter, or a screenshot. Startup lines, warnings, errors and console-command replies still log; a warning a retry loop reaches again writes once per item (`plugin/common/log_once.h`). `tools/tests/test_hot_path_logging.py` fails if a sampler comes back.

