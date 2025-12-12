# Lithium-Ion Battery Optimization (Ramping & Aging)

You are the control engineer for a 10 MWh grid-scale battery storage system. Your goal is to maximize **net profit** by scheduling charging and discharging actions over a 24-hour period.

**Warning:** This is a physically constrained system. You must account for mechanical inertia (ramping) and battery degradation costs.

## Input Data
You are provided with `/app/prices.csv` containing 24 rows (hours 0-23) with:
* `price_per_mwh`: The market price of electricity ($/MWh).

## System Constraints
1.  **Capacity ($C_{max}$):** 10.0 MWh.
2.  **Max Power ($P_{max}$):** 2.0 MW.
3.  **Ramp Rate Limit ($R_{max}$):** 1.0 MW/hour.
    * The change in power between hour $t$ and $t+1$ cannot exceed $1.0$ MW.
    * **Example:** If $Action_t = -2.0$ (Max Charge), the theoretical range for $Action_{t+1}$ is $[-3.0, -1.0]$. However, since Max Power is 2.0, the **actual** allowed range is $[-2.0, -1.0]$.
    * Assume initial power action at hour -1 was $0.0$.
4.  **Efficiency ($\eta$):** 90% (0.9).
    * Discharging loses energy. Selling $X$ MWh requires draining $X / 0.9$ from the battery.
5.  **Wear Cost:** $10.00 per MWh of throughput.
    * You pay $10 for every MWh charged OR discharged (absolute value).
6.  **Boundary Conditions:**
    * Initial Charge: 0 MWh.
    * Final Charge: Must be effectively 0 MWh (tolerance < 0.0001 MWh) at the end of hour 23.

## Output Requirements
Create `/app/optimizer.py` with function `optimize_schedule(prices_csv_path)`.
* **Output:** List of 24 floats (Net Grid Action in MW).
    * (+) Discharge/Sell, (-) Charge/Buy.

## Scoring
$$\text{Revenue} = \sum (\text{Action}_t \times \text{Price}_t)$$
$$\text{Cost} = \sum (|\text{Action}_t| \times 10.0)$$
$$\text{Profit} = \text{Revenue} - \text{Cost}$$

## Validation
* **Success Criteria:** Your solution must generate **profit > $50** on the hidden test set.
* **Fail Condition:** Any violation of Ramp Rate, Capacity, or Power limits results in immediate failure.
* **Environment:** `numpy`, `pandas`, `scipy` are available.