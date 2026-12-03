"""
OpenCEA Biophysics & Controlled Environment Agriculture (CEA) Domain Kernel (Python 3.10+)
----------------------------------------------------------------------------------------
Pure, deterministic, zero-dependency 1:1 implementation matching js/biophysics_kernel.js v2.1.0.
Interactive browser UI: https://inwoovation.com/tools/
"""
from __future__ import annotations

import math
from typing import Any

__version__ = "2.1.0"

GLAZING_U_VALUES: dict[str, float] = {
    "single_glass": 6.5,
    "double_ar": 3.2,
    "poly_double": 4.2,
    "polycarb_16": 2.4,
}


def clamp(val: Any, min_val: float, max_val: float, fallback: float | None = None) -> float:
    """Defensively clamp numeric inputs within [min_val, max_val], handling NaN/Inf safely."""
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return float(fallback if fallback is not None else min_val)
    fval = float(val)
    if math.isnan(fval) or math.isinf(fval):
        return float(fallback if fallback is not None else min_val)
    return max(float(min_val), min(float(max_val), fval))


def compute_vpd(
    air_temp_c: float,
    relative_humidity_pct: float,
    leaf_temp_offset_c: float = 2.0,
) -> dict[str, float]:
    """Compute Air/Leaf Vapor Pressure Deficit (kPa) & Dew Point (C) via Tetens equation."""
    t_air = clamp(air_temp_c, -40.0, 70.0, 25.0)
    rh = clamp(relative_humidity_pct, 0.0, 100.0, 60.0)
    offset = clamp(leaf_temp_offset_c, -10.0, 10.0, 2.0)
    t_leaf = t_air - offset

    svp_air = 0.61078 * math.exp((17.27 * t_air) / (t_air + 237.3))
    svp_leaf = 0.61078 * math.exp((17.27 * t_leaf) / (t_leaf + 237.3))
    avp = svp_air * (rh / 100.0)
    air_vpd = max(0.0, svp_air - avp)
    leaf_vpd = max(0.0, svp_leaf - avp)

    safe_avp = max(0.0001, avp)
    ln_ratio = math.log(safe_avp / 0.61078)
    dew_point = (237.3 * ln_ratio) / (17.27 - ln_ratio)

    return {
        "air_vpd_kpa": round(air_vpd, 3),
        "leaf_vpd_kpa": round(leaf_vpd, 3),
        "svp_air_kpa": round(svp_air, 3),
        "svp_leaf_kpa": round(svp_leaf, 3),
        "avp_kpa": round(avp, 3),
        "dew_point_c": round(dew_point, 1),
    }


def compute_dli(ppfd: float, photoperiod_hours: float) -> dict[str, float | int]:
    """Convert canopy PPFD (umol/m2/s) and photoperiod (h) into Daily Light Integral (mol/m2/d)."""
    p = clamp(ppfd, 0.0, 3000.0, 300.0)
    h = clamp(photoperiod_hours, 0.0, 24.0, 16.0)
    dli = (p * (h * 3600.0)) / 1_000_000.0
    return {
        "dli_mol_m2_day": round(dli, 2),
        "total_micromoles_per_day": round(p * h * 3600.0),
    }


def compute_heating_load(
    floor_area_m2: float = 10000.0,
    gutter_height_m: float = 6.5,
    inside_temp_c: float = 18.0,
    outside_temp_c: float = -10.0,
    screen_closure_pct: float = 0.0,
    glazing_type: str = "single_glass",
    air_exchange_rate_per_hour: float = 0.5,
) -> dict[str, float | int]:
    """Compute greenhouse peak transmission + infiltration heating load (DIN V 18599 / NEN 3859)."""
    area = clamp(floor_area_m2, 10.0, 500000.0, 10000.0)
    height = clamp(gutter_height_m, 2.0, 15.0, 6.5)
    t_in = clamp(inside_temp_c, 5.0, 35.0, 18.0)
    t_out = clamp(outside_temp_c, -40.0, 30.0, -10.0)
    screen_pct = clamp(screen_closure_pct, 0.0, 100.0, 0.0)
    ach = clamp(air_exchange_rate_per_hour, 0.1, 5.0, 0.5)

    u_base = GLAZING_U_VALUES.get(glazing_type, 6.5)
    roof_area = area * 1.15
    wall_area = 4.0 * math.sqrt(area) * height
    total_envelope_area = roof_area + wall_area

    screen_factor = 1.0 - (screen_pct / 100.0) * 0.45
    effective_u = (roof_area * u_base * screen_factor + wall_area * u_base) / total_envelope_area

    delta_t = max(0.0, t_in - t_out)
    q_trans_w = total_envelope_area * effective_u * delta_t

    volume = area * height
    q_inf_w = 1.204 * 1005.0 * (volume * ach / 3600.0) * delta_t

    total_peak_w = q_trans_w + q_inf_w
    peak_kw = total_peak_w / 1000.0
    spec_load_w_m2 = total_peak_w / area

    unscreened_w = (total_envelope_area * u_base * delta_t) + q_inf_w
    savings_pct = ((unscreened_w - total_peak_w) / unscreened_w) * 100.0 if unscreened_w > 0.0 else 0.0
    boiler_mmbtu = (total_peak_w * 3.412142) / 1_000_000.0

    return {
        "peak_kw": round(peak_kw, 1),
        "spec_load_w_per_m2": round(spec_load_w_m2, 1),
        "screen_savings_pct": round(savings_pct, 1),
        "boiler_rating_mmbtu": round(boiler_mmbtu, 2),
        "transmission_loss_kw": round(q_trans_w / 1000.0, 1),
        "infiltration_loss_kw": round(q_inf_w / 1000.0, 1),
        "total_envelope_area_m2": round(total_envelope_area),
        "effective_u_w_m2k": round(effective_u, 2),
    }


def compute_co2_injection(
    target_ppm: float = 1000.0,
    ambient_ppm: float = 420.0,
    greenhouse_volume_m3: float = 65000.0,
    air_exchange_rate_per_hour: float = 0.5,
    canopy_assimilation_rate_g_per_m2_h: float = 3.5,
    floor_area_m2: float = 10000.0,
) -> dict[str, float | int]:
    """Compute hourly CO2 mass injection rate (kg/h) balancing canopy photosynthesis & leakage."""
    target = clamp(target_ppm, 400.0, 2500.0, 1000.0)
    ambient = clamp(ambient_ppm, 350.0, 600.0, 420.0)
    volume = clamp(greenhouse_volume_m3, 100.0, 10_000_000.0, 65000.0)
    ach = clamp(air_exchange_rate_per_hour, 0.05, 30.0, 0.5)
    area = clamp(floor_area_m2, 10.0, 500000.0, 10000.0)
    crop_assim = clamp(canopy_assimilation_rate_g_per_m2_h, 0.0, 15.0, 3.5)

    delta_ppm = max(0.0, target - ambient)
    co2_density = 1.84e-6
    vent_loss_kg_h = volume * ach * delta_ppm * co2_density
    crop_uptake_kg_h = (area * crop_assim) / 1000.0
    total_kg_h = vent_loss_kg_h + crop_uptake_kg_h
    inj_g_m2_h = (total_kg_h * 1000.0) / area

    return {
        "injection_kg_per_hour": round(total_kg_h, 2),
        "injection_g_per_m2_h": round(inj_g_m2_h, 2),
        "vent_loss_kg_per_hour": round(vent_loss_kg_h, 2),
        "crop_uptake_kg_per_hour": round(crop_uptake_kg_h, 2),
        "delta_ppm": round(delta_ppm),
    }


def compute_fertigation_dilution(
    target_ec_mscm: float = 2.4,
    raw_water_ec_mscm: float = 0.3,
    dilution_ratio: float = 100.0,
    daily_irrigation_liters: float = 50000.0,
) -> dict[str, float]:
    """Compute stock concentrate tank volume and fertilizer salt mass from target EC."""
    target_ec = clamp(target_ec_mscm, 0.5, 6.0, 2.4)
    raw_ec = clamp(raw_water_ec_mscm, 0.0, 2.5, 0.3)
    ratio = clamp(dilution_ratio, 10.0, 1000.0, 100.0)
    water_vol = clamp(daily_irrigation_liters, 100.0, 10_000_000.0, 50000.0)

    delta_ec = max(0.0, target_ec - raw_ec)
    fert_g_l = delta_ec / 1.2
    stock_g_l = fert_g_l * ratio
    stock_liters = water_vol / ratio
    dry_kg = (water_vol * fert_g_l) / 1000.0

    return {
        "delta_ec": round(delta_ec, 2),
        "fertilizer_g_per_l_dripper": round(fert_g_l, 2),
        "stock_concentration_g_per_l": round(stock_g_l, 1),
        "daily_stock_concentrate_liters": round(stock_liters, 1),
        "total_dry_fertilizer_kg": round(dry_kg, 1),
    }


def compute_led_efficacy(
    target_ppfd: float = 220.0,
    fixture_efficiency: float = 3.2,
    area_m2: float = 10000.0,
    photoperiod_hours: float = 16.0,
) -> dict[str, float]:
    """Compute horticultural LED connected load (kW), sensible heat gain (kW), and energy (kWh)."""
    ppfd = clamp(target_ppfd, 10.0, 2000.0, 220.0)
    efficiency = clamp(fixture_efficiency, 1.5, 4.5, 3.2)
    area = clamp(area_m2, 10.0, 500000.0, 10000.0)
    hours = clamp(photoperiod_hours, 0.0, 24.0, 16.0)

    total_watts = (ppfd * area) / efficiency
    total_kw = total_watts / 1000.0
    spec_w_m2 = total_watts / area
    sensible_kw = total_kw * 0.45
    daily_kwh = total_kw * hours

    return {
        "total_electrical_kw": round(total_kw, 1),
        "specific_electrical_w_per_m2": round(spec_w_m2, 1),
        "sensible_heat_gain_kw": round(sensible_kw, 1),
        "daily_energy_kwh": round(daily_kwh, 1),
        "annual_mwh": round((daily_kwh * 365.0) / 1000.0, 1),
    }


def compute_mollier_latent_recovery(
    t_canopy_c: float = 24.0,
    rh_canopy_pct: float = 82.0,
    t_evap_coil_c: float = 12.0,
    airflow_m3h: float = 45000.0,
    cop_compressor: float = 4.6,
    pressure_kpa: float = 101.325,
) -> dict[str, float]:
    """Compute semi-closed ATU Mollier h-x condensate recovery (L/h) & heat-pump COP_th."""
    t_canopy = clamp(t_canopy_c, 5.0, 45.0, 24.0)
    rh_canopy = clamp(rh_canopy_pct, 10.0, 100.0, 82.0)
    t_coil = clamp(t_evap_coil_c, 2.0, 30.0, 12.0)
    airflow = clamp(airflow_m3h, 100.0, 5_000_000.0, 45000.0)
    cop_elec = clamp(cop_compressor, 2.0, 8.0, 4.6)
    p_atm = clamp(pressure_kpa, 85.0, 108.0, 101.325)

    es_canopy = 0.61078 * math.exp((17.27 * t_canopy) / (t_canopy + 237.3))
    ea_canopy = es_canopy * (rh_canopy / 100.0)
    x1 = 0.62198 * ea_canopy / max(1.0, p_atm - ea_canopy)
    h1 = 1.006 * t_canopy + x1 * (2501.0 + 1.86 * t_canopy)

    es_coil = 0.61078 * math.exp((17.27 * t_coil) / (t_coil + 237.3))
    x_sat_coil = 0.62198 * es_coil / max(1.0, p_atm - es_coil)
    x2 = min(x1, x_sat_coil)
    t_out_coil = min(t_canopy, t_coil)
    h2 = 1.006 * t_out_coil + x2 * (2501.0 + 1.86 * t_out_coil)

    rho_dry_air = (p_atm * 1000.0) / (287.058 * (t_canopy + 273.15))
    mass_flow = (airflow * rho_dry_air) / 3600.0

    delta_x = max(0.0, x1 - x2)
    condensate_lh = mass_flow * delta_x * 3600.0
    total_cooling_kw = max(0.0, mass_flow * (h1 - h2))
    latent_cooling_kw = mass_flow * delta_x * 2450.0
    compressor_kw = total_cooling_kw / max(1.0, cop_elec - 1.0) if total_cooling_kw > 0.0 else 0.0
    condenser_reheat_kw = total_cooling_kw + compressor_kw
    effective_cop_th = condenser_reheat_kw / compressor_kw if compressor_kw > 0.0 else cop_elec

    return {
        "humidity_ratio_in_g_kg": round(x1 * 1000.0, 2),
        "humidity_ratio_out_g_kg": round(x2 * 1000.0, 2),
        "enthalpy_in_kj_kg": round(h1, 2),
        "enthalpy_out_kj_kg": round(h2, 2),
        "condensate_liters_per_hour": round(condensate_lh, 1),
        "latent_recovered_kw": round(latent_cooling_kw, 2),
        "total_cooling_kw": round(total_cooling_kw, 2),
        "compressor_elec_kw": round(compressor_kw, 2),
        "condenser_reheat_kw": round(condenser_reheat_kw, 2),
        "effective_cop_thermal": round(effective_cop_th, 2),
    }


def compute_stratified_buffer_tank(
    tank_volume_m3: float = 250.0,
    supply_temp_c: float = 90.0,
    return_temp_c: float = 40.0,
    aspect_ratio_hd: float = 3.2,
    peak_load_kw: float = 250.0,
    inlet_velocity_ms: float = 0.15,
) -> dict[str, float | str]:
    """Compute stratified greenhouse hot-water buffer capacity, geometry & Richardson number (Ri)."""
    vol = clamp(tank_volume_m3, 1.0, 100000.0, 250.0)
    t_sup = clamp(supply_temp_c, 25.0, 110.0, 90.0)
    t_ret = clamp(return_temp_c, 5.0, 95.0, 40.0)
    hd = clamp(aspect_ratio_hd, 0.5, 10.0, 3.2)
    peak_kw = clamp(peak_load_kw, 1.0, 100000.0, 250.0)
    u_in = clamp(inlet_velocity_ms, 0.01, 5.0, 0.15)

    diameter = math.pow((4.0 * vol) / (math.pi * hd), 1.0 / 3.0)
    height = hd * diameter
    delta_t = max(0.0, t_sup - t_ret)
    t_avg = 0.5 * (t_sup + t_ret)

    rho_water = 1001.2 - 0.085 * t_avg - 0.0034 * t_avg * t_avg
    beta_water = (0.085 + 0.0068 * t_avg) / rho_water
    cp_kj_kgk = 4.184

    storage_kwh = (vol * rho_water * cp_kj_kgk * delta_t) / 3600.0
    storage_mwh = storage_kwh / 1000.0
    peak_shaving_hours = storage_kwh / peak_kw

    g_accel = 9.80665
    richardson = (g_accel * beta_water * delta_t * height) / (u_in * u_in)

    if richardson >= 10.0:
        regime = "STABLE_STRATIFIED"
    elif richardson >= 2.0:
        regime = "TRANSITIONAL"
    else:
        regime = "MIXED_RISK"

    return {
        "diameter_m": round(diameter, 2),
        "height_m": round(height, 2),
        "delta_t_k": round(delta_t, 2),
        "thermal_storage_mwh": round(storage_mwh, 3),
        "thermal_storage_kwh": round(storage_kwh, 1),
        "peak_shaving_hours": round(peak_shaving_hours, 2),
        "richardson_number": round(richardson, 2),
        "stratification_regime": regime,
    }
