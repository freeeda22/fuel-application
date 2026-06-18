# Fuel Routing API

## Overview
The Fuel Routing API is a Django-based application designed to calculate optimal routes for travel within the USA, including recommended fuel stops based on current fuel prices. The API takes start and finish locations as input and returns a map of the route along with the most cost-effective fuel stations along the way.

## Features
- Calculate routes between two locations within the USA.
- Identify optimal fuel stops based on fuel prices.
- Calculate total fuel costs based on vehicle efficiency (10 miles per gallon) and maximum range (500 miles).
- Returns a map of the route.

## Requirements
- Python 3.x
- Django (latest stable version)
- Additional libraries as specified in `requirements.txt`

## Setup Instructions
1. Clone the repository:
   ```
   git clone <repository-url>
   cd fuel_routing_api
   ```

2. Create a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. Install the required packages:
   ```
   pip install -r requirements.txt
   ```

4. Run database migrations:
   ```
   python manage.py migrate
   ```

5. Start the development server:
   ```
   python manage.py runserver
   ```

## API Usage
- Endpoint: `/api/routing/`
- Method: `POST`
- Request Body:
  ```json
  {
    "start_location": "City, State",
    "finish_location": "City, State"
  }
  ```

- Response:
  ```json
  {
    "route": "map_url",
    "fuel_stops": [
      {
        "station_name": "Station Name",
        "price": "Price per gallon",
        "location": "Station Location"
      }
    ],
    "total_cost": "Total money spent on fuel"
  }
  ```

## Testing
Unit tests are included in `routing/tests.py`. To run the tests, use:
```
python manage.py test
```

## License
This project is licensed under the MIT License. See the LICENSE file for details.

## Acknowledgments
- [Django](https://www.djangoproject.com/) for the web framework.
- [OpenStreetMap](https://www.openstreetmap.org/) for mapping services (or any other free mapping API used).