from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.utils import timezone
from .models import Booking, BookingSlot
from datetime import datetime


class BookingService:
    """Service class untuk handle business logic peminjaman ruangan"""
    
    @staticmethod
    def create_booking(form_data, time_slots, user=None):
        """
        Create new booking with time slots
        
        Args:
            form_data: Cleaned data from BookingForm
            time_slots: List of selected time slot strings (e.g., ['09:00-10:00', '10:00-11:00'])
            user: User object if logged in
        
        Returns:
            Booking object
        """
        # Create booking
        booking = Booking(
            ruangan=form_data['ruangan'],
            user=user if user and user.is_authenticated else None,
            nama_peminjam=form_data['nama_peminjam'],
            no_hp=form_data['no_hp'],
            email=form_data['email'],
            tanggal=form_data['tanggal'],
            tujuan=form_data['tujuan'],
            jumlah_peserta=form_data['jumlah_peserta'],
            perlengkapan_proyektor=form_data.get('perlengkapan_proyektor', False),
            perlengkapan_mic=form_data.get('perlengkapan_mic', False),
            perlengkapan_sound=form_data.get('perlengkapan_sound', False),
            perlengkapan_ac=form_data.get('perlengkapan_ac', False),
            perlengkapan_lainnya=form_data.get('perlengkapan_lainnya', ''),
            surat_izin=form_data['surat_izin'],
            status='CONFIRMED'
        )
        booking.save()
        
        # Create time slots
        for slot_str in time_slots:
            jam_mulai_str, jam_selesai_str = slot_str.split('-')
            jam_mulai = datetime.strptime(jam_mulai_str, '%H:%M').time()
            jam_selesai = datetime.strptime(jam_selesai_str, '%H:%M').time()
            
            BookingSlot.objects.create(
                booking=booking,
                jam_mulai=jam_mulai,
                jam_selesai=jam_selesai
            )
        
        # Send confirmation email
        EmailService.send_booking_confirmation(booking)
        
        return booking
    
    @staticmethod
    def cancel_booking(booking, cancelled_by, reason):
        """
        Cancel a booking
        
        Args:
            booking: Booking object
            cancelled_by: User who cancelled (admin)
            reason: Reason for cancellation
        
        Returns:
            Updated Booking object
        """
        booking.status = 'CANCELLED'
        booking.cancelled_reason = reason
        booking.cancelled_by = cancelled_by
        booking.cancelled_at = timezone.now()
        booking.save()
        
        # Send cancellation email
        EmailService.send_booking_cancellation(booking)
        
        return booking


class EmailService:
    """Service class untuk handle email notifications"""
    
    @staticmethod
    def send_booking_confirmation(booking):
        """Send booking confirmation email to user"""
        subject = f'Konfirmasi Peminjaman Ruangan - {booking.ruangan.nama}'
        
        context = {
            'booking': booking,
            'site_name': 'Gereja Santo Yohanes Paulus II',
        }
        
        # Render HTML email
        html_message = render_to_string('peminjaman/email/booking_confirmation.html', context)
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.email],
                html_message=html_message,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Error sending confirmation email: {e}")
            return False
    
    @staticmethod
    def send_booking_cancellation(booking):
        """Send booking cancellation email to user"""
        subject = f'Pembatalan Peminjaman Ruangan - {booking.ruangan.nama}'
        
        context = {
            'booking': booking,
            'site_name': 'Gereja Santo Yohanes Paulus II',
        }
        
        # Render HTML email
        html_message = render_to_string('peminjaman/email/booking_cancellation.html', context)
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.email],
                html_message=html_message,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Error sending cancellation email: {e}")
            return False
    
    @staticmethod
    def send_booking_reminder(booking, days_before=1):
        """Send reminder email before booking date"""
        subject = f'Reminder: Peminjaman Ruangan - {booking.ruangan.nama}'
        
        context = {
            'booking': booking,
            'days_before': days_before,
            'site_name': 'Gereja Santo Yohanes Paulus II',
        }
        
        # Render HTML email
        html_message = render_to_string('peminjaman/email/booking_reminder.html', context)
        plain_message = strip_tags(html_message)
        
        try:
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.email],
                html_message=html_message,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Error sending reminder email: {e}")
            return False
