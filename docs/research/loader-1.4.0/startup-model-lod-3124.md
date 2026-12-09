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

## 1.3.1-beta baseline

The migration audit measured 10 seconds to the menu with plugins disabled. A saved test-slot run on D2R 3.4/95032 measured 10.34 seconds from the loader start line to `D2R startup complete`. That run rejected several current `next` plugins because they require a newer loader. Both numbers are loader controls with limited comparison to the full 1.4 build. [Migration runtime audit](lanes/r-runtime.md#smoke-differential)

## Parallel prewarm

Three separate file trees contained the same 28,498 ordinary 2.5D models. Each tree was installed in the same Slot5 path before its first launch. Textures, the loader and the saved records stayed the same. For the prewarm trials, 16 workers opened and read the first 48 bytes of each 2.5D model before starting D2RLoader. The elapsed times include enumerating and opening the files. The workload uses ordinary file reads and leaves D2RCore to perform its usual model validation.

| 1.4.0-beta trial | Prewarm | Reconcile | Loader startup | Total |
| --- | ---: | ---: | ---: | ---: |
| Newly copied files, control | 0 s | 109.02 s | 129.82 s | 129.82 s |
| Newly copied files, prewarm A | 8.98 s | 8.43 s | 21.92 s | 30.90 s |
| Newly copied files, prewarm B | 9.32 s | 8.41 s | 21.76 s | 31.08 s |
| Warm restart, direct control | 0 s | 8.71 s | 23.10 s | 23.10 s |

The loader removed and added 28,501 records in each trial. The checked-in tool also passed on a fourth set of newly copied models with the root records file absent. The tool read the model headers in 8.99 seconds. The loader seeded, validated and added all 28,501 shipped records and reached startup complete in a further 21.18 seconds without a Streamer assertion. Pass [the opt-in prewarm tool](../../../tools/prewarm_model_lod.py) the installed folder-style MPQ's `data` directory and launch the mod immediately afterward.

```powershell
py -3 tools/prewarm_model_lod.py 'D:/Games/Diablo II Resurrected/mods/PD2Resurrected/PD2Resurrected.mpq/data'
```

The launcher can use bounded prewarm once it knows the active mod and the install transaction is idle. Measure click-to-menu time and warm-launch overhead before making it a blanket default. A one-time installer pass only helps while the OS still has the relevant file state warm. The existing launcher already keeps live files when their installed hash matches the new release, so replacing fewer files is already part of its update path.

## Model deduplication

Full-file SHA-256 found 21,377 unique files among the 28,498 generated 2.5D models. The 7,121 duplicate paths are candidates for a generator change that rewrites scene references to the canonical model and regenerates both LOD data files. Deduplicating bytes on disk with hard links would still leave every model path for the loader to open. Canonical references need a map rebuild, reference checks and HD rendering tests to establish their startup benefit and asset parity.

## Packed MPQ trial

The loader supports packed mods. A 12.63 GB StormLib MPQ containing the same 32,167 files was recognized as packed by 1.4.0-beta. GameGraphics took 3.56 seconds on the second attempt, with neither of the usual model LOD reconciliation counts. The core-rules seed hook also failed to find shipped records because the plugin context identified the archive file as its mod directory. With the existing root cache still in place, both launches subsequently asserted in `Fog/Excel.cpp:180` on `data/global/excel/d2rloader/core-ui/automap.txt` and crashed before the menu. The tested packed layout did not meet the validation or startup criteria. [D2RLoader packaging documentation](https://d2rloader.net/docs.html#mod-author-tools)

## Regression context and runtime work

The earlier fixes covered the bulk model preparation hang on real files, stale-record refresh, and keeping the installed LOD table in sync with changed map geometry. The slow launches here reached startup complete with the shipped model records accepted and no bulk model preparation. [#2732](https://github.com/synpoox/pd2-resurrected/issues/2732) · [#2735](https://github.com/synpoox/pd2-resurrected/pull/2735) · [#2747](https://github.com/synpoox/pd2-resurrected/pull/2747) · [#3043](https://github.com/synpoox/pd2-resurrected/issues/3043) · [#3067](https://github.com/synpoox/pd2-resurrected/issues/3067)

Removing serial validation latency from the runtime itself requires D2RCore changes. The public loader repository distributes binaries. Parallel prewarm is a PD2R-side mitigation using the existing runtime. A runtime implementation should preserve the resolved overlay source and size/header validation, then measure which work can be batched or moved off the serial startup thread. It must still detect a replaced or missing file and handle the existing fallback path. [D2RLoader repository](https://github.com/D2RLoader/D2RLoader)

To validate an upstream build, repeat the junction and ordinary-file runs with current records, no root cache, and an older install's records. Check the remove/add counts, verify an updated secondary LOD is detected, scan the loader and Blizzard logs for the historical Streamer asserts, and inspect Caldeum and Frozen Forest in HD on Hell.
