from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone
from datetime import datetime, timedelta


class Ruangan(models.Model):
    """Model untuk ruangan yang bisa dipinjam"""
    nama = models.CharField(max_length=100)
    kapasitas = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Jumlah maksimal orang yang bisa ditampung"
    )
    fasilitas = models.TextField(
        blank=True,
        help_text="Deskripsi fasilitas ruangan (AC, Kursi, Meja, dll)"
    )
    gambar = models.ImageField(
        upload_to='peminjaman/ruangan/',
        blank=True,
        null=True
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Centang jika ruangan aktif dan bisa dipinjam"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Ruangan'
        verbose_name_plural = 'Ruangan'
        ordering = ['nama']

    def __str__(self):
        return f"{self.nama} (Kapasitas: {self.kapasitas})"

    def get_available_dates(self, days_ahead=30):
        """Get list of available dates for booking"""
        today = timezone.now().date()
        return [today + timedelta(days=i) for i in range(1, days_ahead + 1)]


class Booking(models.Model):
    """Model untuk peminjaman ruangan"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Dikonfirmasi'),
        ('CANCELLED', 'Dibatalkan'),
    ]
    
    # Relasi
    ruangan = models.ForeignKey(
        Ruangan,
        on_delete=models.CASCADE,
        related_name='bookings'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='bookings',
        help_text="User yang booking (jika login)"
    )
    
    # Data Peminjam
    nama_peminjam = models.CharField(
        max_length=100,
        help_text="Nama lengkap peminjam"
    )
    no_hp = models.CharField(
        max_length=20,
        verbose_name="No. HP/WA"
    )
    email = models.EmailField()
    
    # Detail Peminjaman
    tanggal = models.DateField(
        help_text="Tanggal peminjaman ruangan"
    )
    tujuan = models.TextField(
        verbose_name="Tujuan/Keperluan",
        help_text="Jelaskan tujuan peminjaman ruangan"
    )
    jumlah_peserta = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Perkiraan jumlah peserta"
    )
    
    # Perlengkapan
    perlengkapan_proyektor = models.BooleanField(default=False, verbose_name="Proyektor")
    perlengkapan_mic = models.BooleanField(default=False, verbose_name="Microphone")
    perlengkapan_sound = models.BooleanField(default=False, verbose_name="Sound System")
    perlengkapan_ac = models.BooleanField(default=False, verbose_name="AC")
    perlengkapan_lainnya = models.TextField(
        blank=True,
        verbose_name="Perlengkapan Lainnya",
        help_text="Sebutkan perlengkapan tambahan jika ada"
    )
    
    # Dokumen
    surat_izin = models.FileField(
        upload_to='peminjaman/surat/',
        help_text="Upload surat izin permohonan (PDF/Image)"
    )
    
    # Status & Metadata
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='CONFIRMED'
    )
    cancelled_reason = models.TextField(
        blank=True,
        verbose_name="Alasan Pembatalan",
        help_text="Alasan pembatalan oleh admin"
    )
    cancelled_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cancelled_bookings'
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Booking Ruangan'
        verbose_name_plural = 'Booking Ruangan'
        ordering = ['-tanggal', '-created_at']
        indexes = [
            models.Index(fields=['ruangan', 'tanggal', 'status']),
            models.Index(fields=['user', '-created_at']),
        ]

    def __str__(self):
        return f"{self.nama_peminjam} - {self.ruangan.nama} ({self.tanggal})"

    def get_time_slots_display(self):
        """Get formatted time slots string"""
        slots = self.time_slots.order_by('jam_mulai')
        if not slots.exists():
            return "-"
        
        slot_list = [f"{slot.jam_mulai.strftime('%H:%M')}-{slot.jam_selesai.strftime('%H:%M')}" 
                     for slot in slots]
        return ", ".join(slot_list)

    def get_perlengkapan_display(self):
        """Get formatted perlengkapan string"""
        items = []
        if self.perlengkapan_proyektor:
            items.append("Proyektor")
        if self.perlengkapan_mic:
            items.append("Microphone")
        if self.perlengkapan_sound:
            items.append("Sound System")
        if self.perlengkapan_ac:
            items.append("AC")
        if self.perlengkapan_lainnya:
            items.append(f"Lainnya: {self.perlengkapan_lainnya}")
        
        return ", ".join(items) if items else "Tidak ada"

    def is_past(self):
        """Check if booking date is in the past"""
        return self.tanggal < timezone.now().date()

    def can_be_cancelled(self):
        """Check if booking can be cancelled"""
        return self.status == 'CONFIRMED' and not self.is_past()


class BookingSlot(models.Model):
    """Model untuk time slots peminjaman (Many-to-Many)"""
    
    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='time_slots'
    )
    jam_mulai = models.TimeField()
    jam_selesai = models.TimeField()

    class Meta:
        verbose_name = 'Slot Waktu'
        verbose_name_plural = 'Slot Waktu'
        ordering = ['jam_mulai']
        unique_together = ['booking', 'jam_mulai']

    def __str__(self):
        return f"{self.jam_mulai.strftime('%H:%M')} - {self.jam_selesai.strftime('%H:%M')}"

    @staticmethod
    def get_all_time_slots():
        """Generate all available time slots (07:00 - 22:00, 1 hour duration)"""
        slots = []
        for hour in range(7, 22):  # 07:00 to 21:00 (last slot 21:00-22:00)
            jam_mulai = datetime.strptime(f"{hour:02d}:00", "%H:%M").time()
            jam_selesai = datetime.strptime(f"{hour+1:02d}:00", "%H:%M").time()
            slots.append({
                'jam_mulai': jam_mulai,
                'jam_selesai': jam_selesai,
                'display': f"{jam_mulai.strftime('%H:%M')} - {jam_selesai.strftime('%H:%M')}"
            })
        return slots

    @staticmethod
    def get_booked_slots(ruangan, tanggal):
        """Get list of booked time slots for a specific room and date"""
        confirmed_bookings = Booking.objects.filter(
            ruangan=ruangan,
            tanggal=tanggal,
            status='CONFIRMED'
        )
        
        booked_slots = []
        for booking in confirmed_bookings:
            slots = booking.time_slots.all()
            booked_slots.extend([
                f"{slot.jam_mulai.strftime('%H:%M')}-{slot.jam_selesai.strftime('%H:%M')}"
                for slot in slots
            ])
        
        return booked_slots

    @staticmethod
    def get_available_slots(ruangan, tanggal):
        """Get list of available time slots for a specific room and date"""
        all_slots = BookingSlot.get_all_time_slots()
        booked_slots = BookingSlot.get_booked_slots(ruangan, tanggal)
        
        available = []
        for slot in all_slots:
            slot_key = f"{slot['jam_mulai'].strftime('%H:%M')}-{slot['jam_selesai'].strftime('%H:%M')}"
            if slot_key not in booked_slots:
                available.append(slot)
        
        return available
