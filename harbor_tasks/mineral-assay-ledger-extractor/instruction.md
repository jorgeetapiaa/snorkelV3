# Mineral Assay Ledger Extractor

This task describes the relationship between a Mineral Assay Archive and its
derived observable artifacts. The archive is an immutable record located at
`/app/assay_archive.mar` and the derived artifacts reside under `/app`.

## Archive Structure

A Mineral Assay Archive contains one or more **Strata**, each representing a
distinct geological survey dataset. The archive at `/app/assay_archive.mar` is
fixed and its byte sequence never changes.

### Strata

Each stratum within the archive has the following properties:

- **Stratum Name**: A unique identifier containing only alphanumeric characters
  and underscores.
- **Dimensions**: The number of data rows and columns in the stratum's reading
  grid.
- **Markers**: Column identifiers that name each field in the reading grid.
- **Fusions**: Zero or more fused regions where a single reading spans multiple
  grid positions.
- **Readings**: The actual data values organized in a row-by-column grid.

### Stratum Delimiters

Within the archive, each stratum is bounded by opening and closing delimiters:

- Opening: `<< STRATUM: <name> >>`
- Closing: `<< END STRATUM >>`

The content between these delimiters contains:
1. A `DIMENSIONS:` line specifying `N rows, M columns`
2. A `MARKERS:` line listing column names separated by ` | `
3. A `FUSIONS:` line listing fused regions or the word `none`
4. A `READINGS:` line followed by the reading grid

### Reading Types

Each reading in the grid has one of four types, indicated by its prefix:

- **Epoch Readings** (`E{<value>}`): Temporal values representing Unix
  timestamps (seconds since 1970-01-01 00:00:00 UTC). These are always
  positive integers.

- **Magnitude Readings** (`M{<value>}`): Numeric measurements. The value
  within the braces is a decimal number that may have integer or fractional
  components.

- **Label Readings** (`L{<value>}`): Textual annotations. The value within
  the braces is arbitrary text that may contain any printable characters
  including commas, quotes, and colons.

- **Void Readings** (`_`): Absent or unmeasured values. These represent
  missing data points in the grid.

### Fusion Regions

A fusion region indicates that a single reading value spans multiple grid
positions. The `FUSIONS:` line contains either:
- The word `none` if no fusions exist
- One or more fusion specifications separated by ` | `

Each fusion specification has the form `<col><row>:<col><row>` where:
- The first coordinate is the anchor position containing the actual reading
- The second coordinate is the extent of the fusion

In the reading grid, fused positions (other than the anchor) appear as
`[FUSED:<ref>]` where `<ref>` identifies the anchor position (e.g., `B2`).

Column letters use A for column 1, B for column 2, etc. Row numbers are 1-based
corresponding to data rows (not including the marker row).

## Observable Artifacts

A valid world exposes two categories of artifacts under `/app`:

### 1. Stratum Data Files

For each stratum in the archive, a corresponding file exists at
`/app/assays/<stratum_name>.asd` where `<stratum_name>` exactly matches the
stratum's name from the archive.

Each stratum data file has these properties:

**Encoding**: UTF-8 text with Unix line endings (LF only).

**Structure**: The file contains exactly `N + 1` lines where `N` is the number
of data rows in the stratum, plus one trailing newline after the final line.

**Header Row**: The first line contains the marker names from the stratum,
separated by commas, in the same order as they appear in the archive.

**Data Rows**: Each subsequent line contains the readings for one row of the
stratum's grid, with values separated by commas.

**Field Rendering Rules**:

For **Epoch Readings**: The value is rendered as a date in the format
`YYYY-MM-DD` where:
- `YYYY` is the four-digit year
- `MM` is the two-digit month (01-12)
- `DD` is the two-digit day of month (01-31)

The date corresponds to the calendar date in UTC for the given Unix timestamp.

For **Magnitude Readings**: The value is rendered as a decimal number following
these rules in order:
1. If the original value has more than 2 decimal places, truncate (do not round)
   to exactly 2 decimal places.
2. Remove any trailing zeros after the decimal point.
3. If only zeros remain after the decimal point, remove the decimal point as
   well.

Examples:
- `M{245.50}` renders as `245.5` (trailing zero removed)
- `M{78.234}` renders as `78.23` (truncated to 2 places)
- `M{392.00}` renders as `392` (trailing zeros and decimal removed)
- `M{2.65}` renders as `2.65` (no change needed)
- `M{100}` renders as `100` (integer stays as integer)

For **Label Readings**: The value is rendered as text. If the text contains
any of the following characters, the entire field is enclosed in double
quotes (`"`):
- Comma (`,`)
- Double quote (`"`)
- Newline

If the text contains a double quote character, each double quote within the
field is escaped by doubling it (`""`).

For **Void Readings**: The field is rendered as empty (zero characters between
delimiters or at line boundaries).

**Fusion Expansion**: For any position marked as fused to an anchor, the
rendered value equals the anchor's rendered value. Every grid position in a
fusion region contains the same rendered value.

**Column Ordering**: Fields appear in the same left-to-right order as the
markers in the archive.

**Row Ordering**: Data rows appear in the same top-to-bottom order as readings
in the archive.

### 2. Archive Catalog

A single catalog file exists at `/app/archive_catalog.act` summarizing all
strata in the archive.

**Encoding**: UTF-8 text with Unix line endings.

**Structure**: The file is a structured text document with one section per
stratum, in the same order as strata appear in the archive.

**Section Format**: Each stratum section contains these lines in order:

```
[<stratum_name>]
markers: <marker1>, <marker2>, ..., <markerN>
types: <type1>, <type2>, ..., <typeN>
row_count: <integer>
void_counts: <count1>, <count2>, ..., <countN>
```

Where:
- `<stratum_name>` is the exact stratum name from the archive
- The `markers:` line lists all column markers separated by `, `
- The `types:` line lists the inferred type for each column
- The `row_count:` line gives the number of data rows
- The `void_counts:` line gives the count of void readings per column

**Type Inference Rules**: For each column, the inferred type is determined by
examining all non-void readings in that column:

- If all non-void readings are Epoch Readings: type is `epoch`
- If all non-void readings are Magnitude Readings: type is `magnitude`
- If all non-void readings are Label Readings: type is `label`
- If the column contains a mix of types: type is `mixed`
- If all readings in the column are void: type is `unknown`

**Void Counts**: For each column, the void count is the number of Void
Readings (`_`) in that column across all data rows.

**Trailing Content**: The file ends with a single trailing newline after the
last void_counts line. There are no blank lines between sections or at the
end.

## Validity Constraints

For the artifacts to be considered valid:

1. The archive file `/app/assay_archive.mar` must be present and unmodified.

2. The directory `/app/assays/` must exist and contain exactly one `.asd` file
   for each stratum in the archive.

3. Each `.asd` file must have a name matching its stratum name exactly,
   including case.

4. Each `.asd` file must contain the correct number of lines (data rows + 1
   header row + trailing newline).

5. Each `.asd` file must have the correct number of comma-separated fields per
   line matching the stratum's column count.

6. All field rendering rules must be satisfied for every cell.

7. All fusion expansions must be applied correctly.

8. The `/app/archive_catalog.act` file must exist with correct format.

9. The catalog must list strata in the same order as the archive.

10. Type inference must be correct for every column.

11. Void counts must be accurate for every column.

12. Row counts must match the actual data rows in each stratum.

## Strata in the Archive

The archive at `/app/assay_archive.mar` contains exactly five strata:

1. `QuartzVein_Primary` — 6 data rows, 5 columns, no fusions
2. `Feldspar_Secondary` — 4 data rows, 6 columns, 2 fusion regions
3. `Mica_Tertiary` — 5 data rows, 4 columns, 1 fusion region (spanning 3 rows)
4. `Calcite_Deposit` — 7 data rows, 5 columns, 2 fusion regions
5. `Gypsum_Analysis` — 3 data rows, 7 columns, no fusions

The total reading grid across all strata comprises 25 data rows and varying
column counts per stratum.
