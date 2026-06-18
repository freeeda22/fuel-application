from django.db import models

class FuelStation(models.Model):
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    latitude = models.FloatField()
    longitude = models.FloatField()
    fuel_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.name

class Route(models.Model):
    start_location = models.CharField(max_length=255)
    finish_location = models.CharField(max_length=255)
    distance = models.FloatField()
    fuel_stations = models.ManyToManyField(FuelStation, related_name='routes')

    def __str__(self):
        return f"Route from {self.start_location} to {self.finish_location}"