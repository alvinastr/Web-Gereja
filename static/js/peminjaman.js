/**
 * Peminjaman Ruangan JavaScript
 * Handles calendar interaction and AJAX requests
 */

console.log('==> peminjaman.js loaded successfully');

// Calendar state
let currentDate = new Date();
let selectedDate = null;

/**
 * Initialize booking calendar
 */
function initBookingCalendar(ruanganId, initialDate = null) {
    console.log('==> initBookingCalendar called');
    console.log('==> ruanganId:', ruanganId);
    console.log('==> initialDate:', initialDate);
    
    const calendarContainer = document.getElementById('booking-calendar');
    console.log('==> calendarContainer found:', !!calendarContainer);
    
    if (!calendarContainer) {
        console.error('ERROR: Calendar container (#booking-calendar) not found!');
        return;
    }
    
    // Clear loading indicator
    calendarContainer.innerHTML = '';
    console.log('==> Loading indicator cleared');
    
    if (initialDate && initialDate !== 'None' && initialDate !== 'null' && initialDate !== '') {
        try {
            selectedDate = new Date(initialDate);
            currentDate = new Date(initialDate);
            console.log('==> Selected date set to:', selectedDate);
        } catch (e) {
            console.error('ERROR parsing initial date:', e);
            selectedDate = null;
        }
    } else {
        console.log('==> No initial date, showing current month');
    }
    
    try {
        console.log('==> Calling renderCalendar...');
        renderCalendar(ruanganId);
        console.log('==> Calling setupCalendarNavigation...');
        setupCalendarNavigation(ruanganId);
        console.log('==> Calendar initialization complete!');
    } catch (error) {
        console.error('ERROR initializing calendar:', error);
        console.error('Error stack:', error.stack);
        calendarContainer.innerHTML = `
            <div class="alert alert-danger">
                <i class="fas fa-exclamation-triangle me-2"></i>
                Gagal memuat kalender. Silakan refresh halaman.
                <br><small>Error: ${error.message}</small>
            </div>
        `;
    }
}

/**
 * Render calendar for current month
 */
function renderCalendar(ruanganId) {
    console.log('==> renderCalendar called');
    
    const calendarContainer = document.getElementById('booking-calendar');
    if (!calendarContainer) {
        console.error('ERROR: Calendar container not found during render!');
        return;
    }
    
    console.log('==> Rendering calendar for:', currentDate);
    
    const year = currentDate.getFullYear();
    const month = currentDate.getMonth();
    console.log('==> Year:', year, 'Month:', month);
    
    // Build calendar HTML
    let calendarHTML = '<div class="calendar-container">';
    
    // Header
    calendarHTML += '<div class="calendar-header">';
    calendarHTML += '<button type="button" id="prev-month" aria-label="Previous Month">&laquo;</button>';
    calendarHTML += `<h5 class="mb-0">${getMonthName(month)} ${year}</h5>`;
    calendarHTML += '<button type="button" id="next-month" aria-label="Next Month">&raquo;</button>';
    calendarHTML += '</div>';
    
    // Day headers
    calendarHTML += '<div class="calendar-grid">';
    const dayNames = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];
    dayNames.forEach(day => {
        calendarHTML += `<div class="calendar-day-header">${day}</div>`;
    });
    
    // Get first day of month and total days
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);
    const maxDate = new Date(today);
    maxDate.setDate(maxDate.getDate() + 30);
    
    // Previous month's trailing days
    const prevMonthDays = new Date(year, month, 0).getDate();
    for (let i = firstDay - 1; i >= 0; i--) {
        const day = prevMonthDays - i;
        calendarHTML += `<div class="calendar-day other-month">${day}</div>`;
    }
    
    // Current month's days
    for (let day = 1; day <= daysInMonth; day++) {
        const dateObj = new Date(year, month, day);
        const dateStr = formatDate(dateObj);
        
        let classes = 'calendar-day';
        let disabled = false;
        
        // Check if today
        if (isSameDate(dateObj, today)) {
            classes += ' today';
        }
        
        // Check if selected
        if (selectedDate && isSameDate(dateObj, selectedDate)) {
            classes += ' selected';
        }
        
        // Check if disabled (past or too far in future)
        if (dateObj < tomorrow || dateObj > maxDate) {
            classes += ' disabled';
            disabled = true;
        }
        
        const dataAttr = disabled ? '' : `data-date="${dateStr}"`;
        calendarHTML += `<div class="${classes}" ${dataAttr}>${day}</div>`;
    }
    
    // Next month's leading days
    const totalCells = firstDay + daysInMonth;
    const remainingCells = 7 - (totalCells % 7);
    if (remainingCells < 7) {
        for (let day = 1; day <= remainingCells; day++) {
            calendarHTML += `<div class="calendar-day other-month">${day}</div>`;
        }
    }
    
    calendarHTML += '</div>'; // Close calendar-grid
    calendarHTML += '</div>'; // Close calendar-container
    
    console.log('Setting calendar HTML, length:', calendarHTML.length);
    calendarContainer.innerHTML = calendarHTML;
    console.log('Calendar rendered successfully');
    
    // Add click handlers to calendar days
    setupCalendarDayClicks(ruanganId);
    
    // Load booked dates for this month
    loadBookedDates(ruanganId, month + 1, year);
}

/**
 * Setup calendar navigation buttons
 */
function setupCalendarNavigation(ruanganId) {
    document.addEventListener('click', function(e) {
        if (e.target.id === 'prev-month' || e.target.closest('#prev-month')) {
            currentDate.setMonth(currentDate.getMonth() - 1);
            renderCalendar(ruanganId);
        } else if (e.target.id === 'next-month' || e.target.closest('#next-month')) {
            currentDate.setMonth(currentDate.getMonth() + 1);
            renderCalendar(ruanganId);
        }
    });
}

/**
 * Setup click handlers for calendar days
 */
function setupCalendarDayClicks(ruanganId) {
    const calendarDays = document.querySelectorAll('.calendar-day[data-date]');
    
    calendarDays.forEach(day => {
        day.addEventListener('click', function() {
            const dateStr = this.getAttribute('data-date');
            if (dateStr) {
                // Redirect to booking page with selected date
                const url = `${window.location.pathname}?tanggal=${dateStr}`;
                window.location.href = url;
            }
        });
    });
}

/**
 * Load booked dates from API
 */
function loadBookedDates(ruanganId, month, year) {
    if (typeof window.apiBookedDatesUrl === 'undefined') {
        console.warn('apiBookedDatesUrl not defined, skipping booked dates load');
        return;
    }
    
    const url = `${window.apiBookedDatesUrl}?month=${month}&year=${year}`;
    console.log('Loading booked dates from:', url);
    
    fetch(url)
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('Booked dates loaded:', data);
            // Mark partially booked dates
            if (data.partially_booked_dates) {
                data.partially_booked_dates.forEach(dateStr => {
                    const dayElement = document.querySelector(`[data-date="${dateStr}"]`);
                    if (dayElement && !dayElement.classList.contains('fully-booked')) {
                        dayElement.classList.add('partially-booked');
                    }
                });
            }
            
            // Mark fully booked dates
            if (data.fully_booked_dates) {
                data.fully_booked_dates.forEach(dateStr => {
                    const dayElement = document.querySelector(`[data-date="${dateStr}"]`);
                    if (dayElement) {
                        dayElement.classList.remove('partially-booked');
                        dayElement.classList.add('fully-booked');
                        dayElement.removeAttribute('data-date');
                        dayElement.style.cursor = 'not-allowed';
                    }
                });
            }
        })
        .catch(error => {
            console.error('Error loading booked dates:', error);
        });
}

/**
 * Load available time slots for a date (AJAX)
 */
function loadAvailableSlots(ruanganId, dateStr) {
    if (typeof window.apiAvailableSlotsUrl === 'undefined') return;
    
    const modal = new bootstrap.Modal(document.getElementById('loadingModal'));
    modal.show();
    
    const url = `${window.apiAvailableSlotsUrl}?tanggal=${dateStr}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            modal.hide();
            
            if (data.available_slots && data.available_slots.length > 0) {
                updateTimeSlotsUI(data.available_slots);
            } else {
                showNoSlotsMessage();
            }
        })
        .catch(error => {
            modal.hide();
            console.error('Error loading time slots:', error);
            alert('Terjadi kesalahan saat memuat slot waktu. Silakan refresh halaman.');
        });
}

/**
 * Update time slots UI with available slots
 */
function updateTimeSlotsUI(slots) {
    const container = document.getElementById('time-slots-container');
    if (!container) return;
    
    let html = '';
    
    if (slots.length === 0) {
        html = `
            <div class="col-12">
                <div class="alert alert-warning">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    Semua slot waktu sudah dibooking pada tanggal ini. Silakan pilih tanggal lain.
                </div>
            </div>
        `;
    } else {
        slots.forEach((slot, index) => {
            const slotValue = `${slot.jam_mulai}-${slot.jam_selesai}`;
            const inputId = `id_time_slots_${index}`;
            
            html += `
                <div class="col-6 col-md-4">
                    <div class="form-check time-slot-checkbox">
                        <input class="form-check-input" type="checkbox" name="time_slots" 
                               value="${slotValue}" id="${inputId}">
                        <label class="form-check-label w-100" for="${inputId}">
                            ${slot.display}
                        </label>
                    </div>
                </div>
            `;
        });
    }
    
    container.innerHTML = html;
}

/**
 * Show no slots available message
 */
function showNoSlotsMessage() {
    const container = document.getElementById('time-slots-container');
    if (!container) return;
    
    container.innerHTML = `
        <div class="col-12">
            <div class="alert alert-warning">
                <i class="fas fa-exclamation-triangle me-2"></i>
                Semua slot waktu sudah dibooking pada tanggal ini. Silakan pilih tanggal lain.
            </div>
        </div>
    `;
}

/**
 * Utility: Get month name in Indonesian
 */
function getMonthName(month) {
    const months = [
        'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
        'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
    ];
    return months[month];
}

/**
 * Utility: Format date as YYYY-MM-DD
 */
function formatDate(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
}

/**
 * Utility: Check if two dates are the same day
 */
function isSameDate(date1, date2) {
    return date1.getFullYear() === date2.getFullYear() &&
           date1.getMonth() === date2.getMonth() &&
           date1.getDate() === date2.getDate();
}

/**
 * Form validation before submit
 */
document.addEventListener('DOMContentLoaded', function() {
    const bookingForm = document.getElementById('booking-form');
    
    if (bookingForm) {
        // Time slot selection counter
        setupTimeSlotCounter();
        
        bookingForm.addEventListener('submit', function(e) {
            // Check if at least one time slot is selected
            const checkedSlots = document.querySelectorAll('input[name="time_slots"]:checked');
            
            if (checkedSlots.length === 0) {
                e.preventDefault();
                alert('⚠️ Silakan pilih minimal 1 slot waktu.');
                
                // Scroll to time slots
                const timeSlotsContainer = document.getElementById('time-slots-container');
                if (timeSlotsContainer) {
                    timeSlotsContainer.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
                
                return false;
            }
            
            // Show loading state
            const submitBtn = document.getElementById('submit-booking');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Mengirim Permohonan...';
            }
            
            return true;
        });
    }
});

/**
 * Setup time slot selection counter and display
 */
function setupTimeSlotCounter() {
    const timeSlotCheckboxes = document.querySelectorAll('input[name="time_slots"]');
    const selectedSlotsInfo = document.querySelector('.selected-slots-info');
    const selectedSlotsCount = document.getElementById('selected-slots-count');
    const selectedSlotsDuration = document.getElementById('selected-slots-duration');
    
    if (timeSlotCheckboxes.length === 0) return;
    
    // Update counter on checkbox change
    timeSlotCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            updateSlotCounter();
        });
    });
    
    function updateSlotCounter() {
        const checkedSlots = document.querySelectorAll('input[name="time_slots"]:checked');
        const count = checkedSlots.length;
        const duration = count; // Each slot is 1 hour
        
        if (count > 0) {
            selectedSlotsInfo.style.display = 'block';
            selectedSlotsCount.textContent = count;
            selectedSlotsDuration.textContent = duration;
            
            // Add success animation
            selectedSlotsInfo.style.animation = 'none';
            setTimeout(() => {
                selectedSlotsInfo.style.animation = 'slideIn 0.3s ease';
            }, 10);
        } else {
            selectedSlotsInfo.style.display = 'none';
        }
    }
}

/**
 * Auto-dismiss alerts after 5 seconds
 */
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert:not(.alert-dismissible)');
    
    alerts.forEach(alert => {
        // Skip alerts that shouldn't auto-dismiss
        if (alert.classList.contains('alert-danger') || 
            alert.classList.contains('alert-warning')) {
            return;
        }
        
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});

/**
 * Form input validation helpers
 */
document.addEventListener('DOMContentLoaded', function() {
    // Phone number validation
    const phoneInput = document.querySelector('input[name="no_hp"]');
    if (phoneInput) {
        phoneInput.addEventListener('input', function(e) {
            // Remove non-numeric characters
            this.value = this.value.replace(/[^0-9+]/g, '');
        });
    }
    
    // Participant count validation
    const participantInput = document.querySelector('input[name="jumlah_peserta"]');
    if (participantInput) {
        participantInput.addEventListener('input', function(e) {
            // Remove non-numeric characters
            this.value = this.value.replace(/[^0-9]/g, '');
            
            // Check against capacity
            const capacity = parseInt(this.max);
            const value = parseInt(this.value);
            
            if (value > capacity) {
                this.setCustomValidity(`Jumlah peserta tidak boleh melebihi kapasitas ruangan (${capacity} orang)`);
            } else if (value < 1) {
                this.setCustomValidity('Jumlah peserta minimal 1 orang');
            } else {
                this.setCustomValidity('');
            }
        });
    }
    
    // File upload validation
    const fileInput = document.querySelector('input[name="surat_izin"]');
    if (fileInput) {
        fileInput.addEventListener('change', function(e) {
            const file = this.files[0];
            if (file) {
                // Check file size (5MB max)
                const maxSize = 5 * 1024 * 1024; // 5MB in bytes
                if (file.size > maxSize) {
                    alert('⚠️ Ukuran file terlalu besar! Maksimal 5MB.');
                    this.value = '';
                    return;
                }
                
                // Check file extension
                const allowedExts = ['pdf', 'jpg', 'jpeg', 'png'];
                const fileExt = file.name.split('.').pop().toLowerCase();
                if (!allowedExts.includes(fileExt)) {
                    alert('⚠️ Format file tidak didukung! Hanya PDF, JPG, JPEG, atau PNG.');
                    this.value = '';
                    return;
                }
                
                // Show file name feedback
                const feedback = document.createElement('small');
                feedback.className = 'text-success mt-2 d-block';
                feedback.innerHTML = `<i class="fas fa-check-circle me-1"></i> File terpilih: ${file.name}`;
                
                // Remove previous feedback if exists
                const existingFeedback = this.parentElement.querySelector('.text-success');
                if (existingFeedback) {
                    existingFeedback.remove();
                }
                
                this.parentElement.appendChild(feedback);
            }
        });
    }
});

/**
 * Smooth scroll to top button
 */
document.addEventListener('DOMContentLoaded', function() {
    // Create scroll to top button
    const scrollBtn = document.createElement('button');
    scrollBtn.innerHTML = '<i class="fas fa-arrow-up"></i>';
    scrollBtn.className = 'scroll-to-top';
    scrollBtn.style.cssText = `
        position: fixed;
        bottom: 30px;
        right: 30px;
        width: 50px;
        height: 50px;
        border-radius: 50%;
        background: linear-gradient(135deg, rgb(255, 196, 0) 0%, rgb(255, 176, 0) 100%);
        color: #333;
        border: none;
        font-size: 1.25rem;
        cursor: pointer;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        display: none;
        z-index: 1000;
        transition: all 0.3s ease;
    `;
    
    document.body.appendChild(scrollBtn);
    
    // Show/hide scroll button
    window.addEventListener('scroll', function() {
        if (window.pageYOffset > 300) {
            scrollBtn.style.display = 'block';
        } else {
            scrollBtn.style.display = 'none';
        }
    });
    
    // Scroll to top on click
    scrollBtn.addEventListener('click', function() {
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
    
    // Hover effect
    scrollBtn.addEventListener('mouseenter', function() {
        this.style.transform = 'scale(1.1)';
    });
    
    scrollBtn.addEventListener('mouseleave', function() {
        this.style.transform = 'scale(1)';
    });
});
