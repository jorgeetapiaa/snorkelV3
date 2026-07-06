# CLI reference

Binary: `/app/build/dpalloc`

## ingest-corpus

```
dpalloc ingest-corpus --data <dir> --store <dir>
```

## optimize-budget

```
dpalloc optimize-budget --data <dir> --store <dir> --sim-clock <iso> --generated-at <iso> --out <file>
```

## export-allocation-report

Alias of `optimize-budget` with identical flags and output schema.
