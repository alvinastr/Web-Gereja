from django.core.management.base import BaseCommand
from apps.peminjaman.models import Ruangan


class Command(BaseCommand):
    help = 'Populate database with sample ruangan data'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample ruangan data...')
        
        ruangan_data = [
            {
                'nama': 'Ruang Doa Kecil',
                'kapasitas': 15,
                'fasilitas': 'AC, Kursi lipat 15 unit, Meja kecil, Pencahayaan yang baik, Dekat dengan toilet',
            },
            {
                'nama': 'Ruang Pertemuan',
                'kapasitas': 30,
                'fasilitas': 'AC, Kursi 30 unit, Meja panjang, Whiteboard, Proyektor, Sound system, WiFi',
            },
            {
                'nama': 'Aula Gereja',
                'kapasitas': 100,
                'fasilitas': 'AC, Kursi 100 unit, Panggung, Sound system lengkap, Proyektor, Lighting, Toilet dalam ruangan',
            },
            {
                'nama': 'Ruang Katekese',
                'kapasitas': 25,
                'fasilitas': 'AC, Kursi anak 25 unit, Papan tulis, Rak buku, Meja guru, Toilet terdekat',
            },
            {
                'nama': 'Ruang Sekretariat',
                'kapasitas': 10,
                'fasilitas': 'AC, Meja kerja 3 unit, Kursi 10 unit, Lemari arsip, Printer, WiFi, Pantry kecil',
            },
        ]
        
        created_count = 0
        for data in ruangan_data:
            ruangan, created = Ruangan.objects.get_or_create(
                nama=data['nama'],
                defaults={
                    'kapasitas': data['kapasitas'],
                    'fasilitas': data['fasilitas'],
                    'is_active': True
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Created: {ruangan.nama} (Kapasitas: {ruangan.kapasitas})')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'- Already exists: {ruangan.nama}')
                )
        
        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {created_count} out of {len(ruangan_data)} ruangan'
            )
        )
        self.stdout.write('')
        self.stdout.write('You can now access the booking system at: /peminjaman/')
