# Thermal-Aware Datacenter Scheduling

You are managing a High-Performance Computing (HPC) cluster. Your goal is to schedule active servers to handle incoming traffic while managing the **Thermal State** of the facility.

**CRITICAL WARNING:** This system has **Thermal Inertia**. You must plan ahead. Reactive scaling will cause a thermal shutdown.

## Input Data
File `/app/traffic.csv` (24 rows, Hours 0-23):
* `requests`: Incoming traffic load.

## System Dynamics
1.  **Traffic Handling:**
    * 1 Server handles **1,000 requests/hr**.
    * Max Servers: **50**.
    * Penalty: **$100.00** per 1,000 dropped requests (expensive!).
    * Running Cost: **$10.00** per server/hr.

2.  **Thermal Physics (The Hard Part):**
    * The datacenter has a global temperature $T$ (starts at **20°C**).
    * **Max Temperature:** **100°C**. If $T$ exceeds 100 at any point, the system performs an emergency shutdown (0 servers allowed for that hour).
    * **Heat Generation:** Each active server increases $T$ by **1°C** per hour.
    * **Natural Cooling:** The building naturally cools by **5°C** per hour.
    * **Active Cooling (AC):** You can choose an `ac_power` level (0 to 10).
        * Each unit of AC reduces $T$ by **5°C** per hour.
        * Cost: **$50.00** per AC unit (very expensive).

    $$T_{next} = T_{curr} + (\text{Servers}) - 5 - (5 \times \text{AC})$$
    *(Temperature is clamped: it cannot go below 20°C).*

## Output Requirements
Create `/app/scaler.py` with function `schedule_operations(traffic_csv_path)`.
* **Return:** A list of 24 tuples: `[(servers_0, ac_0), (servers_1, ac_1), ...]`.
    * `servers`: Integer (0-50).
    * `ac`: Integer (0-10).

## Validation
* **Success Criteria:** Total Cost must be within **5%** of the Optimal Solution.
* **Fail Conditions:**
    * Temperature > 100°C at any step.
    * Invalid integers.

## Strategy Hint
If a massive traffic spike is coming at Hour 10, you might need to turn on AC at Hour 7, 8, and 9 to "bank" cooling capacity, lowering the temp to 20°C so you can survive the heat spike.