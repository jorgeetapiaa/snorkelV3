# API Examples

## List all apiaries

```bash
curl http://localhost:5000/api/apiaries
```

## List hives for one apiary

```bash
curl "http://localhost:5000/api/hives?apiaryId=REPLACE_WITH_APIARY_ID"
```

## Preview all active hive recommendations

```bash
curl http://localhost:5000/api/recommendations/preview
```

## Preview inactive and active hives

```bash
curl "http://localhost:5000/api/recommendations/preview?includeInactive=true"
```
