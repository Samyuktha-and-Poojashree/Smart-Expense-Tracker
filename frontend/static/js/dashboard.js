// Sidebar toggle for mobile
document.addEventListener('DOMContentLoaded', function() {
  // Auto-close sidebar on mobile when nav item clicked
  document.querySelectorAll('.nav-item').forEach(function(item) {
    item.addEventListener('click', function() {
      if (window.innerWidth <= 768) {
        document.getElementById('sidebar').classList.remove('open');
      }
    });
  });

  // Animate stat values counting up
  document.querySelectorAll('.stat-value').forEach(function(el) {
    const text = el.textContent;
    const match = text.match(/[\d,]+/);
    if (match) {
      const num = parseInt(match[0].replace(',', ''));
      if (!isNaN(num) && num > 0) {
        let current = 0;
        const step = Math.ceil(num / 40);
        const timer = setInterval(function() {
          current = Math.min(current + step, num);
          el.textContent = text.replace(match[0], current.toLocaleString());
          if (current >= num) clearInterval(timer);
        }, 25);
      }
    }
  });

  // Animate progress bars
  document.querySelectorAll('.progress-bar').forEach(function(bar) {
    const width = bar.style.width;
    bar.style.width = '0%';
    setTimeout(function() { bar.style.width = width; }, 300);
  });

  // Add current date to topbar if missing
  const badge = document.querySelector('.date-badge');
  if (badge && !badge.textContent.trim().includes('/')) {
    const now = new Date();
    const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    badge.innerHTML = '<i class="far fa-calendar"></i> ' + months[now.getMonth()] + ' ' + now.getDate() + ', ' + now.getFullYear();
  }
});
