# Hydroelectric Dam Optimization

You are the chief operator of a hydroelectric dam. Your goal is to manage water flow over a 24-hour period to **Maximize Revenue** from power generation while preventing a **Catastrophic Dam Breach**.

**DIFFICULTY WARNING:** This system models **Hydraulic Head Efficiency**. The amount of power generated depends not just on flow, but on the **Water Level**. High water levels = Higher Pressure = More Revenue.

## Input Data
1. `/app/inflow.csv` (Hours 0-23): `inflow` (ML - Megaliters).
2. `/app/prices.csv` (Hours 0-23): `price` ($ per Megawatt-hour).

## System Dynamics

1.  **Reservoir Physics:**
    * **Max Capacity:** **100 ML**. (Level > 100 = Breach).
    * **Min Level:** **0 ML**.
    * **Starting Level:** **50 ML** (at Hour 0).
    * Equation: $$Level_{next} = Level_{curr} + Inflow - (Turbine + Spillway)$$

2.  **Turbine & Power Generation (Non-Linear):**
    * **Max Flow:** **10 ML/hr**.
    * **Ramp Rate Limit:** $|Turbine_t - Turbine_{t-1}| \le 2$. (Start Turb=0).
    * **Hydraulic Head Efficiency:**
        * The efficiency factor $E$ depends on current water level.
        * $$E = 1.0 + (Level_{curr} / 100.0)$$
        * *Example:* At Level 0, $E=1.0$. At Level 50, $E=1.5$. At Level 100, $E=2.0$.
    * **Revenue Calculation:**
        * $$Revenue = Turbine\_Flow \times Price_t \times E$$

3.  **Spillway (Waste):**
    * **Max Flow:** Unlimited. Cost: **$50** per ML. Revenue: $0.

## Output Requirements
Create `/app/dam_control.py` with `optimize_schedule(inflow_path, prices_path)`.
* **Return:** List of 24 tuples: `[(turbine, spillway), ...]`.

## Validation
* **Success Criteria:** Total Revenue must be within **5%** of the Optimal Solution (Oracle).
* **Fail Conditions:** Breach (>100), Dry (<0), Ramp Violation, Negative Values.