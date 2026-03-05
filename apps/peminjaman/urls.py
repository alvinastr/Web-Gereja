from django.urls import path
from . import views

app_name = 'peminjaman'

urlpatterns = [
    # Main views
    path('', views.ruangan_list, name='ruangan_list'),
    path('ruangan/<int:ruangan_id>/calendar/', views.booking_calendar, name='booking_calendar'),
    path('ruangan/<int:ruangan_id>/booking/create/', views.booking_create, name='booking_create'),
    path('booking/<int:booking_id>/success/', views.booking_success, name='booking_success'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    
    # API endpoints
    path('api/ruangan/<int:ruangan_id>/available-slots/', views.api_available_slots, name='api_available_slots'),
    path('api/ruangan/<int:ruangan_id>/booked-dates/', views.api_booked_dates, name='api_booked_dates'),
]
