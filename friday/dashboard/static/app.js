Error: File not found: C:\Users\BHAVESH KHULLAR\OneDrive\Desktop\friday\friday\dashboard\static\app.js

// Navigation Bar JavaScript
document.addEventListener('DOMContentLoaded', () => {
    const mobileMenu = document.getElementById('mobile-menu');
    const navList = document.querySelector('.nav-list');
    const dropdowns = document.querySelectorAll('.dropdown');

    if (mobileMenu && navList) {
        mobileMenu.addEventListener('click', () => {
            navList.classList.toggle('active');
        });
    }

    // Handle dropdowns for mobile (click to toggle) and desktop (hover)
    dropdowns.forEach(dropdown => {
        const dropbtn = dropdown.querySelector('.dropbtn');
        const dropdownContent = dropdown.querySelector('.dropdown-content');

        if (dropbtn && dropdownContent) {
            // Toggle dropdown on click for smaller screens
            dropbtn.addEventListener('click', (e) => {
                if (window.innerWidth <= 768) { // Adjust breakpoint as per CSS
                    e.preventDefault();
                    dropdownContent.style.display = dropdownContent.style.display === 'block' ? 'none' : 'block';
                }
            });

            // Close dropdowns if clicking outside on mobile
            document.addEventListener('click', (e) => {
                if (window.innerWidth <= 768 && !dropdown.contains(e.target)) {
                    dropdownContent.style.display = 'none';
                }
            });
        }
    });
});
