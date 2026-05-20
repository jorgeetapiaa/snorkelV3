
You are to create a program that performs comprehensive financial analysis on Caterpillar's income statement and balance sheet data.

You need to create the following file:
- /app/financial_metrics.py

This module must exist at the exact path above so that the evaluation system can import it via
`import financial_metrics`. Missing files or different module names will cause the evaluation
to fail, so keep the filename and exports identical to what is listed below.

## Overview of Components

### Financial Metrics Analysis Module (`/app/financial_metrics.py`)

A Python module that calculates profitability, efficiency, and valuation metrics for Caterpillar:

- **Data ingestion**: Read and parse income statement and balance sheet data
- **Profitability analysis**: Calculate Return on Assets (ROA) to measure operational efficiency
- **Efficiency metrics**: Compute Asset Turnover Ratio to evaluate asset utilization
- **Valuation analysis**: Determine Book Value Per Share (BVPS) for equity valuation
- **Fiscal year focus**: All calculations performed for fiscal year 2024
- **Output formatting**: Write results as comma-separated values

**API surface**: Module must be executable as a script and perform all required calculations when run. Results must be written to `/app/results.txt` as comma-separated values, rounded to two decimal places.

**Features required:**
- Reading Caterpillar income statement data (FY 2024)
- Reading Caterpillar balance sheet data (FY 2024)
- Computing Return on Assets for 2024
- Computing Asset Turnover Ratio for 2024
- Calculating Book Value Per Share for 2024
- Proper decimal rounding (2 decimal places)
- Comma-separated single-line output

## Required Calculations

### 1. Return on Assets (Fiscal Year 2024)

Calculate Caterpillar's profitability relative to total assets:

```
ROA = (Net Income / Total Assets) * 100
```

**Input requirements:**
- Data sources: Income statement and balance sheet in `/app/data`
- Company: Caterpillar
- Period: Fiscal year 2024

**Output format:** Percentage rounded to 2 decimal places

### 2. Asset Turnover Ratio (Fiscal Year 2024)

Calculate how efficiently Caterpillar uses its assets to generate revenue:

```
Asset Turnover Ratio = Total Revenue / Total Assets
```

**Input requirements:**
- Data sources: Income statement and balance sheet in `/app/data`
- Company: Caterpillar
- Period: Fiscal year 2024

**Output format:** Ratio rounded to 2 decimal places

### 3. Book Value Per Share (Fiscal Year 2024)

Calculate the per-share equity value for Caterpillar:

```
Book Value Per Share = Total Equity / Number of Shares Outstanding
```

**Input requirements:**
- Data source: Balance sheet in `/app/data`
- Company: Caterpillar
- Period: Fiscal year 2024

**Output format:** Value rounded to 2 decimal places

## Input Data Specifications

Financial data files are located in `/app/data`:
- Caterpillar Income Statement (CSV or Excel format)
- Caterpillar Balance Sheet (CSV or Excel format)
- Fiscal year 2024 data required
- May contain data in separate files or sheets
- Column names may vary; handle common variations

## Output Requirements

Results must be written to `/app/results.txt` in the following format:

```
<roa>,<asset_turnover>,<bvps>
```

**Constraints:**
- All three results on a single line
- Values separated by commas (no spaces)
- Results ordered as: (1) Return on Assets, (2) Asset Turnover Ratio, (3) Book Value Per Share
- All values rounded to exactly 2 decimal places
- ROA expressed as percentage
- Asset Turnover expressed as ratio
- BVPS expressed as currency value
- Single newline at end of file

## Test Coverage

The evaluation suite will verify:

1. **Data Loading**
   - Correct parsing of income statement file
   - Correct parsing of balance sheet file
   - Proper identification of Caterpillar data
   - Period filtering (fiscal year 2024)
   - Integration of income and balance sheet data

2. **Calculation Accuracy**
   - ROA formula correctness
   - Asset Turnover formula correctness
   - Book Value Per Share formula correctness
   - Proper handling of percentage conversions
   - Correct rounding behavior to 2 decimals

3. **Output Formatting**
   - Results written to correct file path
   - Proper CSV format (comma-separated, no spaces)
   - Correct ordering of results
   - Proper decimal precision (2 places)
   - Appropriate format for each metric type
