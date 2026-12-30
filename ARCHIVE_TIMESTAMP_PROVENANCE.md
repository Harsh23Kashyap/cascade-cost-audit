# A6 archive timestamp provenance

The saved extracted-archive validator reports 865 of 883 checks passed. Its 18 failures compare current filesystem modification times with the chain-6 window. The historical result remains unchanged.

A separate check of the supplied nested batch-21.zip found that all 18 raw block contents match the extracted files byte for byte. All 18 ZIP wall-clock timestamps fall within the logged chain window if interpreted in the log's +05:30 time zone. None of the extracted filesystem modification times does.

ZIP DOS timestamps do not encode a time zone. This comparison supports an archive-copy metadata explanation for the 18 failures. It cannot independently establish when model inference ran, and it does not turn the original validator into a pass. No files were retimestamped and no model was rerun.

The [per-block evidence](ARCHIVE_ZIP_PROVENANCE.json) includes hashes, ZIP wall times and the source archive hash. The original supplied archive is required to repeat this comparison.
