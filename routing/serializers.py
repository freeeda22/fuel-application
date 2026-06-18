from rest_framework import serializers
from .models import Route, FuelStation

class FuelStationSerializer(serializers.ModelSerializer):
    class Meta:
        model = FuelStation
        fields = ['id', 'name', 'location', 'fuel_price']

class RouteSerializer(serializers.ModelSerializer):
    fuel_stations = FuelStationSerializer(many=True, read_only=True)

    class Meta:
        model = Route
        fields = ['start_location', 'finish_location', 'total_cost', 'fuel_stations']