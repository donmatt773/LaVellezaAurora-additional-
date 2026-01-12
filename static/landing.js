// landing.js - scripts for the landing page

console.log('landing.js loaded');

document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM fully loaded');

    // Fade-in effect
    var main = document.querySelector('.landing-main');
    if (main) {
        main.style.opacity = 0;
        main.style.transition = 'opacity 1s';
        setTimeout(function() {
            main.style.opacity = 1;
        }, 100);
    }

    // Smooth scrolling for navigation links
    document.querySelectorAll('.landing-nav-link').forEach(link => {
        link.addEventListener('click', function(e) {
            if (this.getAttribute('href').startsWith('#')) {
                e.preventDefault();
                const targetId = this.getAttribute('href').substring(1);
                const targetSection = document.getElementById(targetId);
                if (targetSection) {
                    targetSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }
        });
    });

    // Staff Only Modal logic
    var loginIcon = document.getElementById('login-person-icon');
    var staffModal = document.getElementById('staffOnlyModal');
    var closeStaffBtn = document.getElementById('closeStaffModalBtn');
    if (loginIcon && staffModal && closeStaffBtn) {
        loginIcon.onclick = function() { staffModal.style.display = 'flex'; };
        closeStaffBtn.onclick = function() { staffModal.style.display = 'none'; };
    }

    // Swiper initialization
    if (typeof Swiper !== 'undefined') {
        new Swiper('.rooms-slider', {
            slidesPerView: 2,
            spaceBetween: 40,
            loop: false,
            pagination: { el: '.rooms-slider .swiper-pagination', clickable: true },
            breakpoints: { 640: { slidesPerView: 1 }, 768: { slidesPerView: 2 }, 1024: { slidesPerView: 2 } }
        });
        new Swiper('.food-slider', {
            slidesPerView: 1,
            spaceBetween: 40,
            loop: false,
            navigation: { nextEl: '.swiper-button-next', prevEl: '.swiper-button-prev' }
        });
    }

    // Booking overlay close button logic
    var bookingOverlay = document.getElementById('bookingOverlay');
    var closeBookingBtn = document.getElementById('closeBookingBtn');
    var bookingForm = bookingOverlay ? bookingOverlay.querySelector('.booking-form') : null;
    if (bookingOverlay && closeBookingBtn) {
        closeBookingBtn.onclick = function() { bookingOverlay.style.display = 'none'; };
        if (bookingForm) {
            bookingForm.addEventListener('click', function(e) { e.stopPropagation(); });
        }
    }

    // Only keep logic for landing page elements here
    // Remove booking modal and confirmation modal logic that belongs to rooms.js
});
