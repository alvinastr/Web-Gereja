from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Booking, BookingSlot, Ruangan


class BookingForm(forms.ModelForm):
    """Form untuk peminjaman ruangan"""
    
    # Custom fields
    time_slots = forms.MultipleChoiceField(
        required=True,
        widget=forms.CheckboxSelectMultiple,
        label="Pilih Waktu (bisa pilih lebih dari 1 slot)"
    )
    
    class Meta:
        model = Booking
        fields = [
            'ruangan', 'nama_peminjam', 'no_hp', 'email', 'tanggal',
            'tujuan', 'jumlah_peserta',
            'perlengkapan_proyektor', 'perlengkapan_mic',
            'perlengkapan_sound', 'perlengkapan_ac', 'perlengkapan_lainnya',
            'surat_izin'
        ]
        widgets = {
            'ruangan': forms.Select(attrs={'class': 'form-control'}),
            'nama_peminjam': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nama lengkap Anda'
            }),
            'no_hp': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Contoh: 081234567890'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@example.com'
            }),
            'tanggal': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'tujuan': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Jelaskan tujuan peminjaman ruangan'
            }),
            'jumlah_peserta': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1
            }),
            'perlengkapan_lainnya': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Sebutkan perlengkapan tambahan jika ada'
            }),
            'surat_izin': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.jpg,.jpeg,.png'
            })
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.ruangan_id = kwargs.pop('ruangan_id', None)
        self.tanggal_value = kwargs.pop('tanggal', None)
        
        super().__init__(*args, **kwargs)
        
        # Filter only active ruangan
        self.fields['ruangan'].queryset = Ruangan.objects.filter(is_active=True)
        
        # Pre-fill user data if logged in
        if self.user and self.user.is_authenticated:
            if not self.instance.pk:  # Only for new bookings
                self.fields['nama_peminjam'].initial = self.user.get_full_name() or self.user.username
                self.fields['email'].initial = self.user.email
        
        # Set time slots choices based on ruangan and tanggal
        if self.ruangan_id and self.tanggal_value:
            try:
                ruangan = Ruangan.objects.get(pk=self.ruangan_id)
                available_slots = BookingSlot.get_available_slots(ruangan, self.tanggal_value)
                
                self.fields['time_slots'].choices = [
                    (f"{slot['jam_mulai'].strftime('%H:%M')}-{slot['jam_selesai'].strftime('%H:%M')}", 
                     slot['display'])
                    for slot in available_slots
                ]
            except Ruangan.DoesNotExist:
                self.fields['time_slots'].choices = []
        else:
            self.fields['time_slots'].choices = []

    def clean_tanggal(self):
        """Validate booking date"""
        tanggal = self.cleaned_data.get('tanggal')
        
        if not tanggal:
            raise ValidationError("Tanggal harus diisi.")
        
        # Must be at least 1 day in advance
        tomorrow = timezone.now().date() + timedelta(days=1)
        if tanggal < tomorrow:
            raise ValidationError(
                f"Peminjaman harus minimal 1 hari sebelumnya. "
                f"Tanggal paling cepat: {tomorrow.strftime('%d %B %Y')}"
            )
        
        # Maximum 30 days ahead
        max_date = timezone.now().date() + timedelta(days=30)
        if tanggal > max_date:
            raise ValidationError(
                f"Peminjaman maksimal 30 hari ke depan. "
                f"Tanggal maksimal: {max_date.strftime('%d %B %Y')}"
            )
        
        return tanggal

    def clean_jumlah_peserta(self):
        """Validate jumlah peserta against room capacity"""
        jumlah = self.cleaned_data.get('jumlah_peserta')
        ruangan = self.cleaned_data.get('ruangan')
        
        if ruangan and jumlah:
            if jumlah > ruangan.kapasitas:
                raise ValidationError(
                    f"Jumlah peserta ({jumlah}) melebihi kapasitas ruangan "
                    f"({ruangan.kapasitas} orang)."
                )
        
        return jumlah

    def clean_time_slots(self):
        """Validate time slots"""
        slots = self.cleaned_data.get('time_slots')
        
        if not slots:
            raise ValidationError("Pilih minimal 1 slot waktu.")
        
        return slots

    def clean_surat_izin(self):
        """Validate file upload"""
        file = self.cleaned_data.get('surat_izin')
        
        if file:
            # Check file size (max 5MB)
            if file.size > 5 * 1024 * 1024:
                raise ValidationError("Ukuran file maksimal 5MB.")
            
            # Check file extension
            allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
            ext = file.name.lower()[file.name.rfind('.'):]
            if ext not in allowed_extensions:
                raise ValidationError(
                    f"Format file tidak didukung. Gunakan: {', '.join(allowed_extensions)}"
                )
        
        return file

    def clean(self):
        """Additional validation"""
        cleaned_data = super().clean()
        ruangan = cleaned_data.get('ruangan')
        tanggal = cleaned_data.get('tanggal')
        time_slots = cleaned_data.get('time_slots')
        
        # Check if slots are still available (prevent race condition)
        if ruangan and tanggal and time_slots:
            booked_slots = BookingSlot.get_booked_slots(ruangan, tanggal)
            
            for slot in time_slots:
                if slot in booked_slots:
                    raise ValidationError(
                        f"Slot waktu {slot} sudah dibooking oleh user lain. "
                        f"Silakan pilih slot waktu lain."
                    )
        
        return cleaned_data


class CancelBookingForm(forms.Form):
    """Form untuk membatalkan booking (admin only)"""
    
    cancelled_reason = forms.CharField(
        label="Alasan Pembatalan",
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Jelaskan alasan pembatalan booking ini'
        }),
        required=True
    )
