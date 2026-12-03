# OpenCEA Biophysics Kernel (`v2.1.0`)

[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg)](LICENSE)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencies-Zero-38bdf8.svg)](https://inwoovation.com/tools/)
[![JS + Python Parity](https://img.shields.io/badge/JS_%26_Python-1%3A1_Parity-6366f1.svg)](tests/test_parity_js_py.py)
[![Live Simulators](https://img.shields.io/badge/Live_Web_Tools-43_Calculators-0ea5e9.svg)](https://inwoovation.com/tools/)
[![Global Grants Hub](https://img.shields.io/badge/Agri_Grants-20_Countries_%C2%B7_260_Programs-f59e0b.svg)](https://inwoovation.com/grants/)

**OpenCEA Biophysics** is a zero-dependency JavaScript (`UMD`) and Python (`>=3.10`) scientific calculation kernel for **Controlled Environment Agriculture (CEA)**, commercial Venlo greenhouse engineering, hydronic thermal storage, and indoor vertical farming.

Every solver implements published engineering standards (**DIN V 18599**, **NEN 3859**, **ASAE EP411**, **FAO-56 Tetens psychrometrics**, **VDI 2035 / VDI 2077**) with strict numeric input clamping (`0` NaN / `0` Infinity guarantees).

* **Live Interactive Browser Simulators (`43` Tools):** [https://inwoovation.com/tools/](https://inwoovation.com/tools/)
* **Global Greenhouse & CEA Grants Hub (`20` Countries · `260` Verified Programs · `39` Static Guides):** [https://inwoovation.com/grants/](https://inwoovation.com/grants/)
* **8,760-Hour ERA5 Climate × Subsidy Payback Simulator:** [https://inwoovation.com/tools/regional-climate-subsidy-capex-payback-simulator.html](https://inwoovation.com/tools/regional-climate-subsidy-capex-payback-simulator.html)
* **WebGL Greenhouse Structural CAD (`VenloCAD 3D`):** [https://inwoovation.com/tools/venlocad-3d.html](https://inwoovation.com/tools/venlocad-3d.html)
* **Multilingual CEA Engineering Monographs (`EN / DE / JA`):** [https://inwoovation.com/guides.html](https://inwoovation.com/guides.html)

---

## Core Physics Engines (`8` Verified Solvers)

| Engine | Function (`JS` / `Python`) | Governing Standard / Formula | Output Units |
| :--- | :--- | :--- | :--- |
| **1. Leaf-to-Air VPD & Dew Point** | `computeVPD` / `compute_vpd` | Tetens saturated vapor pressure (`0.61078·exp(...)`) with radiometric leaf ΔT | `kPa`, `°C` |
| **2. Daily Light Integral (DLI)** | `computeDLI` / `compute_dli` | Photon fluence integration (`PPFD × h × 3600 / 1e6`) | `mol·m⁻²·d⁻¹` |
| **3. Greenhouse Peak Heating Load** | `computeHeatingLoad` / `compute_heating_load` | **DIN V 18599 / NEN 3859** envelope transmission (`U`) + infiltration (`ACH`) + thermal screens | `kW`, `W/m²`, `MMBtu/h` |
| **4. CO₂ Canopy Dosing Balance** | `computeCO2Injection` / `compute_co2_injection` | Canopy net assimilation + roof ventilation leakage loss | `kg/h`, `g·m⁻²·h⁻¹` |
| **5. Stock Tank EC Dilution** | `computeFertigationDilution` / `compute_fertigation_dilution` | Source-water EC offset + `1:X` Venturi/doser stoichiometry | `L/d`, `g/L`, `kg` |
| **6. Horticultural LED Efficacy** | `computeLEDEfficacy` / `compute_led_efficacy` | Connected fixture power density (`PPFD / PPE`) + sensible heat load | `kW`, `W/m²`, `MWh/yr` |
| **7. Semi-Closed ATU Mollier h-x** | `computeMollierLatentRecovery` / `compute_mollier_latent_recovery` | Evaporator coil condensation enthalpy balance & condenser reheat `COP_th` | `L/h`, `kW`, `kJ/kg` |
| **8. Stratified Thermal Buffer Tank** | `computeStratifiedBufferTank` / `compute_stratified_buffer_tank` | Cylindrical geometry (`H/D`), water density/thermal expansion, sensible MWh storage & radial diffuser Richardson number (`Ri`) | `m`, `MWh`, `kWh`, `h`, `Ri` |

---

## Quick Start

### Python (`>= 3.10`, Zero Dependencies)

```python
import sys
sys.path.insert(0, "src")

from opencea_biophysics import (
    compute_vpd,
    compute_heating_load,
    compute_mollier_latent_recovery,
    compute_stratified_buffer_tank,
)

vpd = compute_vpd(air_temp_c=24.0, relative_humidity_pct=70.0, leaf_temp_offset_c=1.5)
print(f"Leaf VPD: {vpd['leaf_vpd_kpa']} kPa | Dew Point: {vpd['dew_point_c']} °C")

heat = compute_heating_load(
    floor_area_m2=10000,
    inside_temp_c=18.0,
    outside_temp_c=-10.0,
    screen_closure_pct=100,
    glazing_type="single_glass",
)
print(f"Peak Load: {heat['peak_kw']} kW | Screen Savings: {heat['screen_savings_pct']}%")

buf = compute_stratified_buffer_tank(
    tank_volume_m3=250.0,
    supply_temp_c=90.0,
    return_temp_c=40.0,
    aspect_ratio_hd=3.2,
    peak_load_kw=250.0,
    inlet_velocity_ms=0.15,
)
print(
    f"Buffer: {buf['thermal_storage_mwh']} MWh | Autonomy: {buf['peak_shaving_hours']} h | "
    f"Ri={buf['richardson_number']} ({buf['stratification_regime']})"
)
```

### JavaScript / Node.js (`UMD` Module)

```javascript
const kernel = require('./js/biophysics_kernel.js');

const vpd = kernel.computeVPD(24.0, 70.0, 1.5);
const dli = kernel.computeDLI(320, 16);
const atu = kernel.computeMollierLatentRecovery({
  tCanopyC: 24.0,
  rhCanopyPct: 82.0,
  tEvapCoilC: 12.0,
  airflowM3h: 45000
});
const buffer = kernel.computeStratifiedBufferTank({
  tankVolumeM3: 250.0,
  supplyTempC: 90.0,
  returnTempC: 40.0,
  aspectRatioHD: 3.2,
  peakLoadKw: 250.0,
  inletVelocityMs: 0.15
});

console.log({ vpd, dli, condensateLh: atu.condensateLitersPerHour, buffer });
```

---

## Running the JS ↔ Python Parity & Fuzz Suite

All **8** calculation engines are tested continuously across `2,000+` randomized, boundary, and clamped (`NaN` / `Infinity` / negative) inputs to prove JavaScript-to-Python numerical equivalence and zero `NaN`/`Infinity` regressions:

```bash
python tests/test_parity_js_py.py
```

---

## Companion Interactive Web Suite & Open Datasets

For visual charts, interactive greenhouse sliders, crop-specific presets, 8,760-hour ERA5 meteorology, and statutory grant modeling, use the open-access web editions maintained at **Inwoovation Lab**:

* [All 43 Biophysical & Greenhouse Engineering Calculators](https://inwoovation.com/tools/)
* [8,760h ERA5 Regional Climate × Subsidy CAPEX Payback Simulator](https://inwoovation.com/tools/regional-climate-subsidy-capex-payback-simulator.html)
* [Global Agri-Subsidy & Grant Navigator (`20` Countries · `260` Verified Programs)](https://inwoovation.com/tools/global-agri-subsidy-grant-navigator.html)
* [Global Greenhouse Grants Static Directory (`39` Jurisdiction & Statutory Walkthroughs)](https://inwoovation.com/grants/)
* [Stratified Thermal Buffer Tank & Richardson Stability Calculator](https://inwoovation.com/tools/solar-thermal-buffer-tank-stratification-calculator.html)
* [VenloCAD 3D Parametric Greenhouse Builder](https://inwoovation.com/tools/venlocad-3d.html)

---

## Citation

Machine-readable academic citation metadata is bundled in [`CITATION.cff`](CITATION.cff) and [`codemeta.json`](codemeta.json).

```bibtex
@software{hwang_opencea_biophysics_2026,
  author       = {Hwang, Inwoo},
  title        = {{OpenCEA Biophysics Kernel}},
  version      = {2.1.0},
  year         = {2026},
  month        = dec,
  publisher    = {Inwoovation Lab},
  license      = {MIT},
  url          = {https://inwoovation.com/tools/}
}
```

---

## License

Released under the [MIT License](LICENSE) by **Inwoo Hwang (Inwoovation Lab)**.
