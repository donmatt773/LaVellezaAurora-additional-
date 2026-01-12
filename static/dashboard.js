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
    const closeBtn = document.getElementById('closeMessageModalBtn');
    if (closeBtn) {
        closeBtn.addEventListener('click', function() {
            document.getElementById('customMessageModal').style.display = 'none';
        });
    }
    
    // Close on outside click
    const messageModal = document.getElementById('customMessageModal');
    if (messageModal) {
        messageModal.addEventListener('click', function(e) {
            if (e.target === this) {
                this.style.display = 'none';
            }
        });
    }

    // Initialize drag and drop for multiple images
    const editImagePreviewContainer = document.getElementById('edit-image-preview-container');

    // Setup image upload for Add Room form
    setupImageUpload('image-drop-area', 'room-image', 'image-preview', 'image-drop-text');
    // Setup image upload for Edit Room form
    setupImageUpload('edit-image-drop-area', 'edit-room-images', 'edit-image-preview-container', 'edit-image-drop-text');
    // Setup image upload for Add Function Hall form
    setupImageUpload('functionhall-image-drop-area', 'functionhall-image', 'functionhall-image-preview', 'functionhall-image-drop-text');
    // Initialize active tab based on URL hash or default to first tab
    function initializeActiveTab() {
        // Hide all tab content first
        document.querySelectorAll('.tab-content').forEach(tab => {
            tab.classList.remove('active');
            tab.style.display = 'none';
        });
        
        // Show management tab and initialize users tab by default
        const managementTab = document.getElementById('management');
        if (managementTab) {
            managementTab.classList.add('active');
            managementTab.style.display = 'block';
        }
        
        // Initialize the Sales Report (users) tab by default
        initializeMetricTab('users');
        
        // Check for specific hash after setting default
        const hash = window.location.hash.replace('#', '');
        if (hash) {
            const tabContent = document.getElementById(hash);
            if (tabContent) {
                if (tabContent.id === 'login-report' || tabContent.id === 'user-management') {
                    // Hide management tab and show the target tab
                    managementTab.classList.remove('active');
                    managementTab.style.display = 'none';
                    tabContent.classList.add('active');
                    tabContent.style.display = 'block';
                } else if (tabContent.classList.contains('metric-tab-content')) {
                    const metric = hash.replace('-tab', '');
                    initializeMetricTab(metric);
                }
            }
        }
    }

    function initializeMetricTab(metric) {
        document.querySelectorAll('.metric-tab-content').forEach(tab => tab.style.display = 'none');
        document.getElementById(metric + '-tab').style.display = 'block';
        document.querySelectorAll('.metric-card').forEach(card => card.classList.remove('active-metric'));
        const metricBtn = document.querySelector(`.metric-card .metric-view-btn[onclick*="${metric}"]`);
        if (metricBtn) {
            metricBtn.closest('.metric-card').classList.add('active-metric');
        }
    }
    function openTab(event, tabId) {
        event.preventDefault();
        
        // Hide all tabs
        const tabs = document.querySelectorAll('.tab-content');
        tabs.forEach(tab => {
            tab.classList.remove('active');
            tab.style.display = 'none';
        });
        
        // Show target tab
        const targetTab = document.getElementById(tabId);
        if (targetTab) {
            targetTab.style.display = 'block';
            // Force reflow for animation
            void targetTab.offsetWidth;
            targetTab.classList.add('active');
            
            window.location.hash = tabId;
            
            // Reset metric tabs when switching main tabs
            if (tabId === 'management') {
                const activeMetricTab = document.querySelector('.metric-tab-content[style*="block"]');
                if (!activeMetricTab) {
                    initializeMetricTab('users');
                }
            }
            
            // Initialize calendar when View Schedule tab opens
            if (tabId === 'view-schedule') {
                initializeCalendar();
            }
        }
    }
    
    function openMetricTab(event, metric) {
        event.preventDefault();
        const metricCard = event.target.closest('.metric-card');
        if (metricCard) {
            // Update metric cards
            document.querySelectorAll('.metric-card').forEach(card => {
                card.classList.remove('active-metric');
            });
            
            metricCard.classList.add('active-metric');
            
            // Hide all metric tabs
            document.querySelectorAll('.metric-tab-content').forEach(tab => {
                tab.style.display = 'none';
            });
            
            // Show target metric tab
            const targetTab = document.getElementById(metric + '-tab');
            if (targetTab) {
                targetTab.style.display = 'block';
                window.location.hash = metric + '-tab';
            }
        }
    }
    function showAmenitiesForm(roomId) {
        document.getElementById('amenities-form-' + roomId).style.display = 'block';
        document.getElementById('amenities-display-' + roomId).style.display = 'none';
    }
    function hideAmenitiesForm(roomId) {
        document.getElementById('amenities-form-' + roomId).style.display = 'none';
        document.getElementById('amenities-display-' + roomId).style.display = 'inline';
    }
    function openEditModal(roomId, roomName, price, capacity, amenities, status, description, images) {
        const editForm = document.getElementById('editRoomForm');
        if (!editForm) return;

        const formElements = {
            'edit-room-id': roomId,
            'edit-room-name': roomName,
            'edit-room-price': price,
            'edit-room-capacity': capacity,
            'edit-room-status': status,
            'edit-room-description': description
        };

        // Safely set form values
        Object.entries(formElements).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) element.value = value;
        });

        // NEW: Handle amenities checkboxes
        const editCheckboxGroup = document.getElementById('edit-amenities-checkbox-group');
        if (editCheckboxGroup && amenities) {
            // Clear all checkboxes first
            editCheckboxGroup.querySelectorAll('input[type=checkbox]').forEach(cb => cb.checked = false);
            
            // Parse amenities and check corresponding boxes
            const amenitiesList = amenities.split(',').map(a => a.trim().toLowerCase());
            editCheckboxGroup.querySelectorAll('input[type=checkbox]').forEach(cb => {
                if (amenitiesList.includes(cb.value.toLowerCase())) {
                    cb.checked = true;
                }
            });
        }

        editForm.action = '/update_room/' + roomId + '/';

        // Render existing images as previews
        const previewContainer = document.getElementById('edit-image-preview-container');
        if (previewContainer) {
            // Remove all existing previews
            previewContainer.innerHTML = '';
            if (Array.isArray(images)) {
                images.forEach(function(imgObj) {
                    const imgWrapper = document.createElement('div');
                    imgWrapper.className = 'image-preview-wrapper';
                    imgWrapper.setAttribute('data-existing', '1');
                    
                    const img = document.createElement('img');
                    img.src = imgObj.url;
                    img.className = 'image-preview';
                    img.style.cursor = 'pointer';
                    
                    const removeBtn = document.createElement('button');
                    removeBtn.textContent = '×';
                    removeBtn.className = 'remove-image';
                    removeBtn.type = 'button'; // Prevent form submission
                    removeBtn.onclick = function(e) {
                        e.preventDefault();
                        e.stopPropagation();
                        removeExistingImage(imgObj.id, removeBtn);
                    };
                    
                    imgWrapper.appendChild(img);
                    imgWrapper.appendChild(removeBtn);
                    previewContainer.appendChild(imgWrapper);
                });
            }
        }

        const modal = document.getElementById('editRoomModal');
        if (modal) modal.style.display = 'flex';
    }
    function closeEditModal() {
        document.getElementById('editRoomModal').style.display = 'none';
    }
    
    // Function to remove existing images from the edit modal
    window.removeExistingImage = function(imageId, removeBtn) {
        console.log('removeExistingImage called with imageId:', imageId);
        
        // Get the hidden input that stores IDs of images to remove
        const removeIdsInput = document.getElementById('remove-image-ids');
        if (removeIdsInput) {
            // Add this image ID to the comma-separated list
            let currentIds = removeIdsInput.value ? removeIdsInput.value.split(',') : [];
            if (!currentIds.includes(imageId.toString())) {
                currentIds.push(imageId);
                removeIdsInput.value = currentIds.join(',');
                console.log('Updated remove-image-ids:', removeIdsInput.value);
            }
        } else {
            console.error('remove-image-ids input not found');
        }
        
        // Remove the image preview wrapper from the DOM
        const imgWrapper = removeBtn.closest('.image-preview-wrapper');
        if (imgWrapper) {
            imgWrapper.remove();
            console.log('Image wrapper removed');
        } else {
            console.error('Image wrapper not found');
        }
        
        // Show drop text if no images left
        const previewContainer = document.getElementById('edit-image-preview-container');
        const dropText = document.getElementById('edit-image-drop-text');
        if (previewContainer && dropText && previewContainer.children.length === 0) {
            dropText.style.display = 'block';
            console.log('Drop text shown');
        }
    };
    
    function openDeleteModal(roomId, roomName) {
        document.getElementById('delete-room-name').textContent = roomName;
        window.currentDeleteRoomId = roomId; // Store for AJAX submission
        document.getElementById('deleteRoomModal').style.display = 'flex';
    }
    function closeDeleteModal() {
        document.getElementById('deleteRoomModal').style.display = 'none';
    }
    function openEditImageModal() {
        // Set the preview in the modal to match the edit modal preview
        var mainPreview = document.getElementById('edit-image-preview');
        var modalPreview = document.getElementById('edit-modal-image-preview');
        if (mainPreview && modalPreview) {
            if (mainPreview.src && mainPreview.style.display !== 'none') {
                modalPreview.src = mainPreview.src;
                modalPreview.style.display = 'block';
            } else {
                modalPreview.style.display = 'none';
            }
        }
        document.getElementById('editRoomImageModal').style.display = 'flex';
    }
    function closeEditImageModal() {
        document.getElementById('editRoomImageModal').style.display = 'none';
    }
    // Wrapper function that accepts room ID and looks up images
    function showRoomDescriptionModalWithId(event, roomId, roomName, roomDescription, amenities) {
        if (event) event.preventDefault();
        
        // Look up images from window.roomImages using the room ID
        var images = [];
        
        console.log('=== DEBUG: Room Modal ===');
        console.log('Room ID:', roomId);
        console.log('window.roomImages:', window.roomImages);
        
        if (window.roomImages && window.roomImages[roomId]) {
            images = window.roomImages[roomId];
            console.log('Found images for room:', images);
        } else {
            console.warn('No images found for room ID:', roomId);
            console.log('Available room IDs in window.roomImages:', Object.keys(window.roomImages || {}));
        }
        
        // Call the main function with the images
        showRoomDescriptionModal(event, roomName, roomDescription, images, amenities, roomId);
    }

    function showRoomDescriptionModal(event, roomName, roomDescription, images, amenities, roomId) {
        if (event) event.preventDefault();
        
        console.log('=== showRoomDescriptionModal ===');
        console.log('Images received:', images);
        console.log('Images length:', images ? images.length : 'null/undefined');
        console.log('Images is array?', Array.isArray(images));
        
        // Ensure images is an array
        if (!Array.isArray(images)) {
            console.warn('Images is not an array, converting...');
            images = [];
        }
        
        document.getElementById('desc-room-name').textContent = roomName;
        document.getElementById('desc-room-description').textContent = roomDescription;
        
        // Display room images
        var imagesContainer = document.getElementById('desc-room-images');
        imagesContainer.innerHTML = '';
        
        console.log('About to render images, count:', images.length);
        
        if (images.length > 0) {
            images.forEach(function(imgObj, index) {
                console.log('Rendering image', index, ':', imgObj);
                
                var imgWrapper = document.createElement('div');
                imgWrapper.className = 'image-preview-wrapper';
                imgWrapper.style.cursor = 'pointer';
                imgWrapper.style.flex = '0 0 120px';
                imgWrapper.style.height = '90px';
                
                var img = document.createElement('img');
                var imgUrl = (typeof imgObj === 'string') ? imgObj : (imgObj.url || '');
                
                console.log('Image URL:', imgUrl);
                
                img.src = imgUrl;
                img.className = 'image-preview';
                img.style.width = '100%';
                img.style.height = '100%';
                img.style.objectFit = 'cover';
                img.style.borderRadius = '8px';
                
                img.onerror = function() {
                    console.error('Failed to load image:', img.src);
                    imgWrapper.innerHTML = '<p style="color:#999; padding:10px;">Image failed to load</p>';
                };
                
                img.onload = function() {
                    console.log('Image loaded successfully:', img.src);
                };
                
                imgWrapper.appendChild(img);
                imagesContainer.appendChild(imgWrapper);
                
                imgWrapper.onclick = function() {
                    var allImages = images.map(function(i) { 
                        return (typeof i === 'string') ? i : (i.url || ''); 
                    });
                    var clickedIndex = images.indexOf(imgObj);
                    openImageModal(allImages, clickedIndex);
                };
            });
            console.log('Successfully rendered', images.length, 'images');
        } else {
            console.warn('No images to display');
            imagesContainer.innerHTML = '<p style="color:#999; font-style:italic; padding:20px; text-align:center;">No images available</p>';
        }
        
        // Amenities display
        var amenitiesContainer = document.getElementById('desc-room-amenities');
        if (amenitiesContainer) {
            if (amenities && amenities.length > 0) {
                if (Array.isArray(amenities)) {
                    amenitiesContainer.innerHTML = '<strong>Amenities:</strong> ' + amenities.map(a => `<span class=\"badge badge-info\" style=\"margin-right:5px;\">${getAmenityIcon(a)} ${a.trim()}</span>`).join(' ');
                } else {
                    amenitiesContainer.innerHTML = '<strong>Amenities:</strong> ' + getAmenityIcon(amenities) + ' ' + amenities;
                }
            } else {
                amenitiesContainer.innerHTML = '<strong>Amenities:</strong> None';
            }
        }
        
        // Calendar logic - Now we have the room ID directly!
        var calendarDiv = document.getElementById('desc-room-booking-calendar');
        calendarDiv.innerHTML = '<div id="roomBookingCalendarDisplay"></div>';
        
        console.log('Using room ID for calendar:', roomId);
        
        if (roomId) {
            // Fetch accepted bookings for this room
            fetch('/api/room-bookings/?room_uuid=' + encodeURIComponent(roomId))
                .then(response => response.json())
                .then(data => {
                    var bookedRanges = [];
                    if (Array.isArray(data.bookings)) {
                        data.bookings.forEach(function(b) {
                            bookedRanges.push({
                                from: b.arrival_date,
                                to: b.departure_date
                            });
                        });
                    }
                    if (typeof flatpickr !== 'undefined') {
                        flatpickr('#roomBookingCalendarDisplay', {
                            mode: 'range',
                            inline: true,
                            minDate: 'today',
                            disable: bookedRanges,
                            locale: {
                                firstDayOfWeek: 1
                            },
                            showMonths: 1,
                            clickOpens: false,
                            allowInput: false,
                        });
                    }
                })
                .catch(err => {
                    console.error('Failed to fetch bookings:', err);
                    calendarDiv.innerHTML = '<p style="color:#dc3545; padding:12px;">Unable to load booking calendar</p>';
                });
        } else {
            console.warn('No room ID provided');
            calendarDiv.innerHTML = '<p style="color:#999; padding:12px;">Booking calendar unavailable</p>';
        }
        
        document.getElementById('roomDescriptionModal').style.display = 'flex';
    }
    function closeRoomDescriptionModal() {
        document.getElementById('roomDescriptionModal').style.display = 'none';
    }
    window.showRoomDescriptionModal = showRoomDescriptionModal;
    window.closeRoomDescriptionModal = closeRoomDescriptionModal;

    // Expose functions globally for inline onclick handlers
    window.openTab = openTab;
    window.openMetricTab = openMetricTab;
    window.showAmenitiesForm = showAmenitiesForm;
    window.hideAmenitiesForm = hideAmenitiesForm;
    window.openEditModal = openEditModal;
    window.closeEditModal = closeEditModal;
    window.openDeleteModal = openDeleteModal;
    window.closeDeleteModal = closeDeleteModal;
    window.showRoomDescriptionModal = showRoomDescriptionModal;
    window.showRoomDescriptionModalWithId = showRoomDescriptionModalWithId;
    window.closeRoomDescriptionModal = closeRoomDescriptionModal;
    window.openEditImageModal = openEditImageModal;
    window.closeEditImageModal = closeEditImageModal;

    // Initialization logic
    var params = new URLSearchParams(window.location.search);
    var tabParam = params.get('tab');
    if (tabParam) {
        window.location.hash = tabParam;
    }
    // Initialize active tab
    initializeActiveTab();
    var addRoomForm = document.getElementById('addRoomForm');
    if (addRoomForm) {
        addRoomForm.addEventListener('submit', function(e) {
            var imageInput = document.getElementById('room-image');
            if (!imageInput || imageInput.disabled) {
                showMessage('Image input is missing or disabled. Images will not be uploaded.', 'warning');
            }
            this.action = this.action.split('?')[0] + '?tab=sessions-tab';
        });
    }
    var editRoomForm = document.getElementById('editRoomForm');
    if (editRoomForm) {
        editRoomForm.addEventListener('submit', function(e) {
            e.preventDefault(); // Always prevent default to use AJAX
            
            // Collect checked amenities from edit modal
            var editCheckboxGroup = document.getElementById('edit-amenities-checkbox-group');
            var editAmenitiesInput = document.getElementById('edit-room-amenities');
            
            if (editCheckboxGroup && editAmenitiesInput) {
                var checked = Array.from(editCheckboxGroup.querySelectorAll('input[type=checkbox]:checked'));
                editAmenitiesInput.value = checked.map(cb => cb.value).join(', ');
                
                if (!editAmenitiesInput.value) {
                    showMessage('Please select at least one amenity.', 'warning');
                    return false;
                }
            }
            
            // Submit via AJAX
            var formData = new FormData(this);
            var roomId = document.getElementById('edit-room-id').value;
            
            fetch(`/update_room/${roomId}/`, {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showMessage('Room updated successfully!', 'success');
                    closeEditModal();
                    // Refresh page to show updated room
                    setTimeout(() => window.location.reload(), 1500);
                } else {
                    showMessage(data.error || 'Failed to update room', 'error');
                }
            })
            .catch(error => {
                showMessage('Error: ' + error.message, 'error');
            });
        });
    }
    var deleteRoomForm = document.getElementById('deleteRoomForm');
    if (deleteRoomForm) {
        deleteRoomForm.addEventListener('submit', function(e) {
            e.preventDefault(); // Always prevent default to use AJAX
            
            // Get room ID from hidden input or data attribute
            var roomId = window.currentDeleteRoomId;
            if (!roomId) {
                showMessage('Room ID not found', 'error');
                return;
            }
            
            // Submit via AJAX
            fetch(`/delete_room/${roomId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
                }
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                if (data.success) {
                    showMessage('Room deleted successfully!', 'success');
                    closeDeleteModal();
                    // Refresh page to show updated room list
                    setTimeout(() => window.location.reload(), 1500);
                } else {
                    showMessage(data.error || 'Failed to delete room', 'error');
                }
            })
            .catch(error => {
                showMessage('Error: ' + error.message, 'error');
            });
        });
    }

    // Enhanced Image Upload Handler
    function setupImageUpload(dropAreaId, inputId, previewId, dropTextId) {
        const dropArea = document.getElementById(dropAreaId);
        const input = document.getElementById(inputId);
        const previewContainer = document.getElementById(previewId);
        const dropText = document.getElementById(dropTextId);
        if (!dropArea || !input || !previewContainer || !dropText) return;

        let fileDialogOpen = false;

        // Handler for user click
        function previewClickHandler(e) {
            e.stopPropagation();
            if (e.detail === 0) return;
            if (fileDialogOpen) return; // Prevent double open
            if (!e.target.classList.contains('remove-image')) {
                fileDialogOpen = true;
                input.click();
            }
        }

        // Reset guard when file dialog closes
        input.addEventListener('change', function() {
            setTimeout(() => { fileDialogOpen = false; }, 500);
        });

        // Add the event listener
        previewContainer.addEventListener('mousedown', previewClickHandler);

        // Remove the event listener on form submit, restore after
        if (dropArea && dropArea.form) {
            dropArea.form.addEventListener('submit', function() {
                previewContainer.removeEventListener('mousedown', previewClickHandler);
                setTimeout(() => {
                    previewContainer.addEventListener('mousedown', previewClickHandler);
                }, 1000);
            });
        }

        function handleFiles(files) {
            Array.from(files).forEach(file => {
                if (!file.type.startsWith('image/')) {
                    showMessage('Please upload image files only', 'warning');
                    return;
                }

                const reader = new FileReader();
                reader.onload = (e) => {
                    const imgWrapper = document.createElement('div');
                    imgWrapper.className = 'image-preview-wrapper';
                    
                    const img = document.createElement('img');
                    img.src = e.target.result;
                    img.className = 'image-preview';
                    img.style.cursor = 'pointer';
                    
                    const removeBtn = document.createElement('button');
                    removeBtn.textContent = '×';
                    removeBtn.className = 'remove-image';
                    removeBtn.onclick = (e) => {
                        e.stopPropagation();
                        imgWrapper.remove();
                        if (previewContainer.children.length === 0) {
                            dropText.style.display = 'block';
                        }
                    };
    
                    imgWrapper.appendChild(img);
                    imgWrapper.appendChild(removeBtn);
                    previewContainer.appendChild(imgWrapper);
                    dropText.style.display = 'none';
                };
                reader.onerror = () => {
                    showMessage('Error reading file: ' + file.name, 'error');
                };
                reader.readAsDataURL(file);
            });
        }
    
        dropArea.addEventListener('click', () => input.click());
    
        dropArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            dropArea.classList.add('dragover');
        });
    
        dropArea.addEventListener('dragleave', (e) => {
            e.preventDefault();
            dropArea.classList.remove('dragover');
        });
    
        dropArea.addEventListener('drop', (e) => {
            e.preventDefault();
            dropArea.classList.remove('dragover');
            const files = e.dataTransfer.files;
            if (files.length > 0) {
                handleFiles(files);
            }
        });
    
        input.addEventListener('change', () => {
            // Remove previews of new images before adding new ones
            Array.from(previewContainer.querySelectorAll('.image-preview-wrapper:not([data-existing])')).forEach(el => el.remove());
            if (input.files.length > 0) handleFiles(input.files);
        });
    }

    // Safely parse room images JSON only if the element exists
    var roomImagesScript = document.getElementById('room-images-data');
    if (roomImagesScript) {
        try {
            window.roomImages = JSON.parse(roomImagesScript.textContent);
        } catch (e) {
            window.roomImages = {};
            console.error('Failed to parse room images JSON:', e);
        }
    } else {
        window.roomImages = {};
    }

    // Amenity icon mapping (replicates Django filter)
    function getAmenityIcon(amenity) {
        const icons = {
            'wifi': '📶',
            'wi-fi': '📶',
            'internet': '📶',
            'tv': '📺',
            'television': '📺',
            'aircon': '❄️',
            'air conditioning': '❄️',
            'parking': '🚗',
            'pool': '🏊',
            'swimming pool': '🏊',
            'breakfast': '🍳',
            'restaurant': '🍽️',
            'bar': '🍸',
            'spa': '💆',
            'gym': '🏋️',
            'fitness': '🏋️',
            'pet': '🐾',
            'pet friendly': '🐾',
            'room service': '🛎️',
            'console': '🎮',
            'towel': '🧺',
            'shampoo': '🧴',
            'speaker': '🔊',
            'coffee': '☕',
            'soap': '🧼',
        };
        let key = amenity.trim().toLowerCase();
        for (let k in icons) {
            if (key.includes(k)) return icons[k];
        }
        return '🏨';
    }

    // Function to create a booking row dynamically
    function createBookingRow(booking) {
        var row = document.createElement('tr');
        row.setAttribute('data-booking-id', booking.uuid);
        row.setAttribute('data-guest-name', booking.guest_name);
        row.setAttribute('data-room-name', booking.room_name);
        row.setAttribute('data-arrival', booking.arrival_date);
        row.setAttribute('data-departure', booking.departure_date);
        row.setAttribute('data-room-price', booking.room_price);
        row.setAttribute('data-total-payment', booking.total_payment);
        row.setAttribute('data-original-price', booking.original_price || booking.total_payment);
        row.setAttribute('data-discount-amount', booking.discount_amount || '');
        row.setAttribute('data-offer-name', booking.special_offer_name || '');
        
        // Guest Name column with click handler
        var guestCell = document.createElement('td');
        var guestLink = document.createElement('a');
        guestLink.className = 'room-link';
        guestLink.style.cursor = 'pointer';
        guestLink.textContent = booking.guest_name;
        guestLink.onclick = function(e) {
            showGuestInfoModal(e, booking.guest_first_name, booking.guest_last_name, 
                booking.guest_email, booking.guest_phone, booking.guest_country, 
                booking.guest_province, booking.guest_municipality, booking.guest_zip_code);
        };
        guestCell.appendChild(guestLink);
        row.appendChild(guestCell);
        
        // Room Name column with click handler
        var roomCell = document.createElement('td');
        var roomLink = document.createElement('a');
        roomLink.className = 'room-link';
        roomLink.style.cursor = 'pointer';
        roomLink.textContent = booking.room_name;
        roomLink.onclick = function(e) {
            var roomImages = window.roomImages && window.roomImages[booking.room_uuid] ? window.roomImages[booking.room_uuid] : [];
            showRoomInfoModal(e, booking.room_name, booking.room_description, booking.room_price, 
                roomImages, booking.nights, booking.room_type, 
                booking.special_offer_name || '', booking.discount_amount || '0', booking.original_price || '0');
        };
        roomCell.appendChild(roomLink);
        row.appendChild(roomCell);
        
        // Check-in
        var arrivalCell = document.createElement('td');
        arrivalCell.textContent = booking.arrival_date;
        row.appendChild(arrivalCell);
        
        // Check-out
        var departureCell = document.createElement('td');
        departureCell.textContent = booking.departure_date;
        row.appendChild(departureCell);
        
        // Action buttons
        var actionCell = document.createElement('td');
        var acceptBtn = document.createElement('button');
        acceptBtn.className = 'form-btn accept-booking-btn';
        acceptBtn.textContent = 'Accept';
        var denyBtn = document.createElement('button');
        denyBtn.className = 'form-btn deny-booking-btn';
        denyBtn.textContent = 'Deny';
        actionCell.appendChild(acceptBtn);
        actionCell.appendChild(document.createTextNode(' '));
        actionCell.appendChild(denyBtn);
        row.appendChild(actionCell);
        
        // Status
        var statusCell = document.createElement('td');
        statusCell.textContent = booking.status_display;
        row.appendChild(statusCell);
        
        // Date Requested
        var dateCell = document.createElement('td');
        dateCell.textContent = booking.date_created;
        row.appendChild(dateCell);
        
        // Total Price
        var priceCell = document.createElement('td');
        if (booking.special_offer_name) {
            var strikethrough = document.createElement('span');
            strikethrough.style.textDecoration = 'line-through';
            strikethrough.style.color = '#999';
            strikethrough.style.fontSize = '0.9em';
            strikethrough.textContent = '₱' + parseFloat(booking.original_price).toLocaleString();
            priceCell.appendChild(strikethrough);
            priceCell.appendChild(document.createElement('br'));
            var finalPrice = document.createElement('strong');
            finalPrice.style.color = '#28a745';
            finalPrice.textContent = '₱' + parseFloat(booking.total_payment).toLocaleString();
            priceCell.appendChild(finalPrice);
        } else {
            priceCell.textContent = '₱' + parseFloat(booking.total_payment).toLocaleString();
        }
        row.appendChild(priceCell);
        
        // Special Offer
        var offerCell = document.createElement('td');
        if (booking.special_offer_name) {
            var badge = document.createElement('span');
            badge.className = 'status-badge status-active';
            badge.style.background = '#28a745';
            badge.textContent = booking.special_offer_name;
            offerCell.appendChild(badge);
            offerCell.appendChild(document.createElement('br'));
            var discount = document.createElement('small');
            discount.style.color = '#666';
            discount.textContent = '-₱' + parseFloat(booking.discount_amount).toLocaleString();
            offerCell.appendChild(discount);
        } else {
            var none = document.createElement('span');
            none.style.color = '#999';
            none.textContent = 'None';
            offerCell.appendChild(none);
        }
        row.appendChild(offerCell);
        
        return row;
    }
    
    // --- Realtime booking counts & notifications (WebSocket) ---
    (function initRealtimeBookingUpdates() {
        var bookingCountsEl = document.getElementById('bookingCounts');
        var notificationBadge = document.getElementById('notificationBadge');
        var previousNotificationCount = 0;

        // Initialize previous count from badge
        if (notificationBadge && notificationBadge.textContent) {
            previousNotificationCount = parseInt(notificationBadge.textContent, 10) || 0;
        }

        // Function to play notification sound (browser-generated beep)
        function playNotificationSound() {
            try {
                var audioContext = new (window.AudioContext || window.webkitAudioContext)();
                var oscillator = audioContext.createOscillator();
                var gainNode = audioContext.createGain();

                oscillator.connect(gainNode);
                gainNode.connect(audioContext.destination);

                // Configure sound: frequency and type
                oscillator.frequency.value = 800; // 800 Hz tone
                oscillator.type = 'sine'; // sine wave for pleasant sound

                // Volume control
                gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
                gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);

                // Play for 0.5 seconds
                oscillator.start(audioContext.currentTime);
                oscillator.stop(audioContext.currentTime + 0.5);
            } catch (e) {
                console.warn('Could not play notification sound:', e);
            }
        }

        function setBookingCounts(pending, accepted, completed) {
            if (!bookingCountsEl) return;
            bookingCountsEl.textContent = [pending, accepted, completed].join('/');
        }

        function setNotificationBadge(n) {
            if (!notificationBadge) {
                console.error('Notification badge element not found!');
                return;
            }
            var newCount = parseInt(n, 10) || 0;
            
            console.log('Setting badge from', previousNotificationCount, 'to', newCount);
            
            // Play sound if count increased
            if (newCount > previousNotificationCount) {
                playNotificationSound();
            }
            
            previousNotificationCount = newCount;
            notificationBadge.textContent = newCount;
            notificationBadge.style.display = (newCount > 0) ? 'inline-block' : 'none';
        }

        function updateNotificationModal(bookings) {
            var notificationList = document.getElementById('notificationList');
            if (!notificationList) return;
            
            if (!bookings || bookings.length === 0) {
                notificationList.innerHTML = '<p>No new booking requests.</p>';
                return;
            }
            
            var html = '<ul style="list-style:none;padding:0;">';
            bookings.forEach(function(booking) {
                html += '<li style="margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid #eee;">';
                html += '<strong>' + booking.guest_name + '</strong> requested <strong>' + booking.room_name + '</strong><br>';
                html += '<span style="font-size:0.95em;color:#888;">' + booking.date_created + '</span>';
                html += '</li>';
            });
            html += '</ul>';
            
            notificationList.innerHTML = html;
        }

        // Open websocket
        try {
            var wsProto = window.location.protocol === 'https:' ? 'wss' : 'ws';
            var wsUrl = wsProto + '://' + window.location.host + '/ws/notifications/';
            var socket = new WebSocket(wsUrl);

            socket.onopen = function() { console.log('Notifications WS connected'); };
            socket.onclose = function() { console.log('Notifications WS closed'); };
            socket.onerror = function(err) { console.error('Notifications WS error', err); };

            socket.onmessage = function(event) {
                try {
                    var payload = JSON.parse(event.data || '{}');
                    console.log('WebSocket message received:', payload);
                    
                    // if server sends new_requests array (regular bookings)
                    if (payload.new_requests && Array.isArray(payload.new_requests)) {
                        console.log('Updating badge with regular bookings count:', payload.new_requests.length);
                        
                        // Update notification modal list
                        updateNotificationModal(payload.new_requests);
                        
                        // Add new bookings to pending table in real-time
                        var table = document.getElementById('bookingRequestsTable');
                        if (table) {
                            var tbody = table.querySelector('tbody');
                            if (tbody) {
                                // Remove "No booking requests found" row if exists
                                var emptyRow = tbody.querySelector('td[colspan]');
                                if (emptyRow) {
                                    emptyRow.parentElement.remove();
                                }
                                
                                // Append new bookings at the bottom (FIFO - oldest first)
                                payload.new_requests.forEach(function(booking) {
                                    // Check if booking already exists
                                    var existingRow = tbody.querySelector('tr[data-booking-id="' + booking.uuid + '"]');
                                    if (!existingRow) {
                                        var newRow = createBookingRow(booking);
                                        tbody.appendChild(newRow);
                                    }
                                });
                            }
                        }
                    }

                    // Handle new package booking notifications
                    if (payload.new_package_requests && Array.isArray(payload.new_package_requests)) {
                        console.log('Received new package booking requests:', payload.new_package_requests);
                        
                        // Update notification modal with package bookings
                        updatePackageNotificationModal(payload.new_package_requests);
                        
                        // Add new package bookings to pending table (same table as regular bookings)
                        var table = document.getElementById('bookingRequestsTable');
                        if (table) {
                            var tbody = table.querySelector('tbody');
                            if (tbody) {
                                // Remove "No booking requests found" row if exists
                                var emptyRow = tbody.querySelector('td[colspan]');
                                if (emptyRow) {
                                    emptyRow.parentElement.remove();
                                }
                                
                                // Append new package bookings
                                payload.new_package_requests.forEach(function(packageBooking) {
                                    var existingRow = tbody.querySelector('tr[data-package-booking-id="' + packageBooking.uuid + '"]');
                                    if (!existingRow) {
                                        var newRow = createPackageBookingRow(packageBooking);
                                        tbody.appendChild(newRow);
                                    }
                                });
                            }
                        }
                    }

                    // Update counts and notification badge (both regular and package bookings)
                    if (payload.counts) {
                        var c = payload.counts;
                        setBookingCounts(c.pending || 0, c.accepted || 0, c.completed || 0);
                        
                        // Update notification badge with total pending count
                        setNotificationBadge(c.pending || 0);
                    }
                    
                    // if server sends booking restored notification
                    if (payload.type === 'booking_restored') {
                        // Reload the accepted bookings tab if currently viewing Booking Management
                        var currentTab = document.querySelector('.tab-btn.active');
                        if (currentTab && currentTab.id === 'bookingManagementTabBtn') {
                            // Check if on accepted bookings sub-tab
                            var acceptedSubTab = document.getElementById('acceptedBookingTabBtn');
                            if (acceptedSubTab && acceptedSubTab.classList.contains('active')) {
                                // Reload accepted bookings to show the restored booking
                                location.reload();
                            }
                        }
                    }
                    
                    // if server sends booking no-show notification
                    if (payload.type === 'booking_no_show') {
                        // Reload the accepted bookings tab if currently viewing Booking Management
                        var currentTab = document.querySelector('.tab-btn.active');
                        if (currentTab && currentTab.id === 'bookingManagementTabBtn') {
                            // Check if on accepted bookings sub-tab
                            var acceptedSubTab = document.getElementById('acceptedBookingTabBtn');
                            if (acceptedSubTab && acceptedSubTab.classList.contains('active')) {
                                // Reload accepted bookings to remove the no-show booking
                                location.reload();
                            }
                        }
                    }
                    
                    // if server sends booking extension update
                    if (payload.type === 'booking_extended' && payload.booking) {
                        var bookingData = payload.booking;
                        var acceptedTable = document.querySelector('table tbody');
                        if (acceptedTable) {
                            // Find the row with matching booking uuid
                            var row = acceptedTable.querySelector('tr[data-booking-id="' + bookingData.uuid + '"]');
                            if (row) {
                                // Update departure date (column 4)
                                var departureDateCell = row.cells[3];
                                if (departureDateCell) {
                                    departureDateCell.textContent = bookingData.departure_date;
                                }
                                
                                // Update total payment (column 5)
                                var totalPaymentCell = row.cells[4];
                                if (totalPaymentCell) {
                                    totalPaymentCell.innerHTML = '₱' + parseFloat(bookingData.total_payment).toFixed(2);
                                }
                                
                                // Update amount paid (column 6)
                                var amountPaidCell = row.cells[5];
                                if (amountPaidCell) {
                                    amountPaidCell.textContent = '₱' + parseFloat(bookingData.amount_paid).toFixed(2);
                                }
                                
                                // Update due payment (column 7)
                                var duePaymentCell = row.cells[6];
                                if (duePaymentCell) {
                                    duePaymentCell.textContent = '₱' + parseFloat(bookingData.due_payment).toFixed(2);
                                }
                                
                                console.log('Updated accepted booking row for:', bookingData.uuid);
                            }
                        }
                    }
                } catch (e) {
                    console.error('Failed to parse WS message', e);
                }
            };
        } catch (e) {
            console.warn('Realtime booking updates not available:', e);
        }

        // Expose small API in case other client scripts want to update UI directly
        window.setBookingCounts = setBookingCounts;
        window.setNotificationBadge = setNotificationBadge;
    })();
    
    // ========== CALENDAR VIEW FUNCTIONS ==========
    let calendarState = {
        currentDate: new Date(),
        view: 'month', // 'month' or 'week'
        allBookings: [],
        filteredBookings: []
    };
    
    // Initialize calendar when View Schedule tab is opened
    window.addEventListener('hashchange', function() {
        if (window.location.hash === '#view-schedule') {
            initializeCalendar();
        }
    });
    
    function initializeCalendar() {
        console.log('Initializing calendar...');
        fetchAllBookings().then(() => {
            console.log('Bookings loaded:', calendarState.allBookings.length);
            renderCalendar();
        }).catch(err => {
            console.error('Calendar initialization failed:', err);
            // Render empty calendar
            renderCalendar();
        });
    }
    
    async function fetchAllBookings() {
        try {
            console.log('Fetching bookings from API...');
            const response = await fetch('/api/all-bookings/');
            if (!response.ok) {
                console.warn('API response not OK, using fallback');
                calendarState.allBookings = collectBookingsFromDOM();
            } else {
                const data = await response.json();
                calendarState.allBookings = data.bookings || [];
                console.log('Fetched bookings:', calendarState.allBookings);
            }
            calendarState.filteredBookings = [...calendarState.allBookings];
        } catch (error) {
            console.error('Failed to fetch bookings:', error);
            calendarState.allBookings = collectBookingsFromDOM();
            calendarState.filteredBookings = [...calendarState.allBookings];
        }
    }
    
    function collectBookingsFromDOM() {
        // Fallback: collect bookings from tables in dashboard
        const bookings = [];
        document.querySelectorAll('[data-booking-id]').forEach(row => {
            bookings.push({
                uuid: row.dataset.bookingId,
                guest_name: row.dataset.guestName,
                room_name: row.dataset.roomName,
                arrival_date: row.dataset.arrival,
                departure_date: row.dataset.departure,
                status: row.querySelector('td:nth-child(6)')?.textContent.trim().toLowerCase() || 'unknown',
                total_payment: row.dataset.totalPayment || '0'
            });
        });
        return bookings;
    }
    
    window.switchCalendarView = function(view) {
        calendarState.view = view;
        document.querySelectorAll('.view-toggle-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.view === view);
        });
        renderCalendar();
    };
    
    window.navigateCalendar = function(direction) {
        const current = calendarState.currentDate;
        if (direction === 'prev') {
            if (calendarState.view === 'month') {
                current.setMonth(current.getMonth() - 1);
            } else {
                current.setDate(current.getDate() - 7);
            }
        } else if (direction === 'next') {
            if (calendarState.view === 'month') {
                current.setMonth(current.getMonth() + 1);
            } else {
                current.setDate(current.getDate() + 7);
            }
        } else if (direction === 'today') {
            calendarState.currentDate = new Date();
        }
        renderCalendar();
    };
    
    window.filterCalendarBookings = function() {
        const roomFilter = document.getElementById('calendar-room-filter')?.value;
        const statusFilter = document.getElementById('calendar-status-filter')?.value;
        
        calendarState.filteredBookings = calendarState.allBookings.filter(booking => {
            if (roomFilter && booking.room_uuid !== roomFilter) return false;
            if (statusFilter && booking.status !== statusFilter) return false;
            return true;
        });
        
        renderCalendar();
    };
    
    function renderCalendar() {
        if (calendarState.view === 'month') {
            renderMonthView();
        } else {
            renderWeekView();
        }
    }
    
    function renderMonthView() {
        const year = calendarState.currentDate.getFullYear();
        const month = calendarState.currentDate.getMonth();
        
        // Update title
        const monthNames = ['January', 'February', 'March', 'April', 'May', 'June',
                          'July', 'August', 'September', 'October', 'November', 'December'];
        document.getElementById('calendar-title').textContent = `${monthNames[month]} ${year}`;
        
        // Get first day of month and number of days
        const firstDay = new Date(year, month, 1).getDay();
        const daysInMonth = new Date(year, month + 1, 0).getDate();
        
        let html = '<div class="calendar-month-view">';
        
        // Weekday headers
        const weekdays = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
        weekdays.forEach(day => {
            html += `<div class="calendar-weekday">${day}</div>`;
        });
        
        // Empty cells before first day
        for (let i = 0; i < firstDay; i++) {
            html += '<div class="calendar-day empty"></div>';
        }
        
        // Days of month
        for (let day = 1; day <= daysInMonth; day++) {
            const date = new Date(year, month, day);
            const dateStr = formatDate(date);
            const isToday = isSameDay(date, new Date());
            
            // Find bookings for this day
            const dayBookings = calendarState.filteredBookings.filter(booking => {
                const arrival = new Date(booking.arrival_date + 'T00:00:00');
                const departure = new Date(booking.departure_date + 'T23:59:59');
                const checkDate = new Date(date.getFullYear(), date.getMonth(), date.getDate());
                return checkDate >= arrival && checkDate <= departure;
            });
            
            html += `<div class="calendar-day ${isToday ? 'today' : ''}" data-date="${dateStr}">`;
            html += `<div class="day-number">${day}</div>`;
            
            if (dayBookings.length > 0) {
                html += `<div class="day-bookings">`;
                dayBookings.slice(0, 3).forEach(booking => {
                    const statusClass = `booking-${booking.status}`;
                    html += `<div class="booking-pill ${statusClass}" onclick="showBookingDetails('${booking.uuid}', event)" title="${booking.guest_name} - ${booking.room_name}">${booking.room_name}</div>`;
                });
                if (dayBookings.length > 3) {
                    html += `<div class="booking-more">+${dayBookings.length - 3} more</div>`;
                }
                html += `</div>`;
            }
            
            html += '</div>';
        }
        
        html += '</div>';
        document.getElementById('calendar-grid').innerHTML = html;
    }
    
    function renderWeekView() {
        const startOfWeek = getStartOfWeek(calendarState.currentDate);
        const endOfWeek = new Date(startOfWeek);
        endOfWeek.setDate(endOfWeek.getDate() + 6);
        
        // Update title
        const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                          'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        document.getElementById('calendar-title').textContent = 
            `${monthNames[startOfWeek.getMonth()]} ${startOfWeek.getDate()} - ${monthNames[endOfWeek.getMonth()]} ${endOfWeek.getDate()}, ${startOfWeek.getFullYear()}`;
        
        let html = '<div class="calendar-week-view">';
        
        // Headers
        const weekdays = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
        
        for (let i = 0; i < 7; i++) {
            const date = new Date(startOfWeek);
            date.setDate(date.getDate() + i);
            const dateStr = formatDate(date);
            const isToday = isSameDay(date, new Date());
            
            html += `<div class="week-day-column">`;
            html += `<div class="week-day-header ${isToday ? 'today' : ''}">`;
            html += `<div>${weekdays[i]}</div>`;
            html += `<div class="day-number">${date.getDate()}</div>`;
            html += `</div>`;
            
            // Find bookings for this day
            const dayBookings = calendarState.filteredBookings.filter(booking => {
                const arrival = new Date(booking.arrival_date + 'T00:00:00');
                const departure = new Date(booking.departure_date + 'T23:59:59');
                const checkDate = new Date(date.getFullYear(), date.getMonth(), date.getDate());
                return checkDate >= arrival && checkDate <= departure;
            });
            
            html += `<div class="week-day-bookings">`;
            dayBookings.forEach(booking => {
                const statusClass = `booking-${booking.status}`;
                html += `<div class="booking-card ${statusClass}" onclick="showBookingDetails('${booking.uuid}', event)">`;
                html += `<div class="booking-guest">${booking.guest_name}</div>`;
                html += `<div class="booking-room">${booking.room_name}</div>`;
                html += `<div class="booking-time">${booking.arrival_date} → ${booking.departure_date}</div>`;
                html += `</div>`;
            });
            html += `</div></div>`;
        }
        
        html += '</div>';
        document.getElementById('calendar-grid').innerHTML = html;
    }

    // Helper function for package booking notifications
    window.updatePackageNotificationModal = function(packageBookings) {
        var notificationList = document.getElementById('notificationList');
        if (!notificationList) return;
        
        if (!packageBookings || packageBookings.length === 0) {
            notificationList.innerHTML = '<p>No new package booking requests.</p>';
            return;
        }
        
        var html = '<ul style="list-style:none;padding:0;">';
        packageBookings.forEach(function(booking) {
            html += '<li style="margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid #eee;">';
            html += '<strong>' + booking.guest_name + '</strong> requested <strong>' + booking.package_name + '</strong><br>';
            html += '<span style="color:#666;font-size:0.9em;">Rooms: ' + booking.room_names + '</span><br>';
            html += '<span style="font-size:0.95em;color:#888;">' + booking.date_created + '</span>';
            html += '</li>';
        });
        html += '</ul>';
        
        notificationList.innerHTML = html;
    };

    // Helper function to create package booking table row (matches dashboard template structure)
    window.createPackageBookingRow = function(packageBooking) {
        var row = document.createElement('tr');
        row.setAttribute('data-package-booking-id', packageBooking.uuid);
        row.setAttribute('data-guest-name', packageBooking.guest_name);
        row.setAttribute('data-package-name', packageBooking.package_name);
        row.setAttribute('data-event-date', packageBooking.event_date);
        row.setAttribute('data-total-payment', packageBooking.total_payment);
        row.setAttribute('data-room-count', packageBooking.room_count);
        row.style.backgroundColor = '#fff8e1'; // Package booking background color
        
        // Guest name cell (with click handler)
        var guestCell = document.createElement('td');
        var guestLink = document.createElement('a');
        guestLink.textContent = packageBooking.guest_name;
        guestLink.className = 'room-link';
        guestLink.style.cursor = 'pointer';
        guestLink.onclick = function(event) {
            showGuestInfoModal(event, packageBooking.guest_first_name, packageBooking.guest_last_name, 
                             packageBooking.guest_email, packageBooking.guest_phone, packageBooking.guest_country,
                             packageBooking.guest_province, packageBooking.guest_municipality, packageBooking.guest_zip_code);
        };
        guestCell.appendChild(guestLink);
        row.appendChild(guestCell);
        
        // Package/Room cell
        var packageCell = document.createElement('td');
        packageCell.innerHTML = '<strong style="color: #f57c00;">📦 ' + packageBooking.package_name + '</strong><br>' +
                               '<small style="color: #666;">' + packageBooking.room_count + ' room(s): ' + packageBooking.room_names + '</small>';
        row.appendChild(packageCell);
        
        // Event date cell
        var eventDateCell = document.createElement('td');
        eventDateCell.textContent = packageBooking.event_date;
        row.appendChild(eventDateCell);
        
        // Departure date cell (same day for packages)
        var departureDateCell = document.createElement('td');
        departureDateCell.innerHTML = '<em style="color: #999;">Same Day</em>';
        row.appendChild(departureDateCell);
        
        // Actions cell
        var actionsCell = document.createElement('td');
        var acceptBtn = document.createElement('button');
        acceptBtn.className = 'form-btn accept-package-booking-btn';
        acceptBtn.textContent = 'Accept';
        
        var denyBtn = document.createElement('button');
        denyBtn.className = 'form-btn deny-package-booking-btn';
        denyBtn.textContent = 'Deny';
        
        actionsCell.appendChild(acceptBtn);
        actionsCell.appendChild(denyBtn);
        row.appendChild(actionsCell);
        
        // Status cell
        var statusCell = document.createElement('td');
        statusCell.textContent = packageBooking.status_display || 'Pending';
        row.appendChild(statusCell);
        
        // Date created cell
        var dateCreatedCell = document.createElement('td');
        dateCreatedCell.textContent = packageBooking.date_created;
        row.appendChild(dateCreatedCell);
        
        // Total payment cell
        var totalPaymentCell = document.createElement('td');
        totalPaymentCell.innerHTML = '<strong style="color: #f57c00;">₱' + parseFloat(packageBooking.total_payment).toFixed(2) + '</strong>';
        row.appendChild(totalPaymentCell);
        
        // Special offer cell (package deal)
        var offerCell = document.createElement('td');
        offerCell.innerHTML = '<span style="color: #999;">Package Deal</span>';
        row.appendChild(offerCell);
        
        return row;
    };
    
    window.showBookingDetails = function(bookingUuid, event) {
        if (event) event.stopPropagation();
        
        const booking = calendarState.allBookings.find(b => b.uuid === bookingUuid);
        if (!booking) return;
        
        // Show booking in a modal (reuse existing modal)
        alert(`Booking Details:\n\nGuest: ${booking.guest_name}\nRoom: ${booking.room_name}\nCheck-in: ${booking.arrival_date}\nCheck-out: ${booking.departure_date}\nStatus: ${booking.status}\nTotal: ₱${booking.total_payment}`);
    };
    
    // Helper functions
    function formatDate(date) {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
    }
    
    function isSameDay(date1, date2) {
        return date1.getFullYear() === date2.getFullYear() &&
               date1.getMonth() === date2.getMonth() &&
               date1.getDate() === date2.getDate();
    }
    
    function getStartOfWeek(date) {
        const d = new Date(date);
        const day = d.getDay();
        const diff = d.getDate() - day;
        return new Date(d.setDate(diff));
    }
});

