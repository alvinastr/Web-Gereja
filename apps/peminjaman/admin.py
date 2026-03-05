from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from .models import Ruangan, Booking, BookingSlot
from .services import BookingService
from config.admin_site import admin_site


class BookingSlotInline(admin.TabularInline):
    """Inline for time slots in booking admin"""
    model = BookingSlot
    extra = 0
    readonly_fields = ['jam_mulai', 'jam_selesai']
    can_delete = False
    
    def has_add_permission(self, request, obj=None):
        return False


class RuanganAdmin(admin.ModelAdmin):
    """Admin for Ruangan model"""
    list_display = ['nama', 'kapasitas', 'is_active', 'total_bookings', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['nama', 'fasilitas']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Informasi Ruangan', {
            'fields': ('nama', 'kapasitas', 'fasilitas', 'gambar', 'is_active')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def total_bookings(self, obj):
        """Show total confirmed bookings"""
        count = obj.bookings.filter(status='CONFIRMED').count()
        return format_html(
            '<span style="color: green; font-weight: bold;">{}</span>',
            count
        )
    total_bookings.short_description = 'Total Booking'


class BookingAdmin(admin.ModelAdmin):
    """Admin for Booking model"""
    list_display = [
        'id', 'nama_peminjam', 'ruangan', 'tanggal', 
        'time_slots_display', 'status_badge', 'created_at'
    ]
    list_filter = [
        'status', 'ruangan', 'tanggal', 'created_at',
        'perlengkapan_proyektor', 'perlengkapan_mic', 
        'perlengkapan_sound', 'perlengkapan_ac'
    ]
    search_fields = [
        'nama_peminjam', 'email', 'no_hp', 'tujuan'
    ]
    readonly_fields = [
        'user', 'created_at', 'updated_at', 
        'cancelled_by', 'cancelled_at', 'time_slots_display',
        'perlengkapan_display', 'surat_izin_link'
    ]
    
    date_hierarchy = 'tanggal'
    inlines = [BookingSlotInline]
    
    fieldsets = (
        ('Status Booking', {
            'fields': ('status', 'time_slots_display')
        }),
        ('Informasi Ruangan', {
            'fields': ('ruangan', 'tanggal', 'jumlah_peserta')
        }),
        ('Data Peminjam', {
            'fields': ('user', 'nama_peminjam', 'no_hp', 'email')
        }),
        ('Detail Peminjaman', {
            'fields': ('tujuan', 'perlengkapan_display', 'surat_izin_link')
        }),
        ('Perlengkapan Detail', {
            'fields': (
                'perlengkapan_proyektor', 'perlengkapan_mic',
                'perlengkapan_sound', 'perlengkapan_ac',
                'perlengkapan_lainnya'
            ),
            'classes': ('collapse',)
        }),
        ('Pembatalan', {
            'fields': ('cancelled_reason', 'cancelled_by', 'cancelled_at'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['cancel_bookings']
    
    def status_badge(self, obj):
        """Display status with color badge"""
        colors = {
            'CONFIRMED': 'green',
            'PENDING': 'orange',
            'CANCELLED': 'red'
        }
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            colors.get(obj.status, 'gray'),
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def time_slots_display(self, obj):
        """Display formatted time slots"""
        return obj.get_time_slots_display()
    time_slots_display.short_description = 'Waktu Booking'
    
    def perlengkapan_display(self, obj):
        """Display formatted perlengkapan"""
        return obj.get_perlengkapan_display()
    perlengkapan_display.short_description = 'Perlengkapan'
    
    def surat_izin_link(self, obj):
        """Display download link for surat izin"""
        if obj.surat_izin:
            return format_html(
                '<a href="{}" target="_blank" class="button">Download Surat Izin</a>',
                obj.surat_izin.url
            )
        return "-"
    surat_izin_link.short_description = 'Surat Izin'
    
    def cancel_bookings(self, request, queryset):
        """Action to cancel selected bookings"""
        confirmed_bookings = queryset.filter(status='CONFIRMED')
        count = confirmed_bookings.count()
        
        if count == 0:
            self.message_user(
                request,
                "Tidak ada booking yang bisa dibatalkan (hanya booking CONFIRMED yang bisa dibatalkan).",
                level=messages.WARNING
            )
            return
        
        # Cancel each booking
        for booking in confirmed_bookings:
            BookingService.cancel_booking(
                booking=booking,
                cancelled_by=request.user,
                reason="Dibatalkan oleh admin melalui bulk action"
            )
        
        self.message_user(
            request,
            f"{count} booking berhasil dibatalkan. Email notifikasi telah dikirim.",
            level=messages.SUCCESS
        )
    
    cancel_bookings.short_description = "Batalkan booking yang dipilih"
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of bookings (use cancel instead)"""
        return False
    
    def get_readonly_fields(self, request, obj=None):
        """Make most fields readonly for existing bookings"""
        if obj:  # Editing existing booking
            return self.readonly_fields + [
                'ruangan', 'tanggal', 'nama_peminjam', 'no_hp', 
                'email', 'tujuan', 'jumlah_peserta',
                'perlengkapan_proyektor', 'perlengkapan_mic',
                'perlengkapan_sound', 'perlengkapan_ac',
                'perlengkapan_lainnya', 'surat_izin'
            ]
        return self.readonly_fields


class BookingSlotAdmin(admin.ModelAdmin):
    """Admin for BookingSlot model"""
    list_display = ['booking', 'jam_mulai', 'jam_selesai', 'booking_status']
    list_filter = ['jam_mulai', 'booking__status', 'booking__ruangan']
    search_fields = ['booking__nama_peminjam', 'booking__ruangan__nama']
    readonly_fields = ['booking', 'jam_mulai', 'jam_selesai']
    
    def booking_status(self, obj):
        """Show booking status"""
        return obj.booking.get_status_display()
    booking_status.short_description = 'Status Booking'
    
    def has_add_permission(self, request):
        """Prevent manual creation of slots"""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of slots"""
        return False


# Register models to custom admin site
admin_site.register(Ruangan, RuanganAdmin)
admin_site.register(Booking, BookingAdmin)
admin_site.register(BookingSlot, BookingSlotAdmin)
