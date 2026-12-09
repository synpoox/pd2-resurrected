# STARTING GRAPHICS stall in D2RLoader 1.4

The stall reproduced on D2R 3.4/95032, image timestamp 0x69a774a9, with the 2.5D assets and LOD table from next at b5976920. The report measured 85.87 seconds from HD entity-pool initialization to removal of 27,502 shipped LOD records. The same interval reached 109.57 seconds in Slot5 with 28,501 records. [#3124](https://github.com/synpoox/pd2-resurrected/issues/3124)

## Where the time goes

D2RCore revalidates saved model LODs on every launch, including when core-rules reports that every shipped entry is current. Its reconciliation routine builds each saved LOD's filename, resolves it through the game's file overlay, opens the model, checks its size and 48-byte header against the saved size and checksum, then closes the file. It also probes replacement paths to decide which shipped table entries to remove. The loader prints the remove and add totals after these checks. In the slow and warm junction runs, removal and insertion both logged in the same millisecond.

D2RCore 1.4.0-beta, SHA-256 prefix ee2ad5b74b4c, started at the same build as the analyzed image. DbgHelp stack samples from the startup thread and Ghidra's function boundaries give this call chain. The D2RLoader addresses are return PCs inside the game's file overlay.

~~~text
GameGraphics → Initializing runtime render context
  D2RCore!0x22ba60  LOD table initialization callback
    D2RCore!0x2263d0  Reconcile saved records and the shipped table
      D2RCore!0x5dd5f0  Open each saved LOD through the file overlay
        D2RLoader+0xa00e34 → +0x115139c → +0x115ebf0 → +0x11c8c31
          KERNELBASE!CreateFileW → ntdll!NtCreateFile
      D2RCore!0x22e0f0 → 0x22e950 → 0x22f3d0  Probe replacement paths
        D2RCore+0x5b5a6a → +0x1302f → KERNELBASE!GetFileAttributesW
~~~

| Slow launch sample window | 1.4.0 junctions, current cache | 1.4.0 ordinary files, fresh cache | 1.4.1 newly copied model files, current cache |
| --- | ---: | ---: | ---: |
| CreateFileW / GetFileAttributesW / other samples | 43 / 6 / 1 | 167 / 11 / 2 | 172 / 5 / 3 |
| Elapsed wall time | 6.114 s | 22.328 s | 22.441 s |
| Startup-thread CPU time | 0.750 s | 2.062 s | 2.703 s |
| Added read operations / bytes | 1,753 / 84,144 | 6,056 / 290,688 | 7,050 / 338,400 |

The I/O counters average exactly 48 bytes per read in each window. The startup thread used 9–12% of one core and spent most samples waiting for serial file opens. On 1.4.1-beta, the captured return PCs through D2RCore were 0x22bef9, 0x226b03 and 0x5f51d4, followed by the same game file-overlay frames and CreateFileW. The comparison measures Windows open latency. The contribution of individual filesystem filters and storage is unresolved.

## Startup measurements

Reconcile is the interval from HD entity-pool initialization to the message that shipped records were removed. Startup ends at the loader's startup-complete message. The tested ordinary-file layout copied 28,498 models and 1,519 textures into real directories. It reused the same installed slot and matching mod data. OS cache state was not forced or flushed.

| D2RLoader / layout | Saved cache before launch | Reconcile | GameGraphics | Startup |
| --- | --- | ---: | ---: | ---: |
| 1.4.0 / junctions, initial launch | current | 109.57 s | 110.85 s | 122.46 s |
| 1.4.0 / junctions, immediate restart | current | 12.85 s | 13.39 s | 23.62 s |
| 1.4.0 / ordinary files, first launch | absent, seeded at plugin load | 105.42 s | 109.11 s | 119.18 s |
| 1.4.0 / ordinary files, warm restart | current | 8.99 s | 13.61 s | 23.76 s |
| 1.4.0 / ordinary files, warm restart | stale secondary LOD, refreshed at plugin load | 9.09 s | 13.17 s | 23.51 s |
| 1.4.1 / ordinary files, loader update | current | 8.90 s | 13.34 s | 26.31 s |
| 1.4.1 / ordinary files, warm restart | current | 8.92 s | 13.01 s | 24.12 s |
| 1.4.1 / newly copied model files | current | 91.23 s | 94.62 s | 106.87 s |

The 1.4.1 retest changed the on-disk model copies while keeping the same path, bytes, textures and saved records. The slow open path returned despite the current saved cache. The unmodified 1.4.0 and 1.4.1 rows are the baseline for a future fix. [D2RLoader 1.4.1-beta](https://github.com/D2RLoader/D2RLoader/releases/tag/v1.4.1-beta)

The fresh launch seeded 28,501 records. The update test changed one secondary LOD's saved size and CRC ahead of launch. Core-rules reported one replacement and the resulting cache entry matched the shipped record. Both reached the menu with no bulk preparation or Streamer assertions in the captured logs. Fall of Caldeum (185) and the Canyon of Sescheron (188) rendered their HD floors, scenery and lighting on Hell after the stale-cache launch. The 46 focused model-record and 2.5D installer tests passed.

## Regression context and upstream work

The earlier fixes covered the bulk model preparation hang on real files, stale-record refresh, and keeping the installed LOD table in sync with changed map geometry. The slow launches here reached startup complete with the shipped model records accepted and no bulk model preparation. [#2732](https://github.com/synpoox/pd2-resurrected/issues/2732) · [#2735](https://github.com/synpoox/pd2-resurrected/pull/2735) · [#2747](https://github.com/synpoox/pd2-resurrected/pull/2747) · [#3043](https://github.com/synpoox/pd2-resurrected/issues/3043) · [#3067](https://github.com/synpoox/pd2-resurrected/issues/3067)

The change belongs in the D2RCore file-validation path. The public loader repository distributes binaries. A source build or a repaired upstream binary is needed for after-fix results. An upstream implementation should preserve the resolved overlay source and size/header validation, then measure which work can be batched or moved off the serial startup thread. It must still detect a replaced or missing file and handle the existing fallback path. [D2RLoader repository](https://github.com/D2RLoader/D2RLoader)

To validate an upstream build, repeat the junction and ordinary-file runs with current records, no root cache, and an older install's records. Check the remove/add counts, verify an updated secondary LOD is detected, scan the loader and Blizzard logs for the historical Streamer asserts, and inspect Caldeum and Frozen Forest in HD on Hell.
