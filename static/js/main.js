// Sidebar Menu Toggle
document.addEventListener('DOMContentLoaded', function() {
    const parentLinks = document.querySelectorAll('.parent-link');
    
    parentLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            const menuItem = this.closest('.menu-item');
            const hasSubmenu = menuItem.querySelector('.submenu');
            
            if (hasSubmenu) {
                const href = this.getAttribute('href');
                if (href === '#' || href === 'javascript:void(0)' || href === '') {
                    e.preventDefault();
                }
                
                // Toggle active class to show/hide submenu
                menuItem.classList.toggle('active');
                
                // Close other open menus at the same level
                const siblings = menuItem.parentElement.children;
                for (let sibling of siblings) {
                    if (sibling !== menuItem && sibling.classList.contains('menu-item')) {
                        sibling.classList.remove('active');
                    }
                }
            }
        });
    });
});
