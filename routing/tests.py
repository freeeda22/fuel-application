from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

class FuelRoutingAPITests(APITestCase):
    def test_route_with_fuel_stops(self):
        url = reverse('route_with_fuel_stops')  # Replace with the actual URL name
        data = {
            'start_location': 'New York, NY',
            'finish_location': 'Los Angeles, CA'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('route', response.data)
        self.assertIn('fuel_stops', response.data)
        self.assertIn('total_cost', response.data)

    def test_invalid_route(self):
        url = reverse('route_with_fuel_stops')  # Replace with the actual URL name
        data = {
            'start_location': '',
            'finish_location': ''
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)