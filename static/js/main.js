// ===================================
// Main JavaScript
// ===================================

/**
 * Toggle sidebar on mobile
 */
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    sidebar.classList.toggle('open');
}

// Close sidebar when clicking outside on mobile
document.addEventListener('click', function(e) {
    const sidebar = document.getElementById('sidebar');
    const toggle = document.getElementById('menuToggle');
    if (window.innerWidth <= 768 &&
        sidebar && sidebar.classList.contains('open') &&
        !sidebar.contains(e.target) &&
        toggle && !toggle.contains(e.target)) {
        sidebar.classList.remove('open');
    }
});

/**
 * Confirm delete dialogs
 */
function confirmDelete(message) {
    return confirm(message || '本当に削除しますか？この操作は取り消せません。');
}

/**
 * Format date to Japanese format
 */
function formatDateJP(dateStr) {
    if (!dateStr) return '';
    const d = new Date(dateStr);
    return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`;
}

/**
 * Auto-resize textareas
 */
function autoResizeTextarea(el) {
    el.style.height = 'auto';
    el.style.height = el.scrollHeight + 'px';
}

document.querySelectorAll('textarea').forEach(function(ta) {
    ta.addEventListener('input', function() { autoResizeTextarea(this); });
});

/**
 * Smooth score bar animation on load
 */
document.addEventListener('DOMContentLoaded', function() {
    // Animate score bars
    const scoreFills = document.querySelectorAll('.score-fill, .score-fill-mini');
    scoreFills.forEach(function(fill) {
        const targetWidth = fill.style.width;
        fill.style.width = '0%';
        setTimeout(function() {
            fill.style.transition = 'width 0.8s ease-out';
            fill.style.width = targetWidth;
        }, 100);
    });

    // Mark active nav items
    const currentPath = window.location.pathname;
    document.querySelectorAll('.nav-item').forEach(function(item) {
        const href = item.getAttribute('href');
        if (href && href !== '/' && currentPath.startsWith(href)) {
            item.classList.add('active');
        }
    });

    // Deadline warning colors
    document.querySelectorAll('.deadline-text').forEach(function(el) {
        const dateText = el.textContent.trim();
        if (!dateText || dateText === '-') return;

        const deadline = new Date(dateText);
        const today = new Date();
        const diffDays = Math.floor((deadline - today) / (1000 * 60 * 60 * 24));

        if (diffDays < 0) {
            el.style.color = '#94a3b8';
            el.title = '期限切れ';
        } else if (diffDays <= 7) {
            el.style.color = '#dc2626';
            el.style.fontWeight = '700';
            el.title = `あと${diffDays}日`;
        } else if (diffDays <= 14) {
            el.style.color = '#d97706';
            el.title = `あと${diffDays}日`;
        }
    });

    // Table row click ripple effect
    document.querySelectorAll('.table-row-link').forEach(function(row) {
        row.addEventListener('click', function(e) {
            // Don't trigger if clicking on a button or link inside
            if (e.target.closest('a, button, form')) return;
        });
    });
});

/**
 * Copy text to clipboard
 */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(function() {
        showToast('コピーしました');
    });
}

/**
 * Simple toast notification
 */
function showToast(message, type) {
    const toast = document.createElement('div');
    toast.style.cssText = `
        position: fixed;
        bottom: 24px;
        right: 24px;
        padding: 12px 20px;
        background: ${type === 'error' ? '#ef4444' : '#1e293b'};
        color: white;
        border-radius: 8px;
        font-size: 14px;
        font-family: 'Noto Sans JP', sans-serif;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
        z-index: 9999;
        transition: opacity 0.3s, transform 0.3s;
        transform: translateY(0);
        opacity: 1;
    `;
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(function() {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(10px)';
        setTimeout(function() { toast.remove(); }, 300);
    }, 3000);
}

/**
 * Form validation feedback
 */
document.querySelectorAll('form').forEach(function(form) {
    form.addEventListener('submit', function(e) {
        const requiredFields = form.querySelectorAll('[required]');
        let isValid = true;

        requiredFields.forEach(function(field) {
            if (!field.value.trim()) {
                field.style.borderColor = '#ef4444';
                field.style.boxShadow = '0 0 0 3px rgba(239, 68, 68, 0.1)';
                isValid = false;

                field.addEventListener('input', function() {
                    field.style.borderColor = '';
                    field.style.boxShadow = '';
                }, { once: true });
            }
        });

        return isValid;
    });
});
