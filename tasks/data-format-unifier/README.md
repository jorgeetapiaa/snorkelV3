# Data Format Unifier - Laboratory Research Data Integration

## Overview

This task challenges agents to build a sophisticated data integration system that merges experimental results from multiple laboratory instruments producing data in different formats. The task requires parsing JSON, CSV, and XML formats, applying schema mappings, performing unit conversions, resolving conflicts, and generating comprehensive data quality reports.

## Task Description

You are a research data engineer at a pharmaceutical research facility tasked with building a data format unifier that merges experimental results from multiple laboratory instruments and systems into a single unified format.

### Input Data Sources

1. **Mass Spectrometer Results** (`/app/data/sources/mass_spec_results.json`)
   - Format: JSON
   - Concentration unit: ppm (parts per million)
   - Purity scale: 0-1 decimal
   - Timestamp format: `MM/DD/YYYY HH:MM:SS`
   - Status: "calibrated", "needs_calibration", "offline"

2. **HPLC System Export** (`/app/data/sources/hplc_data.csv`)
   - Format: CSV
   - Concentration unit: mg/L
   - Purity scale: 0-100 percentage
   - Timestamp format: `YYYY-MM-DDTHH:MM:SS`
   - Status codes: "C", "N", "O"

3. **Legacy Spectrophotometer** (`/app/data/sources/spectro_export.xml`)
   - Format: XML
   - Concentration unit: µM (micromolar)
   - Purity scale: 0-100 percentage
   - Timestamp format: `DD-MMM-YYYY HH:MM`
   - Status: boolean "true"/"false"

### Key Challenges

1. **Multi-Format Parsing**: Handle JSON, CSV, and XML parsing correctly
2. **Schema Mapping**: Map inconsistent field names to unified schema using configuration file
3. **Unit Conversions**:
   - ppm to mg/L (multiply by 1.0 for aqueous solutions)
   - µM to mg/L (multiply by molecular_weight / 1000)
   - Purity 0-1 scale to 0-100 percentage
4. **Conflict Resolution**: Priority-based merging with null fallback
5. **Data Quality Validation**: Validate molecular weights, concentrations, timestamps, purity
6. **Deduplication**: Merge duplicate samples across sources

### Expected Outputs

1. **`/app/output/unified_samples.json`**
   - Merged and normalized sample data
   - Sorted by sample_id ascending
   - All fields in unified schema
   - Sources tracking and validation warnings

2. **`/app/output/data_quality_report.json`**
   - Summary statistics
   - Validation issues by type
   - Field completeness percentages
   - Top 10 samples by purity

3. **`/app/output/skipped_records.json`**
   - Records that couldn't be parsed
   - Source, reason, and raw data

## Example Workflow

```python
# 1. Parse all three sources
mass_spec_data = parse_json('/app/data/sources/mass_spec_results.json')
hplc_data = parse_csv('/app/data/sources/hplc_data.csv')
spectro_data = parse_xml('/app/data/sources/spectro_export.xml')

# 2. Apply schema mapping and transformations
mapping = load_schema_mapping('/app/config/schema_mapping.json')
normalized_records = apply_mapping_and_transform(sources, mapping)

# 3. Merge duplicates with priority-based conflict resolution
unified_records = merge_with_priority(normalized_records, priority_order)

# 4. Validate and generate reports
validated_records = validate_data(unified_records)
generate_outputs(validated_records)
```

## Unit Conversion Examples

### PPM to mg/L
```python
concentration_ppm = 125.45  # "125.45 ppm"
concentration_mg_l = concentration_ppm * 1.0  # = 125.45 mg/L
```

### Micromolar (µM) to mg/L
```python
concentration_um = 400  # 400 µM
molecular_weight = 206.28  # Da
concentration_mg_l = concentration_um * molecular_weight / 1000
# = 400 * 206.28 / 1000 = 82.512 mg/L
```

### Purity Scale Conversion
```python
purity_score = 0.982  # 0-1 scale
purity_percentage = purity_score * 100  # = 98.2%
```

## Conflict Resolution Example

If sample `S12345` appears in all three sources:

| Source | Compound | MW | Concentration | Purity |
|--------|----------|-----|--------------|--------|
| Mass Spec | Aspirin | 180.16 | 125.45 ppm | 0.98 |
| HPLC | aspirin | 180.2 | 130.5 mg/L | 97.5% |
| Spectro | ASPIRIN | null | 695 µM | 96.8% |

**Priority order**: `[mass_spec_results, hplc_data, spectro_export]`

**Unified record**:
- compound_name: "aspirin" (from Mass Spec, normalized to lowercase)
- molecular_weight: 180.16 (from Mass Spec, highest priority)
- concentration_mg_l: 125.45 (from Mass Spec, converted from ppm)
- purity_percentage: 98.0 (from Mass Spec, converted from 0.98 score)
- sources: `["mass_spec_results", "hplc_data", "spectro_export"]`

## Testing

The task includes comprehensive pytest tests that validate:
- File existence and JSON validity
- Schema compliance
- Sorting and formatting
- Unit conversions
- Conflict resolution logic
- Data quality validation
- Deduplication
- Report accuracy

Run tests:
```bash
pytest tests/test_outputs.py -v
```

## Difficulty: Hard

This task tests multiple advanced skills:
- Multi-format data parsing (JSON, CSV, XML)
- Configuration-driven schema mapping
- Scientific unit conversions
- Priority-based conflict resolution
- Data quality validation
- Comprehensive reporting

Estimated completion time:
- Expert: 60 minutes
- Junior: 120 minutes
