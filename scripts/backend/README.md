# Route Optimizer Backend

This is the backend API for the Route Optimizer application. It provides route optimization using the Traveling Salesman Problem (TSP) algorithms.

## Features

- Address geocoding using Yandex Geocoder API
- Route optimization using two algorithms:
  - **Brute Force**: For routes with ≤8 addresses (finds optimal solution)
  - **Greedy (Nearest Neighbor)**: For routes with >8 addresses (fast approximation)
- Distance and time calculations
- Savings estimation

## Setup

1. Install dependencies:
\`\`\`bash
pip install -r requirements.txt
\`\`\`

2. Configure your Yandex API key:
   - Open `main.py`
   - Replace `YOUR_API_KEY_HERE` with your actual Yandex Geocoder API key
   - Get your API key from: https://developer.tech.yandex.ru/

3. Run the server:
\`\`\`bash
python main.py
\`\`\`

The API will be available at `http://localhost:8000`

## API Endpoints

### GET /
Health check endpoint

### POST /optimize
Optimize a route given a list of addresses

**Request Body:**
\`\`\`json
{
  "addresses": [
    "Ростов-на-Дону, ул. Большая Садовая, 115",
    "Ростов-на-Дону, пр. Буденновский, 93",
    "Ростов-на-Дону, ул. Красноармейская, 170"
  ]
}
\`\`\`

**Response:**
\`\`\`json
{
  "optimized_addresses": [...],
  "total_distance": 5420.5,
  "total_time": 489.0,
  "savings": {
    "distance": 1250.3,
    "time": 112.5
  }
}
\`\`\`

## Algorithms

### Brute Force (≤8 addresses)
- Tries all possible permutations
- Guarantees optimal solution
- Time complexity: O(n!)
- Used for small routes

### Greedy/Nearest Neighbor (>8 addresses)
- Always visits nearest unvisited address
- Fast approximation
- Time complexity: O(n²)
- Used for larger routes

## Notes

- The first address in the input is kept as the starting point
- Distance calculations use the Haversine formula
- Time estimates assume average city speed of 40 km/h
- CORS is enabled for all origins (configure for production)
