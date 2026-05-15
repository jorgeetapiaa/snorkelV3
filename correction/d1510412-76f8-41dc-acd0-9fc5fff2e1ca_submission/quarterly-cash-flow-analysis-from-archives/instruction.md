
You are to create a program that performs cash flow analysis on quarterly financial statements extracted from compressed archives.

You need to create the following file:
- /app/cash_flow_metrics.py

This module must exist at the exact path above so that the evaluation system can import it via
`import cash_flow_metrics`. Missing files or different module names will cause the evaluation
to fail, so keep the filename and exports identical to what is listed below.

## Overview of Components

### Cash Flow Metrics Module (`/app/cash_flow_metrics.py`)

A Python module that analyzes quarterly cash flow metrics from multi-statement financial data:

- **Archive extraction**: Read and extract financial data from ZIP files
- **Multi-source data ingestion**: Parse balance sheet, cash flow, and P&L statements
- **Operating efficiency**: Calculate Operating Cash Flow Margin
- **Capital allocation**: Compute Capital Expenditure Ratio
- **Coverage metrics**: Determine Cash Flow Coverage Ratio
- **Quarterly analysis**: Perform calculations for nine-month periods
- **Output formatting**: Write results with each metric on a separate line

**API surface**: Module must be executable as a script and perform all required calculations when run. Results must be written to `/app/results.txt` with each metric on a new line, rounded to three decimal places.

**Features required:**
- Extracting CSV files from TSLA_Financials.zip archive
- Reading Tesla Q3 2025 balance sheet, cash flow, and P&L data
- Computing three distinct cash flow metrics
- Proper decimal rounding (3 decimal places)
- Multi-line output format

## Required Calculations

### 1. Operating Cash Flow Margin (Nine Months Ended September 30, 2025)

Calculate the percentage of revenue converted to operating cash flow:

```
Operating Cash Flow Margin = (Operating Cash Flow / Total Revenue) × 100
```

**Input requirements:**
- Data sources: TSLA_Q3_2025_CF.csv, TSLA_Q3_2025_PL.csv (from TSLA_Financials.zip)
- Company: Tesla
- Period: Nine months ended September 30, 2025

**Output format:** Percentage rounded to 3 decimal places

### 2. Capital Expenditure Ratio (Nine Months Ended September 30, 2025)

Calculate the proportion of operating cash flow used for capital expenditures:

```
Capital Expenditure Ratio = Capital Expenditures / Operating Cash Flow
```

Or as percentage:
```
CapEx Ratio = (Capital Expenditures / Operating Cash Flow) × 100
```

**Input requirements:**
- Data source: TSLA_Q3_2025_CF.csv (from TSLA_Financials.zip)
- Company: Tesla
- Period: Nine months ended September 30, 2025

**Output format:** Ratio or percentage rounded to 3 decimal places

### 3. Cash Flow Coverage Ratio (Nine Months Ended September 30, 2025)

Calculate the ability of operating cash flow to cover obligations:

```
Cash Flow Coverage Ratio = Operating Cash Flow / Total Debt Service
```

Or if debt service not available:
```
Cash Flow Coverage = Operating Cash Flow / (Interest Expense + Current Debt Payments)
```

**Input requirements:**
- Data sources: TSLA_Q3_2025_CF.csv, TSLA_Q3_2025_BS.csv, TSLA_Q3_2025_PL.csv (from TSLA_Financials.zip)
- Company: Tesla
- Period: Nine months ended September 30, 2025

**Output format:** Ratio rounded to 3 decimal places

## Input Data Specifications

Financial data files are located in `/app/data`:
- `TSLA_Financials.zip`: Compressed archive containing three CSV files
  - `TSLA_Q3_2025_BS.csv`: Balance sheet data
  - `TSLA_Q3_2025_CF.csv`: Cash flow statement data
  - `TSLA_Q3_2025_PL.csv`: Profit & loss (income statement) data
- CSV format with headers
- Nine-month period data (ended September 30, 2025)

## Output Requirements

Results must be written to `/app/results.txt` in the following format:

```
<operating_cash_flow_margin>
<capital_expenditure_ratio>
<cash_flow_coverage_ratio>
```

**Constraints:**
- Each result on a separate line
- Results ordered as: (1) Operating Cash Flow Margin, (2) Capital Expenditure Ratio, (3) Cash Flow Coverage Ratio
- All values rounded to exactly 3 decimal places
- Format should match expected output (percentage or ratio as specified)
- Newline-terminated file

## Test Coverage

The evaluation suite will verify:

1. **Data Loading**
   - Correct extraction of ZIP archive
   - Proper parsing of all three CSV files
   - Period identification (nine months ended 9/30/2025)
   - Integration of multi-statement data

2. **Calculation Accuracy**
   - Operating Cash Flow Margin formula correctness
   - Capital Expenditure Ratio calculation accuracy
   - Cash Flow Coverage Ratio formula correctness
   - Proper handling of nine-month period data
   - Correct rounding behavior to 3 decimals

3. **Output Formatting**
   - Results written to correct file path
   - Proper decimal precision (3 places)
   - Correct ordering of results
   - Appropriate format for each metric type
