# Rothermel Surface Spread Specification

Use the single-size-class simplified form of Rothermel (1972) restricted to the
dead 1-hr size class of the assigned FBFM, plus Byram's flame length.
Slope is zero throughout.

All quantities below use imperial units:

- `w0` = FBFM `load_1hr_ton_ac` converted to lb/ft^2 by multiplying by `2000 / 43560`.
- `sigma` = FBFM `sav_1hr` (1/ft).
- `delta` = FBFM `fuel_bed_depth_ft`.
- `Mx` = FBFM `moisture_of_extinction_pct / 100` (fraction).
- `h` = FBFM `heat_content_btu_lb`.
- `S_T` = FBFM `total_mineral_pct / 100`.
- `S_e` = FBFM `effective_mineral_pct / 100`.
- `rho_p` = FBFM `particle_density_lb_ft3`.
- `Mf` = scenario `fuel_moisture_1hr_pct / 100` (fraction).
- `U` = scenario `wind_speed_mph * 88` (ft/min), used directly as the 20-ft midflame wind.

Compute in this order (use natural log and `math.pow`):

```
rho_b = w0 / delta                                      # bulk density
beta  = rho_b / rho_p                                   # mean packing ratio
beta_op = 3.348 * pow(sigma, -0.8189)                   # optimum packing ratio
rel = beta / beta_op

A = 133.0 * pow(sigma, -0.7913)
gamma_max = pow(sigma, 1.5) / (495.0 + 0.0594 * pow(sigma, 1.5))
gamma = gamma_max * pow(rel, A) * exp(A * (1.0 - rel))

wn = w0 * (1.0 - S_T)
rM = min(Mf / Mx, 1.0)
eta_M = 1.0 - 2.59*rM + 5.11*rM*rM - 3.52*rM*rM*rM
eta_s = 0.174 * pow(S_e, -0.19)

I_R = gamma * wn * h * eta_M * eta_s                    # Btu/ft^2/min

xi = exp((0.792 + 0.681 * sqrt(sigma)) * (beta + 0.1)) / (192.0 + 0.2595 * sigma)

C = 7.47  * exp(-0.133 * pow(sigma, 0.55))
B = 0.02526 * pow(sigma, 0.54)
E = 0.715 * exp(-3.59e-4 * sigma)
phi_w = C * pow(U, B) * pow(rel, -E)

epsilon = exp(-138.0 / sigma)
Q_ig    = 250.0 + 1116.0 * Mf
R = (I_R * xi * (1.0 + phi_w)) / (rho_b * epsilon * Q_ig)   # ft/min  -> ros_ftmin

t_R = 384.0 / sigma                                      # residence time (min)
I_B = I_R * R * t_R / 60.0                               # Btu/ft/s -> intensity_btu_ft_s

FL = 0.45 * pow(I_B, 0.46)                               # ft      -> flame_length_ft
```

Guardrails:

- If `Mf >= Mx` (fuel too wet to burn), emit zero for all three outputs.
- If `w0` is zero (the FBFM has no dead 1-hr load), emit zero for all three outputs.
- No additional rounding beyond the four-decimal CSV write.
