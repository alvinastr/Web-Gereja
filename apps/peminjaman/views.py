from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Ruangan, Booking, BookingSlot
from .forms import BookingForm
from .services import BookingService


def ruangan_list(request):
    """View untuk menampilkan daftar ruangan"""
    ruangan_list = Ruangan.objects.filter(is_active=True)
    
    context = {
        'ruangan_list': ruangan_list,
        'page_title': 'Peminjaman Ruangan'
    }
    
    return render(request, 'peminjaman/ruangan_list.html', context)


def booking_calendar(request, ruangan_id):
    """View untuk menampilkan kalender dan form booking"""
    ruangan = get_object_or_404(Ruangan, pk=ruangan_id, is_active=True)
    
    # Get selected date from query params or default to tomorrow
    selected_date_str = request.GET.get('tanggal')
    if selected_date_str:
        try:
            selected_date = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
        except ValueError:
            selected_date = timezone.now().date() + timedelta(days=1)
    else:
        selected_date = timezone.now().date() + timedelta(days=1)
    
    # Initialize form without data
    form = None
    if selected_date:
        form = BookingForm(
            user=request.user,
            ruangan_id=ruangan_id,
            tanggal=selected_date
        )
    
    context = {
        'ruangan': ruangan,
        'selected_date': selected_date,
        'form': form,
        'page_title': f'Booking {ruangan.nama}'
    }
    
    return render(request, 'peminjaman/booking_calendar.html', context)


@require_http_methods(["POST"])
def booking_create(request, ruangan_id):
    """View untuk membuat booking baru"""
    ruangan = get_object_or_404(Ruangan, pk=ruangan_id, is_active=True)
    
    # Get tanggal from POST data
    tanggal_str = request.POST.get('tanggal')
    if tanggal_str:
        try:
            tanggal = datetime.strptime(tanggal_str, '%Y-%m-%d').date()
        except ValueError:
            messages.error(request, 'Format tanggal tidak valid.')
            return redirect('peminjaman:booking_calendar', ruangan_id=ruangan_id)
    else:
        messages.error(request, 'Tanggal harus diisi.')
        return redirect('peminjaman:booking_calendar', ruangan_id=ruangan_id)
    
    form = BookingForm(
        request.POST,
        request.FILES,
        user=request.user,
        ruangan_id=ruangan_id,
        tanggal=tanggal
    )
    
    if form.is_valid():
        try:
            # Get time slots from form
            time_slots = form.cleaned_data['time_slots']
            
            # Remove time_slots from form data (it's not a model field)
            form_data = form.cleaned_data.copy()
            del form_data['time_slots']
            
            # Create booking via service
            booking = BookingService.create_booking(
                form_data=form_data,
                time_slots=time_slots,
                user=request.user if request.user.is_authenticated else None
            )
            
            messages.success(
                request,
                f'Booking berhasil! Konfirmasi telah dikirim ke email {booking.email}. '
                f'Silakan cek inbox/spam Anda.'
            )
            
            return redirect('peminjaman:booking_success', booking_id=booking.id)
            
        except Exception as e:
            messages.error(request, f'Terjadi kesalahan: {str(e)}')
            return redirect('peminjaman:booking_calendar', ruangan_id=ruangan_id)
    else:
        # Form has errors
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, f'{error}')
        
        # Re-render the form with errors
        context = {
            'ruangan': ruangan,
            'selected_date': tanggal,
            'form': form,
            'page_title': f'Booking {ruangan.nama}'
        }
        return render(request, 'peminjaman/booking_calendar.html', context)


def booking_success(request, booking_id):
    """View untuk menampilkan detail booking setelah berhasil"""
    booking = get_object_or_404(Booking, pk=booking_id)
    
    # Optional: Check if user owns this booking (if logged in)
    if request.user.is_authenticated and booking.user:
        if booking.user != request.user:
            messages.warning(request, 'Anda tidak memiliki akses ke booking ini.')
            return redirect('peminjaman:ruangan_list')
    
    context = {
        'booking': booking,
        'page_title': 'Booking Berhasil'
    }
    
    return render(request, 'peminjaman/booking_success.html', context)


@login_required
def my_bookings(request):
    """View untuk menampilkan history booking user yang login"""
    bookings = Booking.objects.filter(user=request.user).order_by('-tanggal', '-created_at')
    
    context = {
        'bookings': bookings,
        'page_title': 'Riwayat Booking Saya'
    }
    
    return render(request, 'peminjaman/my_bookings.html', context)


# API Endpoints for AJAX requests

@require_http_methods(["GET"])
def api_available_slots(request, ruangan_id):
    """API endpoint to get available time slots for a specific date"""
    ruangan = get_object_or_404(Ruangan, pk=ruangan_id, is_active=True)
    
    tanggal_str = request.GET.get('tanggal')
    if not tanggal_str:
        return JsonResponse({'error': 'Tanggal parameter required'}, status=400)
    
    try:
        tanggal = datetime.strptime(tanggal_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Invalid date format'}, status=400)
    
    # Validate date (must be at least 1 day ahead)
    tomorrow = timezone.now().date() + timedelta(days=1)
    if tanggal < tomorrow:
        return JsonResponse({'error': 'Booking must be at least 1 day in advance'}, status=400)
    
    # Get available slots
    available_slots = BookingSlot.get_available_slots(ruangan, tanggal)
    
    return JsonResponse({
        'ruangan': ruangan.nama,
        'tanggal': tanggal.strftime('%Y-%m-%d'),
        'available_slots': available_slots
    })


@require_http_methods(["GET"])
def api_booked_dates(request, ruangan_id):
    """API endpoint to get dates that have any bookings (for calendar marking)"""
    ruangan = get_object_or_404(Ruangan, pk=ruangan_id, is_active=True)
    
    # Get month and year from query params
    month = int(request.GET.get('month', timezone.now().month))
    year = int(request.GET.get('year', timezone.now().year))
    
    # Get all confirmed bookings for this room in the specified month
    bookings = Booking.objects.filter(
        ruangan=ruangan,
        status='CONFIRMED',
        tanggal__month=month,
        tanggal__year=year
    )
    
    # Get unique dates
    booked_dates = list(set([booking.tanggal.strftime('%Y-%m-%d') for booking in bookings]))
    
    # Get fully booked dates (all 15 slots are booked)
    fully_booked_dates = []
    for booking in bookings:
        booked_slots = BookingSlot.get_booked_slots(ruangan, booking.tanggal)
        if len(booked_slots) >= 15:  # All slots booked
            fully_booked_dates.append(booking.tanggal.strftime('%Y-%m-%d'))
    
    return JsonResponse({
        'ruangan': ruangan.nama,
        'month': month,
        'year': year,
        'partially_booked_dates': booked_dates,
        'fully_booked_dates': fully_booked_dates
    })
