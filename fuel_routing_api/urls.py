from django.urls import path
from routing import views
from rest_framework.authtoken.views import obtain_auth_token

urlpatterns = [
    path('api/route/', views.calculate_route, name='calculate_route'),
    path('api-token-auth/', obtain_auth_token, name='api_token_auth'),
]