document.addEventListener('DOMContentLoaded', function() {
    // Custom Message Modal Function
    window.showMessage = function(message, type = 'info') {
        const modal = document.getElementById('customMessageModal');
        const header = document.getElementById('messageModalHeader');
        const icon = document.getElementById('messageModalIcon');
        const title = document.getElementById('messageModalTitle');
        const text = document.getElementById('messageModalText');
        
        // Set icon and title based on type
        const config = {
            error: { icon: '⚠️', title: 'Error', className: 'error' },
            warning: { icon: '⚠️', title: 'Warning', className: 'warning' },
            success: { icon: '✓', title: 'Success', className: 'success' },
            info: { icon: 'ℹ️', title: 'Information', className: 'info' }
        };
        
        const settings = config[type] || config.info;
        icon.textContent = settings.icon;
        title.textContent = settings.title;
        text.textContent = message;
        
        // Remove old classes and add new one
        header.className = settings.className;
        
        // Show modal
        modal.style.display = 'flex';
    };
    
    // Close message modal
    var closeMessageModalBtn = document.getElementById('closeMessageModalBtn');
    if (closeMessageModalBtn) {
        closeMessageModalBtn.addEventListener('click', function() {
            document.getElementById('customMessageModal').style.display = 'none';
        });
    }
    
    // Close on outside click
    var customMessageModal = document.getElementById('customMessageModal');
    if (customMessageModal) {
        customMessageModal.addEventListener('click', function(e) {
            if (e.target === this) {
                this.style.display = 'none';
            }
        });
    }

    // Staff modal functionality
    const personIcon = document.getElementById('login-person-icon');
    const staffModal = document.getElementById('staffOnlyModal');
    const closeModalBtn = document.getElementById('closeStaffModalBtn');

    if (personIcon && staffModal && closeModalBtn) {
        personIcon.addEventListener('click', function() {
            staffModal.style.display = 'flex';
        });

        closeModalBtn.addEventListener('click', function() {
            staffModal.style.display = 'none';
        });

        window.addEventListener('click', function(event) {
            if (event.target === staffModal) {
                staffModal.style.display = 'none';
            }
        });
    }

    // Book now button functionality (only open modal, do not handle form submission)
    const bookNowButtons = document.querySelectorAll('.book-now-btn');
    bookNowButtons.forEach(button => {
        if (button.type !== 'submit') {
            button.addEventListener('click', function(e) {
                e.preventDefault();
                openBookingModal();
            });
        }
    });

    // Scroll to the selected room if room_uuid is in the URL
    const params = new URLSearchParams(window.location.search);
    const roomId = params.get('room_uuid');
    if (roomId) {
        const el = document.getElementById('room-' + roomId);
        if (el) {
            el.scrollIntoView({ behavior: 'smooth', block: 'center' });
            el.classList.add('highlight-room'); // Optional: add a highlight effect
        }
    }

    // Booking modal logic
    function openBookingModal() {
        var bookingModal = document.getElementById('bookingModal');
        if (bookingModal) {
            bookingModal.style.display = 'flex';
        }
    }
    function closeBookingModal() {
        var bookingModal = document.getElementById('bookingModal');
        if (bookingModal) {
            bookingModal.style.display = 'none';
        }
    }
    var closeBtn = document.getElementById('closeBookingModal');
    if (closeBtn) closeBtn.onclick = closeBookingModal;
    var modal = document.getElementById('bookingModal');
    window.onclick = function(event) {
        if (event.target === modal) closeBookingModal();
    };

    // Date range picker logic
    if (window.flatpickr) {
        const fp = flatpickr("#date_range", {
            mode: "range",
            dateFormat: "F j, Y", // Show month as word
            minDate: "today",
            onChange: function(selectedDates, dateStr, instance) {
                var arrival = document.getElementById('arrival_date');
                var departure = document.getElementById('departure_date');
                if (selectedDates.length === 2) {
                    arrival.value = instance.formatDate(selectedDates[0], "Y-m-d");
                    departure.value = instance.formatDate(selectedDates[1], "Y-m-d");
                } else if (selectedDates.length === 1) {
                    arrival.value = instance.formatDate(selectedDates[0], "Y-m-d");
                    departure.value = '';
                } else {
                    arrival.value = '';
                    departure.value = '';
                }
            },
            onOpen: function(selectedDates, dateStr, instance) {
                setTimeout(function() {
                    let cal = instance.calendarContainer;
                    if (!cal.querySelector('.flatpickr-close-btn')) {
                        let closeBtn = document.createElement('span');
                        closeBtn.textContent = '×';
                        closeBtn.className = 'flatpickr-close-btn';
                        closeBtn.style.position = 'absolute';
                        closeBtn.style.top = '10px';
                        closeBtn.style.right = '18px';
                        closeBtn.style.fontSize = '2em';
                        closeBtn.style.color = '#888';
                        closeBtn.style.cursor = 'pointer';
                        closeBtn.style.zIndex = '3000';
                        closeBtn.onmouseenter = function() { closeBtn.style.color = '#007bff'; };
                        closeBtn.onmouseleave = function() { closeBtn.style.color = '#888'; };
                        closeBtn.onclick = function() { instance.close(); };
                        cal.appendChild(closeBtn);
                    }
                }, 10);
            }
        });
    }

    // Image modal navigation logic
    window.imageModalImages = [];
    window.imageModalIndex = 0;
    window.openImageModal = function(images, index) {
        if (!Array.isArray(images) || images.length === 0) return;
        window.imageModalImages = images.map(img => (typeof img === 'string' ? img : img.url));
        window.imageModalIndex = index || 0;
        updateImageModal();
        document.getElementById('imageModal').style.display = 'flex';
    };
    function updateImageModal() {
        var img = document.getElementById('modalFullImage');
        if (window.imageModalImages.length > 0) {
            img.src = window.imageModalImages[window.imageModalIndex];
        }
        var prevBtn = document.getElementById('prevImageBtn');
        var nextBtn = document.getElementById('nextImageBtn');
        if (prevBtn && nextBtn) {
            prevBtn.style.display = window.imageModalImages.length > 1 ? 'block' : 'none';
            nextBtn.style.display = window.imageModalImages.length > 1 ? 'block' : 'none';
        }
    }
    var closeImgBtn = document.getElementById('closeImageModal');
    if (closeImgBtn) closeImgBtn.onclick = function() {
        document.getElementById('imageModal').style.display = 'none';
    };
    var prevBtn = document.getElementById('prevImageBtn');
    if (prevBtn) prevBtn.onclick = function(e) {
        e.stopPropagation();
        if (window.imageModalImages.length > 1) {
            window.imageModalIndex = (window.imageModalIndex - 1 + window.imageModalImages.length) % window.imageModalImages.length;
            updateImageModal();
        }
    };
    var nextBtn = document.getElementById('nextImageBtn');
    if (nextBtn) nextBtn.onclick = function(e) {
        e.stopPropagation();
        if (window.imageModalImages.length > 1) {
            window.imageModalIndex = (window.imageModalIndex + 1) % window.imageModalImages.length;
            updateImageModal();
        }
    };
    window.addEventListener('click', function(e) {
        var modal = document.getElementById('imageModal');
        if (e.target === modal) modal.style.display = 'none';
    });

    document.querySelectorAll('.view-image-btn').forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.stopPropagation();
            var roomUuid = btn.getAttribute('data-room-uuid');
            if (window.roomImages && window.roomImages[roomUuid]) {
                window.openImageModal(window.roomImages[roomUuid], 0);
            } else {
                showMessage('No images found for this room.', 'info');
            }
        });
    });

    // --- Booking Flow Cleanup ---
    var selectedRoomInfo = null;
    var bookingForm = document.getElementById('bookingForm');
    var confirmModal = document.getElementById('bookingConfirmModal');
    var confirmDetails = document.getElementById('bookingConfirmDetails');
    var confirmBtn = document.getElementById('confirmBookingBtn');
    var cancelBtn = document.getElementById('cancelBookingBtn');
    var thankYouModal = document.getElementById('bookingThankYouModal');
    var closeThankYouModalBtn = document.getElementById('closeThankYouModalBtn');
    var totalPayment = 0;
    var numDays = 1;

    // Book Now button: set room info and open booking modal
    Array.from(document.getElementsByClassName('book-now-btn')).forEach(function(btn) {
        btn.onclick = function(e) {
            e.preventDefault();
            selectedRoomInfo = {
                name: btn.getAttribute('data-room-name'),
                uuid: btn.getAttribute('data-room-uuid'),
                price: btn.getAttribute('data-room-price'),
                type: btn.getAttribute('data-room-type'),
                img: ''
            };
            var roomCard = btn.closest('.room-card');
            if (roomCard) {
                var imgEl = roomCard.querySelector('.room-img');
                if (imgEl) selectedRoomInfo.img = imgEl.src;
            }
            var roomUuidInput = document.getElementById('booking_room_uuid');
            if (roomUuidInput) roomUuidInput.value = selectedRoomInfo.uuid;
            var bookingModal = document.getElementById('bookingModal');
            if (bookingModal) bookingModal.style.display = 'flex';
        };
    });

    // Booking form submit: show confirmation modal
    if (bookingForm) {
        bookingForm.onsubmit = function(e) {
            e.preventDefault();
            var roomUuidInput = document.getElementById('booking_room_uuid');
            if (!roomUuidInput || !roomUuidInput.value) {
                showMessage('Room UUID is missing. Please select a room to book.', 'error');
                return false;
            }
            // Validate phone number
            var phoneInput = document.getElementById('phone_number');
            var phone = phoneInput.value.trim();
            var phonePattern = /^09\d{9}$/;
            if (!phonePattern.test(phone)) {
                showMessage('Please enter a valid Philippine phone number (09XXXXXXXXX, 11 digits).', 'warning');
                phoneInput.focus();
                return false;
            }
            // Validate email
            var emailInput = document.getElementById('email');
            var email = emailInput.value.trim();
            var emailPattern = /^[a-zA-Z0-9._%+-]+@gmail\.com$/;
            if (!emailPattern.test(email)) {
                showMessage('Please enter a valid Gmail address.', 'warning');
                emailInput.focus();
                return false;
            }
            // Gather form data
            var firstName = document.getElementById('first_name').value;
            var lastName = document.getElementById('last_name').value;
            var country = document.getElementById('country').value;
            var province = document.getElementById('province').value;
            var municipality = document.getElementById('municipality').value;
            var zipCode = document.getElementById('zip_code').value;
            var dateRange = document.getElementById('date_range').value;
            var arrivalDate = document.getElementById('arrival_date').value;
            var departureDate = document.getElementById('departure_date').value;
            
            console.log('Date validation - arrival:', arrivalDate, 'departure:', departureDate, 'range:', dateRange);
            console.log('Selected room info:', selectedRoomInfo);
            
            // Validate that dates are selected
            if (!arrivalDate || !departureDate || arrivalDate.trim() === '' || departureDate.trim() === '') {
                showMessage('Please select check-in and check-out dates.', 'warning');
                return false;
            }
            
            // Validate minimum stay for rooms and houses (at least 1 night)
            if (selectedRoomInfo && (selectedRoomInfo.type === 'roomtype' || selectedRoomInfo.type === 'housetype')) {
                const start = new Date(arrivalDate);
                const end = new Date(departureDate);
                const daysDiff = Math.round((end - start) / (1000 * 60 * 60 * 24));
                
                console.log('Room/House validation - type:', selectedRoomInfo.type, 'daysDiff:', daysDiff);
                
                if (daysDiff < 1) {
                    showMessage('Room and House bookings require at least 1 night. Please select a check-out date after your check-in date.', 'warning');
                    return false;
                }
            }
            
            // Calculate number of days
            let numDays = 1;
            if (arrivalDate && departureDate) {
                const start = new Date(arrivalDate);
                const end = new Date(departureDate);
                const daysDiff = Math.round((end - start) / (1000 * 60 * 60 * 24));
                
                // For function halls, count inclusive days (both start and end)
                if (selectedRoomInfo && selectedRoomInfo.type === 'functional') {
                    numDays = Math.max(1, daysDiff + 1);
                } else {
                    // For rooms/houses, count nights (difference only)
                    numDays = Math.max(1, daysDiff);
                }
            }
            // Calculate total payment
            let totalPayment = 0;
            if (selectedRoomInfo && selectedRoomInfo.price) {
                totalPayment = numDays * parseFloat(selectedRoomInfo.price);
            }
            var detailsHtml = '';
            if (selectedRoomInfo) {
                detailsHtml += '<p><b>Room:</b> ' + selectedRoomInfo.name + ' (₱' + selectedRoomInfo.price + ')</p>';
            }
            detailsHtml +=
                '<p><b>First Name:</b> ' + firstName + '</p>' +
                '<p><b>Last Name:</b> ' + lastName + '</p>' +
                '<p><b>Email:</b> ' + email + '</p>' +
                '<p><b>Phone:</b> ' + phone + '</p>' +
                '<p><b>Country:</b> ' + country + '</p>' +
                '<p><b>Province:</b> ' + province + '</p>' +
                '<p><b>Municipality:</b> ' + municipality + '</p>' +
                '<p><b>Zip Code:</b> ' + zipCode + '</p>' +
                '<p><b>Date Range:</b> ' + dateRange + '</p>' +
                '<p><b>Total Payment:</b> ₱' + totalPayment.toLocaleString() + ' (' + numDays + ' ' + (selectedRoomInfo && selectedRoomInfo.type === 'functional' ? 'day' : 'night') + (numDays > 1 ? 's' : '') + ')</p>';
            confirmDetails.innerHTML = detailsHtml;
            
            // Confirmation modal image navigation
            var confirmImgArr = [];
            var confirmImgIndex = 0;
            function updateConfirmModalImage() {
                var imgEl = document.getElementById('bookingConfirmRoomImg');
                var prevBtn = document.getElementById('bookingConfirmPrevImg');
                var nextBtn = document.getElementById('bookingConfirmNextImg');
                if (confirmImgArr.length > 0) {
                    imgEl.src = confirmImgArr[confirmImgIndex];
                    imgEl.style.display = 'block';
                    prevBtn.style.display = confirmImgArr.length > 1 ? 'inline-block' : 'none';
                    nextBtn.style.display = confirmImgArr.length > 1 ? 'inline-block' : 'none';
                } else {
                    imgEl.style.display = 'none';
                    prevBtn.style.display = 'none';
                    nextBtn.style.display = 'none';
                }
            }
            document.getElementById('bookingConfirmPrevImg').onclick = function() {
                if (confirmImgArr.length > 1) {
                    confirmImgIndex = (confirmImgIndex - 1 + confirmImgArr.length) % confirmImgArr.length;
                    updateConfirmModalImage();
                }
            };
            document.getElementById('bookingConfirmNextImg').onclick = function() {
                if (confirmImgArr.length > 1) {
                    confirmImgIndex = (confirmImgIndex + 1) % confirmImgArr.length;
                    updateConfirmModalImage();
                }
            };
            // Set room images in confirmation modal
            var roomImagesEl = document.getElementById('bookingConfirmRoomImg');
            if (roomImagesEl) {
                confirmImgArr = [];
                confirmImgIndex = 0;
                if (selectedRoomInfo && selectedRoomInfo.img) {
                    if (window.roomImages && window.roomImages[selectedRoomInfo.uuid]) {
                        confirmImgArr = window.roomImages[selectedRoomInfo.uuid].map(function(imgObj) { return imgObj.url; });
                    } else if (typeof selectedRoomInfo.img === 'string') {
                        confirmImgArr = [selectedRoomInfo.img];
                    }
                }
                updateConfirmModalImage();
            }
            confirmModal.style.display = 'flex';
        };
    }
    if (confirmBtn) {
        confirmBtn.onclick = function() {
            confirmModal.style.display = 'none';
            var roomUuidInput = document.getElementById('booking_room_uuid');
            if (roomUuidInput) roomUuidInput.value = selectedRoomInfo ? selectedRoomInfo.uuid : roomUuidInput.value;
            var totalPaymentInput = document.getElementById('total_payment');
            // Calculate totalPayment again to ensure it's up to date
            var arrivalDate = document.getElementById('arrival_date').value;
            var departureDate = document.getElementById('departure_date').value;
            var price = selectedRoomInfo && selectedRoomInfo.price ? parseFloat(selectedRoomInfo.price) : 0;
            var numDays = 1;
            if (arrivalDate && departureDate) {
                const start = new Date(arrivalDate);
                const end = new Date(departureDate);
                const daysDiff = Math.round((end - start) / (1000 * 60 * 60 * 24));
                
                // For function halls, count inclusive days (both start and end)
                if (selectedRoomInfo && selectedRoomInfo.type === 'functional') {
                    numDays = Math.max(1, daysDiff + 1);
                } else {
                    // For rooms/houses, count nights (difference only)
                    numDays = Math.max(1, daysDiff);
                }
            }
            var totalPayment = numDays * price;
            if (totalPaymentInput) totalPaymentInput.value = totalPayment;
            var form = document.getElementById('bookingForm');
            if (form) {
                var xhr = new XMLHttpRequest();
                xhr.open(form.method, form.action, true);
                xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');
                var formData = new FormData(form);
                xhr.onload = function() {
                    if (xhr.status === 200) {
                        // Parse JSON response
                        try {
                            var data = JSON.parse(xhr.responseText);
                            if (data.success) {
                                // Show success message and thank you modal
                                showMessage(data.message || 'Booking request submitted successfully!', 'success');
                                document.getElementById('bookingModal').style.display = 'none';
                                document.getElementById('bookingThankYouModal').style.display = 'flex';
                                form.reset();
                            } else {
                                // Show error message
                                showMessage(data.error || 'Booking failed. Please try again.', 'warning');
                            }
                        } catch (e) {
                            showMessage('An error occurred while processing your booking. Please try again.', 'error');
                        }
                    } else if (xhr.status === 409) {
                        // Conflict - room already booked
                        try {
                            var data = JSON.parse(xhr.responseText);
                            showMessage(data.error || 'This room is already booked for the selected dates.', 'warning');
                        } catch (e) {
                            showMessage('This room is already booked for the selected dates.', 'warning');
                        }
                    } else {
                        showMessage('An error occurred while processing your booking. Please try again.', 'error');
                    }
                };
                xhr.onerror = function() {
                    showMessage('Network error. Please check your connection and try again.', 'error');
                };
                xhr.send(formData);
            }
        };
    }
    if (cancelBtn) {
        cancelBtn.onclick = function() {
            confirmModal.style.display = 'none';
        };
    }

    // Thank you modal logic
    var closeThankYouModalBtn = document.getElementById('closeThankYouModalBtn');
    if (closeThankYouModalBtn) {
        closeThankYouModalBtn.onclick = function() {
            var thankYouModal = document.getElementById('bookingThankYouModal');
            var bookingModal = document.getElementById('bookingModal');
            var confirmModal = document.getElementById('bookingConfirmModal');
            var imageModal = document.getElementById('imageModal');
            
            if (thankYouModal) thankYouModal.style.display = 'none';
            if (bookingModal) bookingModal.style.display = 'none';
            if (confirmModal) confirmModal.style.display = 'none';
            if (imageModal) imageModal.style.display = 'none';
            
            window.location.reload();
        };
    }

    // WebSocket for real-time special offer updates
    (function() {
        try {
            var protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            var wsUrl = protocol + '//' + window.location.host + '/ws/notifications/';
            var socket = new WebSocket(wsUrl);
            
            socket.onopen = function() {
                console.log('WebSocket connected for rooms page');
            };
            
            socket.onmessage = function(event) {
                try {
                    var payload = JSON.parse(event.data || '{}');
                    console.log('WebSocket message received:', payload);
                    
                    // Handle special offer updates
                    if (payload.type === 'special_offer_updated' && payload.rooms) {
                        console.log('Updating special offers for rooms');
                        payload.rooms.forEach(function(roomData) {
                            updateRoomOffer(roomData);
                        });
                    }
                } catch (e) {
                    console.error('Failed to parse WebSocket message:', e);
                }
            };
            
            socket.onerror = function(error) {
                console.error('WebSocket error:', error);
            };
            
            socket.onclose = function() {
                console.log('WebSocket disconnected from rooms page');
            };
            
            // Function to update room card with new offer data
            function updateRoomOffer(roomData) {
                // Find room card by UUID
                var roomCard = document.querySelector('[data-room-uuid="' + roomData.uuid + '"]');
                if (!roomCard) {
                    console.warn('Room card not found for UUID:', roomData.uuid);
                    return;
                }
                
                // Find price container
                var priceContainer = roomCard.querySelector('.price-container');
                if (!priceContainer) {
                    console.warn('Price container not found for room:', roomData.uuid);
                    return;
                }
                
                // Get room type for /Day or /Night suffix
                var bookBtn = roomCard.querySelector('.book-now-btn');
                var roomType = bookBtn ? bookBtn.getAttribute('data-room-type') : 'standard';
                var priceSuffix = roomType === 'functional' ? '/Day' : '/Night';
                
                // Format prices with commas
                var originalPrice = parseFloat(roomData.original_price).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
                var discountedPrice = parseFloat(roomData.discounted_price).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2});
                
                // Update price display based on whether there's an offer
                if (roomData.has_offer) {
                    priceContainer.innerHTML = 
                        '<span class="original-price">₱' + originalPrice + priceSuffix + '</span>' +
                        '<span class="discounted-price">₱' + discountedPrice + priceSuffix + '</span>' +
                        '<span class="offer-badge" style="display: block; background: #28a745; color: #fff; font-size: 0.75em; padding: 4px 8px; border-radius: 4px; margin-top: 4px; width: fit-content;">' + 
                        roomData.offer_name + '</span>';
                } else {
                    priceContainer.innerHTML = 
                        '<span class="discounted-price">₱' + discountedPrice + priceSuffix + '</span>';
                }
                
                console.log('Updated room offer for:', roomData.uuid);
            }
            
        } catch (e) {
            console.warn('Real-time special offer updates not available:', e);
        }
    })();
});