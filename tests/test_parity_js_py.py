"""Automated 1:1 Parity Test Suite: JavaScript (biophysics_kernel.js) vs. Python (opencea_biophysics)."""
from __future__ import annotations

import json
import math
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from opencea_biophysics import (  # noqa: E402
    __version__,
    compute_co2_injection,
    compute_dli,
    compute_fertigation_dilution,
    compute_heating_load,
    compute_led_efficacy,
    compute_mollier_latent_recovery,
    compute_stratified_buffer_tank,
    compute_vpd,
)


def run_node_batch(payload: dict) -> dict:
    js_path = (ROOT / "js" / "biophysics_kernel.js").as_posix()
    script = f"""
    const fs = require('fs');
    const k = require('{js_path}');
    const cases = JSON.parse(fs.readFileSync(0, 'utf8'));
    const out = {{
      version: k.version,
      vpd: cases.vpd.map(c => k.computeVPD(c.t, c.rh, c.off)),
      dli: cases.dli.map(c => k.computeDLI(c.ppfd, c.hrs)),
      heat: cases.heat.map(c => k.computeHeatingLoad(c)),
      co2: cases.co2.map(c => k.computeCO2Injection(c)),
      fert: cases.fert.map(c => k.computeFertigationDilution(c)),
      led: cases.led.map(c => k.computeLEDEfficacy(c)),
      mollier: cases.mollier.map(c => k.computeMollierLatentRecovery(c)),
      buffer: cases.buffer.map(c => k.computeStratifiedBufferTank(c)),
      bufferClamped: [
        k.computeStratifiedBufferTank({{ tankVolumeM3: NaN, supplyTempC: Infinity, returnTempC: -Infinity, aspectRatioHD: 0, peakLoadKw: -50, inletVelocityMs: 0 }}),
        k.computeStratifiedBufferTank({{}}),
      ],
    }};
    console.log(JSON.stringify(out));
    """
    proc = subprocess.run(
        ["node", "-e", script],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


class ParityAndFuzzTest(unittest.TestCase):
    def test_deterministic_and_fuzzed_js_python_parity(self) -> None:
        rng = random.Random(20261121)
        payload = {
            "vpd": [{"t": 25.0, "rh": 60.0, "off": 2.0}, {"t": -15.0, "rh": 100.0, "off": 0.0}]
            + [{"t": rng.uniform(-60, 90), "rh": rng.uniform(-10, 120), "off": rng.uniform(-15, 15)} for _ in range(250)],
            "dli": [{"ppfd": 300, "hrs": 16}, {"ppfd": 0, "hrs": 24}]
            + [{"ppfd": rng.uniform(-50, 3500), "hrs": rng.uniform(-2, 30)} for _ in range(250)],
            "heat": [
                {"floorAreaM2": 10000, "gutterHeightM": 6.5, "insideTempC": 18, "outsideTempC": -10, "screenClosurePct": 100, "glazingType": "single_glass", "airExchangeRatePerHour": 0.5},
                {"floorAreaM2": 5000, "gutterHeightM": 5.0, "insideTempC": 20, "outsideTempC": 25, "screenClosurePct": 0, "glazingType": "double_ar", "airExchangeRatePerHour": 0.4},
            ]
            + [{
                "floorAreaM2": rng.uniform(0, 100000),
                "gutterHeightM": rng.uniform(1, 18),
                "insideTempC": rng.uniform(0, 40),
                "outsideTempC": rng.uniform(-50, 35),
                "screenClosurePct": rng.uniform(-10, 110),
                "glazingType": rng.choice(["single_glass", "double_ar", "poly_double", "polycarb_16"]),
                "airExchangeRatePerHour": rng.uniform(0, 6),
            } for _ in range(250)],
            "co2": [{"targetPpm": 1000, "ambientPpm": 420, "greenhouseVolumeM3": 65000, "airExchangeRatePerHour": 0.5, "canopyAssimilationRateGPerM2H": 3.5, "floorAreaM2": 10000}]
            + [{
                "targetPpm": rng.uniform(300, 3000),
                "ambientPpm": rng.uniform(300, 700),
                "greenhouseVolumeM3": rng.uniform(50, 200000),
                "airExchangeRatePerHour": rng.uniform(0, 10),
                "canopyAssimilationRateGPerM2H": rng.uniform(0, 20),
                "floorAreaM2": rng.uniform(5, 50000),
            } for _ in range(250)],
            "fert": [{"targetEcMscm": 2.5, "rawWaterEcMscm": 0.3, "dilutionRatio": 100, "dailyIrrigationLiters": 50000}]
            + [{
                "targetEcMscm": rng.uniform(0, 7),
                "rawWaterEcMscm": rng.uniform(-0.5, 3),
                "dilutionRatio": rng.uniform(5, 1200),
                "dailyIrrigationLiters": rng.uniform(50, 500000),
            } for _ in range(250)],
            "led": [{"targetPpfd": 250, "fixtureEfficiency": 3.2, "areaM2": 5000, "photoperiodHours": 16}]
            + [{
                "targetPpfd": rng.uniform(0, 2500),
                "fixtureEfficiency": rng.uniform(1.0, 5.0),
                "areaM2": rng.uniform(5, 50000),
                "photoperiodHours": rng.uniform(0, 26),
            } for _ in range(250)],
            "mollier": [{"tCanopyC": 24.0, "rhCanopyPct": 82.0, "tEvapCoilC": 12.0, "airflowM3h": 45000.0, "copCompressor": 4.6, "pressureKpa": 101.325}]
            + [{
                "tCanopyC": rng.uniform(4, 48),
                "rhCanopyPct": rng.uniform(5, 105),
                "tEvapCoilC": rng.uniform(1, 32),
                "airflowM3h": rng.uniform(50, 200000),
                "copCompressor": rng.uniform(1.5, 9.0),
                "pressureKpa": rng.uniform(80, 110),
            } for _ in range(250)],
            "buffer": [
                {"tankVolumeM3": 250.0, "supplyTempC": 90.0, "returnTempC": 40.0, "aspectRatioHD": 3.2, "peakLoadKw": 250.0, "inletVelocityMs": 0.15},
                {"tankVolumeM3": 500.0, "supplyTempC": 90.0, "returnTempC": 40.0, "aspectRatioHD": 2.4, "peakLoadKw": 1500.0, "inletVelocityMs": 1.15},
                {"tankVolumeM3": 120.0, "supplyTempC": 60.0, "returnTempC": 45.0, "aspectRatioHD": 1.8, "peakLoadKw": 400.0, "inletVelocityMs": 2.2},
                {"tankVolumeM3": 100.0, "supplyTempC": 40.0, "returnTempC": 65.0, "aspectRatioHD": 3.2, "peakLoadKw": 250.0, "inletVelocityMs": 0.15},
                {"tankVolumeM3": -10.0, "supplyTempC": 0.0, "returnTempC": -5.0, "aspectRatioHD": -2.0, "peakLoadKw": 0.0, "inletVelocityMs": -1.0},
            ]
            + [{
                "tankVolumeM3": rng.uniform(-20, 12000),
                "supplyTempC": rng.uniform(10, 120),
                "returnTempC": rng.uniform(-10, 105),
                "aspectRatioHD": rng.uniform(0.1, 12.0),
                "peakLoadKw": rng.uniform(-50, 12000),
                "inletVelocityMs": rng.uniform(-0.5, 6.0),
            } for _ in range(250)],
        }

        js_out = run_node_batch(payload)
        self.assertEqual(__version__, "2.1.0")
        self.assertEqual(js_out["version"], "2.1.0")

        # Verify all 2,000+ randomized & deterministic assertions match JS within rounding step
        for i, c in enumerate(payload["vpd"]):
            py = compute_vpd(c["t"], c["rh"], c["off"])
            js = js_out["vpd"][i]
            self.assertLessEqual(abs(py["air_vpd_kpa"] - js["airVpdKpa"]), 0.0011)
            self.assertLessEqual(abs(py["leaf_vpd_kpa"] - js["leafVpdKpa"]), 0.0011)
            self.assertLessEqual(abs(py["dew_point_c"] - js["dewPointC"]), 0.11)
            self.assertTrue(all(math.isfinite(v) for v in py.values()))

        for i, c in enumerate(payload["dli"]):
            py = compute_dli(c["ppfd"], c["hrs"])
            js = js_out["dli"][i]
            self.assertLessEqual(abs(py["dli_mol_m2_day"] - js["dliMolM2Day"]), 0.011)
            self.assertLessEqual(abs(py["total_micromoles_per_day"] - js["totalMicromolesPerDay"]), 1)

        for i, c in enumerate(payload["heat"]):
            py = compute_heating_load(
                floor_area_m2=c["floorAreaM2"],
                gutter_height_m=c["gutterHeightM"],
                inside_temp_c=c["insideTempC"],
                outside_temp_c=c["outsideTempC"],
                screen_closure_pct=c["screenClosurePct"],
                glazing_type=c["glazingType"],
                air_exchange_rate_per_hour=c["airExchangeRatePerHour"],
            )
            js = js_out["heat"][i]
            self.assertLessEqual(abs(py["peak_kw"] - js["peakKw"]), 0.11)
            self.assertLessEqual(abs(py["screen_savings_pct"] - js["screenSavingsPct"]), 0.11)

        for i, c in enumerate(payload["co2"]):
            py = compute_co2_injection(
                target_ppm=c["targetPpm"],
                ambient_ppm=c["ambientPpm"],
                greenhouse_volume_m3=c["greenhouseVolumeM3"],
                air_exchange_rate_per_hour=c["airExchangeRatePerHour"],
                canopy_assimilation_rate_g_per_m2_h=c["canopyAssimilationRateGPerM2H"],
                floor_area_m2=c["floorAreaM2"],
            )
            js = js_out["co2"][i]
            self.assertLessEqual(abs(py["injection_kg_per_hour"] - js["injectionKgPerHour"]), 0.011)

        for i, c in enumerate(payload["fert"]):
            py = compute_fertigation_dilution(
                target_ec_mscm=c["targetEcMscm"],
                raw_water_ec_mscm=c["rawWaterEcMscm"],
                dilution_ratio=c["dilutionRatio"],
                daily_irrigation_liters=c["dailyIrrigationLiters"],
            )
            js = js_out["fert"][i]
            self.assertLessEqual(abs(py["daily_stock_concentrate_liters"] - js["dailyStockConcentrateLiters"]), 0.11)
            self.assertLessEqual(abs(py["total_dry_fertilizer_kg"] - js["totalDryFertilizerKg"]), 0.11)

        for i, c in enumerate(payload["led"]):
            py = compute_led_efficacy(
                target_ppfd=c["targetPpfd"],
                fixture_efficiency=c["fixtureEfficiency"],
                area_m2=c["areaM2"],
                photoperiod_hours=c["photoperiodHours"],
            )
            js = js_out["led"][i]
            self.assertLessEqual(abs(py["total_electrical_kw"] - js["totalElectricalKw"]), 0.11)

        for i, c in enumerate(payload["mollier"]):
            py = compute_mollier_latent_recovery(
                t_canopy_c=c["tCanopyC"],
                rh_canopy_pct=c["rhCanopyPct"],
                t_evap_coil_c=c["tEvapCoilC"],
                airflow_m3h=c["airflowM3h"],
                cop_compressor=c["copCompressor"],
                pressure_kpa=c["pressureKpa"],
            )
            js = js_out["mollier"][i]
            self.assertLessEqual(abs(py["condensate_liters_per_hour"] - js["condensateLitersPerHour"]), 0.11)
            self.assertLessEqual(abs(py["condenser_reheat_kw"] - js["condenserReheatKw"]), 0.011)

        seen_regimes: set[str] = set()
        for i, c in enumerate(payload["buffer"]):
            py = compute_stratified_buffer_tank(
                tank_volume_m3=c["tankVolumeM3"],
                supply_temp_c=c["supplyTempC"],
                return_temp_c=c["returnTempC"],
                aspect_ratio_hd=c["aspectRatioHD"],
                peak_load_kw=c["peakLoadKw"],
                inlet_velocity_ms=c["inletVelocityMs"],
            )
            js = js_out["buffer"][i]
            self.assertLessEqual(abs(py["diameter_m"] - js["diameterM"]), 0.011)
            self.assertLessEqual(abs(py["height_m"] - js["heightM"]), 0.011)
            self.assertLessEqual(abs(py["delta_t_k"] - js["deltaTK"]), 0.011)
            self.assertLessEqual(abs(py["thermal_storage_mwh"] - js["thermalStorageMwh"]), 0.0011)
            self.assertLessEqual(abs(py["thermal_storage_kwh"] - js["thermalStorageKwh"]), 0.11)
            self.assertLessEqual(abs(py["peak_shaving_hours"] - js["peakShavingHours"]), 0.011)
            self.assertLessEqual(abs(py["richardson_number"] - js["richardsonNumber"]), 0.011)
            self.assertEqual(py["stratification_regime"], js["stratificationRegime"])
            seen_regimes.add(str(py["stratification_regime"]))
            numeric_vals = [v for k, v in py.items() if k != "stratification_regime"]
            self.assertTrue(all(math.isfinite(v) for v in numeric_vals))
            self.assertGreater(py["diameter_m"], 0.0)
            self.assertGreater(py["height_m"], 0.0)
            self.assertGreaterEqual(py["delta_t_k"], 0.0)

        self.assertEqual(seen_regimes, {"STABLE_STRATIFIED", "TRANSITIONAL", "MIXED_RISK"})

        # Verify NaN / Infinity / default-argument clamping parity on 8th solver
        py_clamped = compute_stratified_buffer_tank(
            tank_volume_m3=float("nan"),
            supply_temp_c=float("inf"),
            return_temp_c=float("-inf"),
            aspect_ratio_hd=0.0,
            peak_load_kw=-50.0,
            inlet_velocity_ms=0.0,
        )
        js_clamped = js_out["bufferClamped"][0]
        self.assertEqual(py_clamped["stratification_regime"], js_clamped["stratificationRegime"])
        self.assertLessEqual(abs(py_clamped["thermal_storage_mwh"] - js_clamped["thermalStorageMwh"]), 0.0011)
        self.assertLessEqual(abs(py_clamped["richardson_number"] - js_clamped["richardsonNumber"]), 0.011)
        self.assertTrue(all(math.isfinite(v) for k, v in py_clamped.items() if k != "stratification_regime"))

        py_default = compute_stratified_buffer_tank()
        js_default = js_out["bufferClamped"][1]
        self.assertEqual(py_default["stratification_regime"], "STABLE_STRATIFIED")
        self.assertEqual(py_default["stratification_regime"], js_default["stratificationRegime"])
        self.assertLessEqual(abs(py_default["thermal_storage_mwh"] - js_default["thermalStorageMwh"]), 0.0011)
        self.assertLessEqual(abs(py_default["richardson_number"] - js_default["richardsonNumber"]), 0.011)


if __name__ == "__main__":
    unittest.main(verbosity=2)
