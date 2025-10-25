from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import requests
import itertools
from math import radians, cos, sin, asin, sqrt

app = FastAPI(title="Route Optimizer API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Yandex Geocoder API configuration
YANDEX_GEOCODER_API_KEY = "73db7a2c-01f6-4977-9fad-b47694d9609b"
YANDEX_GEOCODER_URL = "https://geocode-maps.yandex.ru/1.x/"

class OptimizeRequest(BaseModel):
    addresses: List[str]

class OptimizeResponse(BaseModel):
    optimized_addresses: List[str]
    total_distance: Optional[float] = None
    total_time: Optional[float] = None
    savings: Optional[dict] = None

def haversine_distance(coord1: tuple, coord2: tuple) -> float:
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Returns distance in meters
    """
    lon1, lat1 = coord1
    lon2, lat2 = coord2
    
    # Convert decimal degrees to radians
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    
    # Haversine formula
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    
    # Radius of earth in meters
    r = 6371000
    
    return c * r

def geocode_address(address: str) -> Optional[tuple]:
    """
    Geocode an address using Yandex Geocoder API
    Returns (longitude, latitude) tuple or None if geocoding fails
    """
    try:
        params = {
            "apikey": YANDEX_GEOCODER_API_KEY,
            "geocode": address,
            "format": "json",
            "results": 1
        }
        
        response = requests.get(YANDEX_GEOCODER_URL, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        geo_object = data["response"]["GeoObjectCollection"]["featureMember"]
        
        if not geo_object:
            return None
            
        pos = geo_object[0]["GeoObject"]["Point"]["pos"]
        lon, lat = map(float, pos.split())
        
        return (lon, lat)
    except Exception as e:
        print(f"Error geocoding address '{address}': {e}")
        return None

def calculate_route_distance(coordinates: List[tuple]) -> float:
    """
    Calculate total distance for a route given a list of coordinates
    """
    total_distance = 0
    for i in range(len(coordinates) - 1):
        total_distance += haversine_distance(coordinates[i], coordinates[i + 1])
    return total_distance

def optimize_route_greedy(addresses: List[str], coordinates: List[tuple]) -> tuple:
    """
    Optimize route using nearest neighbor (greedy) algorithm
    Returns (optimized_addresses, optimized_coordinates, total_distance)
    """
    if len(addresses) <= 2:
        distance = calculate_route_distance(coordinates) if len(coordinates) == 2 else 0
        return addresses, coordinates, distance
    
    # Start from the first address
    unvisited = list(range(1, len(addresses)))
    route = [0]
    current = 0
    
    while unvisited:
        # Find nearest unvisited address
        nearest = min(unvisited, key=lambda x: haversine_distance(coordinates[current], coordinates[x]))
        route.append(nearest)
        unvisited.remove(nearest)
        current = nearest
    
    optimized_addresses = [addresses[i] for i in route]
    optimized_coordinates = [coordinates[i] for i in route]
    total_distance = calculate_route_distance(optimized_coordinates)
    
    return optimized_addresses, optimized_coordinates, total_distance

def optimize_route_brute_force(addresses: List[str], coordinates: List[tuple]) -> tuple:
    """
    Optimize route using brute force (for small number of addresses)
    Returns (optimized_addresses, optimized_coordinates, total_distance)
    """
    if len(addresses) <= 2:
        distance = calculate_route_distance(coordinates) if len(coordinates) == 2 else 0
        return addresses, coordinates, distance
    
    # Keep first address fixed, permute the rest
    first_address = addresses[0]
    first_coord = coordinates[0]
    rest_addresses = addresses[1:]
    rest_coords = coordinates[1:]
    
    best_distance = float('inf')
    best_route = None
    
    # Try all permutations
    for perm in itertools.permutations(range(len(rest_addresses))):
        route_coords = [first_coord] + [rest_coords[i] for i in perm]
        distance = calculate_route_distance(route_coords)
        
        if distance < best_distance:
            best_distance = distance
            best_route = [first_address] + [rest_addresses[i] for i in perm]
    
    optimized_coordinates = [first_coord] + [rest_coords[i] for i in perm]
    
    return best_route, optimized_coordinates, best_distance

@app.get("/")
async def root():
    return {"message": "Route Optimizer API", "status": "running"}

@app.post("/optimize", response_model=OptimizeResponse)
async def optimize_route(request: OptimizeRequest):
    """
    Optimize the order of addresses to minimize travel distance
    """
    if len(request.addresses) < 2:
        raise HTTPException(status_code=400, detail="At least 2 addresses are required")
    
    # Geocode all addresses
    print(f"Geocoding {len(request.addresses)} addresses...")
    coordinates = []
    valid_addresses = []
    
    for address in request.addresses:
        coord = geocode_address(address)
        if coord:
            coordinates.append(coord)
            valid_addresses.append(address)
        else:
            print(f"Warning: Could not geocode address: {address}")
    
    if len(valid_addresses) < 2:
        raise HTTPException(status_code=400, detail="Could not geocode enough addresses")
    
    # Calculate original route distance
    original_distance = calculate_route_distance(coordinates)
    
    # Optimize route
    # Use brute force for small routes (<=8 addresses), greedy for larger
    if len(valid_addresses) <= 8:
        print("Using brute force optimization...")
        optimized_addresses, optimized_coords, optimized_distance = optimize_route_brute_force(
            valid_addresses, coordinates
        )
    else:
        print("Using greedy optimization...")
        optimized_addresses, optimized_coords, optimized_distance = optimize_route_greedy(
            valid_addresses, coordinates
        )
    
    # Calculate savings
    distance_saved = original_distance - optimized_distance
    # Estimate time saved (assuming average speed of 40 km/h in city)
    time_saved = (distance_saved / 1000) * (60 / 40) * 60  # in seconds
    
    # Estimate total time (in seconds)
    total_time = (optimized_distance / 1000) * (60 / 40) * 60
    
    print(f"Original distance: {original_distance:.2f}m")
    print(f"Optimized distance: {optimized_distance:.2f}m")
    print(f"Distance saved: {distance_saved:.2f}m ({(distance_saved/original_distance)*100:.1f}%)")
    
    return OptimizeResponse(
        optimized_addresses=optimized_addresses,
        total_distance=optimized_distance,
        total_time=total_time,
        savings={
            "distance": distance_saved,
            "time": time_saved
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
