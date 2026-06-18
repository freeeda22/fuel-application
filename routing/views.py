import csv
import math
import requests
from pathlib import Path
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response

DATA_DIR = Path(__file__).resolve().parent / "data"
FUEL_PRICE_CSV = DATA_DIR / "fuel-prices-for-be-assessment.csv"
FUEL_RANGE_MILES = 500
MPG = 10
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OSRM_ROUTE_URL = "https://router.project-osrm.org/route/v1/driving"
USER_AGENT = {"User-Agent": "fuel-routing-api/1.0"}


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def calculate_route(request):
    start = request.GET.get("start")
    finish = request.GET.get("finish")
    if not start or not finish:
        return JsonResponse({"error": "Query params 'start' and 'finish' are required."}, status=400)

    start_coords = geocode_location(start)
    finish_coords = geocode_location(finish)
    if not start_coords or not finish_coords:
        return JsonResponse({"error": "Unable to geocode start or finish address."}, status=400)

    route = fetch_osrm_route(start_coords, finish_coords)
    if not route:
        return JsonResponse({"error": "Routing failed."}, status=500)

    stations = load_fuel_prices()
    stations = geocode_stations(stations)
    stops = pick_fuel_stops(stations, start_coords, finish_coords, route["distance_miles"])
    total_cost = estimate_total_cost(route["distance_miles"], stops)

    return JsonResponse(
        {
            "route": route,
            "optimal_fuel_stops": stops,
            "total_fuel_cost": round(total_cost, 2),
            "fuel_needed_gallons": round(route["distance_miles"] / MPG, 2),
        },
        json_dumps_params={"indent": 2},
    )


class RouteView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return calculate_route(request)


def geocode_location(query):
    params = {"q": query, "format": "jsonv2", "limit": 1, "countrycodes": "us"}
    try:
        response = requests.get(NOMINATIM_URL, params=params, headers=USER_AGENT, timeout=15)
        response.raise_for_status()
    except Exception:
        return None
    data = response.json()
    if not data:
        return None
    return {"lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])}


def fetch_osrm_route(start_coords, finish_coords):
    coords = f"{start_coords['lon']},{start_coords['lat']};{finish_coords['lon']},{finish_coords['lat']}"
    params = {"overview": "full", "geometries": "geojson", "steps": "false"}
    try:
        response = requests.get(f"{OSRM_ROUTE_URL}/{coords}", params=params, headers=USER_AGENT, timeout=20)
        response.raise_for_status()
    except Exception:
        return None
    payload = response.json()
    if payload.get("code") != "Ok" or not payload.get("routes"):
        return None
    route = payload["routes"][0]
    distance_miles = route["distance"] / 1609.344
    duration_minutes = route["duration"] / 60
    return {
        "distance_miles": round(distance_miles, 2),
        "duration_minutes": round(duration_minutes, 1),
        "geometry": route.get("geometry"),
        "coords": route.get("geometry", {}).get("coordinates", []),
    }


def load_fuel_prices():
    stations = []
    if not FUEL_PRICE_CSV.exists():
        return stations
    with open(FUEL_PRICE_CSV, encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            try:
                price = float(row.get("Retail Price") or row.get("price") or 0)
            except Exception:
                price = 0.0
            stations.append(
                {
                    "id": row.get("OPIS Truckstop ID"),
                    "name": row.get("Truckstop Name"),
                    "address": row.get("Address") or "",
                    "city": row.get("City") or "",
                    "state": row.get("State") or "",
                    "price": price,
                    "full_address": f"{row.get('Address','')}, {row.get('City','')}, {row.get('State','')}, USA",
                }
            )
    return stations


def geocode_stations(stations):
    res = []
    for s in stations:
        coord = geocode_location(s["full_address"])
        if coord:
            s["lat"] = coord["lat"]
            s["lon"] = coord["lon"]
            res.append(s)
    return res


def haversine(lat1, lon1, lat2, lon2):
    r = 3958.8
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def project_on_route(station, start, end):
    sx, sy = start["lon"], start["lat"]
    ex, ey = end["lon"], end["lat"]
    px, py = station["lon"], station["lat"]
    dx, dy = ex - sx, ey - sy
    if dx == 0 and dy == 0:
        return {"dist_along": 0.0, "offset": haversine(sy, sx, py, px)}
    t = ((px - sx) * dx + (py - sy) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    proj_lat = sy + t * dy
    proj_lon = sx + t * dx
    dist_along = haversine(sy, sx, proj_lat, proj_lon)
    offset = haversine(station["lat"], station["lon"], proj_lat, proj_lon)
    return {"dist_along": dist_along, "offset": offset}


def pick_fuel_stops(stations, start, end, route_distance):
    # try primary offset threshold (miles)
    OFFSET_PRIMARY = 70
    OFFSET_FALLBACK = 200
    MAX_SEGMENT_SEARCH = 120

    def collect_candidates(threshold):
        out = []
        for station in stations:
            # lazy geocode: only call Nominatim if lat/lon not present
            if "lat" not in station or "lon" not in station:
                coord = geocode_location(station["full_address"])
                if coord:
                    station["lat"] = coord["lat"]
                    station["lon"] = coord["lon"]
                else:
                    continue
            projection = project_on_route(station, start, end)
            if projection["offset"] <= threshold:
                station["dist_along"] = projection["dist_along"]
                station["offset"] = projection["offset"]
                out.append(station)
        return out

    candidates = collect_candidates(OFFSET_PRIMARY)

    # if no stations found close to route, relax threshold once
    if not candidates:
        candidates = collect_candidates(OFFSET_FALLBACK)

    # If still no candidates, pick a few cheapest geocoded stations as a fallback
    if not candidates:
        geocoded = []
        for s in stations:
            if "lat" not in s or "lon" not in s:
                coord = geocode_location(s["full_address"])
                if coord:
                    s["lat"] = coord["lat"]
                    s["lon"] = coord["lon"]
            if "lat" in s:
                # compute straight-line distance from start to approximate dist_along
                s["dist_along"] = haversine(start["lat"], start["lon"], s["lat"], s["lon"])
                s["offset"] = haversine(s["lat"], s["lon"], s["lat"], s["lon"])  # zero
                geocoded.append(s)
        geocoded.sort(key=lambda s: (s.get("price", 9999), s.get("dist_along", 9999)))
        candidates = geocoded[: min(3, len(geocoded))]

    # if still nothing, return empty list
    if not candidates:
        return []

    # short route: pick cheapest candidate
    if route_distance <= FUEL_RANGE_MILES:
        best = min(candidates, key=lambda s: s.get("price", 9999), default=None)
        return [format_stop(best)] if best else []

    stops = []
    segments = math.ceil(route_distance / FUEL_RANGE_MILES) - 1
    for i in range(segments):
        target = min((i + 1) * FUEL_RANGE_MILES, route_distance - 1)
        segment_candidates = [s for s in candidates if abs(s["dist_along"] - target) <= MAX_SEGMENT_SEARCH]
        if not segment_candidates:
            segment_candidates = candidates
        if segment_candidates:
            chosen = min(segment_candidates, key=lambda s: s.get("price", 9999))
            if chosen and chosen["name"] not in [stop["name"] for stop in stops]:
                stops.append(format_stop(chosen))
    return stops


def format_stop(station):
    if not station:
        return None
    return {
        "name": station.get("name"),
        "address": station.get("address"),
        "city": station.get("city"),
        "state": station.get("state"),
        "price": station.get("price"),
        "route_distance_miles": round(station.get("dist_along", 0.0), 1),
        "route_offset_miles": round(station.get("offset", 0.0), 1),
        "latitude": station.get("lat"),
        "longitude": station.get("lon"),
    }


def estimate_total_cost(distance_miles, stops):
    if not stops:
        return distance_miles / MPG * 3.50

    total_cost = 0.0
    current_distance = 0.0

    for i, stop in enumerate(stops):
        price = stop.get("price") or 3.50
        next_distance = stops[i + 1].get("route_distance_miles", distance_miles) if i + 1 < len(stops) else distance_miles
        segment_distance = next_distance - current_distance
        segment_gallons = segment_distance / MPG
        total_cost += segment_gallons * price
        current_distance = next_distance

    # Add remaining distance after last stop
    last_stop_distance = stops[-1].get("route_distance_miles", 0.0) if stops else 0.0
    remaining_distance = distance_miles - last_stop_distance
    if remaining_distance > 0 and stops:
        last_price = stops[-1].get("price") or 3.50
        remaining_gallons = remaining_distance / MPG
        total_cost += remaining_gallons * last_price

    return total_cost