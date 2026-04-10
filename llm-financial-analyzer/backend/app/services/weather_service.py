# -*- coding: utf-8 -*-
"""
weather_service.py
Weather index correlation with commodity production analysis.
Uses Open-Meteo free API for weather data (no key required).
Analyzes temperature/precipitation correlation with commodity prices.
"""
import asyncio
import math
from datetime import datetime, timedelta
import httpx


# Commodity -> key production regions (lat, lon, name)
COMMODITY_REGIONS = {
    "CL=F": [  # Crude Oil
        (29.76, -95.36, "Houston TX"),
        (61.22, 73.37, "West Siberia"),
        (25.28, 51.53, "Qatar/Gulf"),
    ],
    "GC=F": [  # Gold
        (-25.74, 28.23, "South Africa"),
        (64.73, -147.35, "Alaska"),
        (-6.17, 106.82, "Indonesia"),
    ],
    "SI=F": [  # Silver
        (23.63, -102.55, "Mexico"),
        (19.08, -98.76, "Peru"),
        (35.86, 104.19, "China"),
    ],
    "ZC=F": [  # Corn
        (41.25, -95.93, "Nebraska US"),
        (-23.55, -46.63, "Brazil"),
        (-34.60, -58.38, "Argentina"),
    ],
    "ZS=F": [  # Soybeans
        (41.59, -93.62, "Iowa US"),
        (-15.79, -47.88, "Brazil"),
        (-34.60, -58.38, "Argentina"),
    ],
    "ZW=F": [  # Wheat
        (46.87, -103.97, "North Dakota US"),
        (50.45, 30.52, "Ukraine"),
        (55.75, 37.62, "Russia"),
    ],
    "KC=F": [  # Coffee
        (-15.79, -47.88, "Brazil"),
        (0.31, 32.58, "Uganda"),
        (14.06, -87.22, "Honduras"),
    ],
    "SB=F": [  # Sugar
        (-15.79, -47.88, "Brazil"),
        (20.59, 78.96, "India"),
        (14.60, 120.98, "Philippines"),
    ],
    "CT=F": [  # Cotton
        (33.45, -101.84, "Texas US"),
        (20.59, 78.96, "India"),
        (39.91, 116.40, "China"),
    ],
    "NG=F": [  # Natural Gas
        (29.76, -95.36, "Houston TX"),
        (61.22, 73.37, "West Siberia"),
        (25.28, 51.53, "Qatar"),
    ],
    "HG=F": [  # Copper
        (-33.45, -70.67, "Chile"),
        (-16.49, -68.12, "Peru/Bolivia"),
        (27.61, 111.65, "China Hunan"),
    ],
}

# Weather impact factors by commodity type
WEATHER_IMPACT = {
    "agriculture": {
        "drought": "Severe yield reduction; corn -30-50%, wheat -20-40%",
        "flood": "Planting delays, root rot, harvest loss",
        "frost": "Kills germinating crops, damages fruit trees",
        "heatwave": "Accelerates evaporation, pollination failure",
        "hurricane": "Destroys standing crops, disrupts logistics",
    },
    "energy": {
        "cold_snap": "Spikes heating demand for nat gas and heating oil",
        "hurricane": "Shuts Gulf of Mexico offshore platforms, refineries",
        "heatwave": "Increases cooling demand, strains power grid",
    },
    "metals": {
        "flood": "Mine closures, transport delays",
        "earthquake": "Mine damage, production halt",
        "drought": "Water shortage affects mining operations",
    },
}

COMMODITY_CATEGORY = {
    "CL=F": "energy", "NG=F": "energy",
    "GC=F": "metals", "SI=F": "metals", "HG=F": "metals",
    "ZC=F": "agriculture", "ZS=F": "agriculture", "ZW=F": "agriculture",
    "KC=F": "agriculture", "SB=F": "agriculture", "CT=F": "agriculture",
}


async def fetch_weather_data(lat: float, lon: float, days: int = 90) -> dict:
    """Fetch historical weather from Open-Meteo API."""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, params=params)
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        pass
    return {}


def compute_weather_stats(weather_data: dict) -> dict:
    """Compute weather statistics from Open-Meteo response."""
    daily = weather_data.get("daily", {})
    temps_max = [t for t in (daily.get("temperature_2m_max") or []) if t is not None]
    temps_min = [t for t in (daily.get("temperature_2m_min") or []) if t is not None]
    precip = [p for p in (daily.get("precipitation_sum") or []) if p is not None]

    if not temps_max:
        return {}

    avg_max = sum(temps_max) / len(temps_max)
    avg_min = sum(temps_min) / len(temps_min) if temps_min else 0
    avg_temp = (avg_max + avg_min) / 2
    temp_volatility = (sum((t - avg_max) ** 2 for t in temps_max) / len(temps_max)) ** 0.5

    total_precip = sum(precip) if precip else 0
    rain_days = sum(1 for p in precip if p > 1.0)
    extreme_heat_days = sum(1 for t in temps_max if t > 35)
    frost_days = sum(1 for t in temps_min if t < 0)

    return {
        "avg_temp": round(avg_temp, 1),
        "avg_max": round(avg_max, 1),
        "avg_min": round(avg_min, 1),
        "temp_volatility": round(temp_volatility, 2),
        "total_precipitation_mm": round(total_precip, 1),
        "rain_days": rain_days,
        "extreme_heat_days": extreme_heat_days,
        "frost_days": frost_days,
        "data_days": len(temps_max),
    }


def assess_weather_risk(stats: dict, category: str) -> dict:
    """Assess weather risk for commodity production."""
    risk_score = 50  # baseline
    factors = []

    if category == "agriculture":
        if stats.get("extreme_heat_days", 0) > 10:
            risk_score += 20
            factors.append(f"{stats['extreme_heat_days']} extreme heat days - yield risk")
        if stats.get("frost_days", 0) > 15:
            risk_score += 15
            factors.append(f"{stats['frost_days']} frost days - crop damage risk")
        if stats.get("total_precipitation_mm", 0) < 50:
            risk_score += 25
            factors.append("Very low precipitation - drought risk")
        elif stats.get("total_precipitation_mm", 0) > 500:
            risk_score += 15
            factors.append("High precipitation - flood/rot risk")
        if stats.get("temp_volatility", 0) > 8:
            risk_score += 10
            factors.append(f"High temperature volatility ({stats['temp_volatility']}) - stress on crops")

    elif category == "energy":
        if stats.get("extreme_heat_days", 0) > 15:
            risk_score += 15
            factors.append("Extreme heat increases cooling demand")
        if stats.get("frost_days", 0) > 20:
            risk_score += 20
            factors.append("Cold snap increases heating fuel demand")

    elif category == "metals":
        if stats.get("total_precipitation_mm", 0) > 400:
            risk_score += 15
            factors.append("Heavy rain may disrupt mining operations")
        if stats.get("extreme_heat_days", 0) > 20:
            risk_score += 10
            factors.append("Extreme heat affects open-pit operations")

    risk_score = min(100, risk_score)

    return {
        "risk_score": risk_score,
        "risk_level": "High" if risk_score > 70 else "Moderate" if risk_score > 50 else "Low",
        "factors": factors,
    }


def _pearson_r(x, y):
    """Simple Pearson correlation coefficient."""
    n = min(len(x), len(y))
    if n < 3:
        return None
    x, y = x[:n], y[:n]
    mx, my = sum(x) / n, sum(y) / n
    num = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    dx = sum((xi - mx) ** 2 for xi in x) ** 0.5
    dy = sum((yi - my) ** 2 for yi in y) ** 0.5
    if dx == 0 or dy == 0:
        return 0
    return round(num / (dx * dy), 4)


async def analyze_weather_commodity(symbol: str) -> dict:
    """Analyze weather impact on commodity price."""
    category = COMMODITY_CATEGORY.get(symbol)
    regions = COMMODITY_REGIONS.get(symbol)

    if not category or not regions:
        return {
            "symbol": symbol,
            "supported": False,
            "message": "Weather analysis available for commodity futures: "
                       + ", ".join(sorted(COMMODITY_REGIONS.keys())),
        }

    # Fetch weather for all production regions concurrently
    tasks = [fetch_weather_data(lat, lon) for lat, lon, _ in regions]
    weather_results = await asyncio.gather(*tasks, return_exceptions=True)

    region_analyses = []
    for (lat, lon, name), weather in zip(regions, weather_results):
        if isinstance(weather, Exception) or not weather:
            region_analyses.append({
                "region": name,
                "lat": lat, "lon": lon,
                "status": "error",
                "stats": {},
                "risk": {"risk_score": 50, "risk_level": "Unknown", "factors": []},
            })
            continue

        stats = compute_weather_stats(weather)
        risk = assess_weather_risk(stats, category)
        region_analyses.append({
            "region": name,
            "lat": lat, "lon": lon,
            "status": "ok",
            "stats": stats,
            "risk": risk,
        })

    # Overall weather risk
    valid_risks = [r["risk"]["risk_score"] for r in region_analyses if r["status"] == "ok"]
    overall_risk = round(sum(valid_risks) / len(valid_risks)) if valid_risks else 50

    # Weather impact descriptions
    impact_info = WEATHER_IMPACT.get(category, {})

    return {
        "symbol": symbol,
        "supported": True,
        "category": category,
        "regions": region_analyses,
        "overall_weather_risk": overall_risk,
        "risk_level": "High" if overall_risk > 70 else "Moderate" if overall_risk > 50 else "Low",
        "impact_factors": impact_info,
    }
