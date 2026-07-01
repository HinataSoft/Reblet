/**
 * Reblet - Main JavaScript
 * Handles voting, form submissions, and UI interactions
 */

// Utility functions
function showMessage(message, type = 'info', duration = 3000) {
    // Remove existing messages
    const existing = document.querySelector('.message-toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = `message-toast message-${type}`;
    toast.textContent = message;
    toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        left: 50%;
        transform: translateX(-50%);
        padding: 12px 24px;
        border-radius: 4px;
        background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#007bff'};
        color: white;
        font-size: 14px;
        z-index: 1000;
        box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        animation: slideIn 0.3s ease;
        @keyframes slideIn {
            from { transform: translateX(-50%) translateY(20px); opacity: 0; }
            to { transform: translateX(-50%) translateY(0); opacity: 1; }
        }
    `;

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

// Vote handling
async function handleVote(type, id, direction) {
    const endpoint = type === 'post' 
        ? `/posts/${id}/${direction === 1 ? 'upvote' : 'downvote'}`
        : `/comments/${id}/${direction === 1 ? 'upvote' : 'downvote'}`;

    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });

        if (response.ok) {
            const result = await response.json();
            
            // Update score display
            const postId = type === 'post' ? id : null;
            const commentId = type === 'comment' ? id : null;
            const scoreSelector = type === 'post' 
                ? `.post-card[data-post-id="${id}"] .score`
                : `.comment[data-comment-id="${id}"] .score`;
            
            const scoreEl = document.querySelector(scoreSelector);
            if (scoreEl) {
                scoreEl.textContent = result.score;
                
                // Update class based on score
                scoreEl.classList.remove('positive', 'negative');
                if (result.score > 0) {
                    scoreEl.classList.add('positive');
                } else if (result.score < 0) {
                    scoreEl.classList.add('negative');
                }
            }
            
            // Update button states
            const buttons = document.querySelectorAll(`[data-type="${type}"][data-id="${id}"]`);
            buttons.forEach(btn => {
                btn.classList.remove('voted');
                if (parseInt(btn.dataset.direction) === direction) {
                    btn.classList.add('voted');
                }
            });
            
            // Show feedback
            const actionText = {
                'created': 'Hlas přidán',
                'updated': 'Hlas změněn',
                'removed': 'Hlas odebrán'
            }[result.action] || '';
            
            if (actionText) {
                showMessage(actionText, 'success', 2000);
            }
            
        } else {
            const error = await response.json();
            showMessage(error.detail || 'Chyba při hlasování', 'error');
        }
    } catch (err) {
        showMessage('Chyba při spojení se serverem', 'error');
    }
}

// Event delegation for vote buttons
document.addEventListener('click', function(e) {
    const voteBtn = e.target.closest('.vote-btn');
    if (!voteBtn) return;

    e.preventDefault();
    
    const type = voteBtn.dataset.type;
    const id = voteBtn.dataset.id;
    const direction = parseInt(voteBtn.dataset.direction);
    
    handleVote(type, id, direction);
});

// Auto-submit search on enter
const searchForm = document.getElementById('search-form');
if (searchForm) {
    const searchInput = searchForm.querySelector('input[name="q"]');
    searchInput?.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            searchForm.submit();
        }
    });
}

// Form submission with AJAX for better UX
function setupAJAXForm(formId, successCallback, errorCallback) {
    const form = document.getElementById(formId);
    if (!form) return;

    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        const submitBtn = form.querySelector('button[type="submit"]');
        const originalText = submitBtn?.textContent;
        
        // Show loading state
        if (submitBtn) {
            submitBtn.textContent = 'Zpracovávám...';
            submitBtn.disabled = true;
        }

        const formData = new FormData(form);
        const data = Object.fromEntries(formData.entries());

        try {
            const response = await fetch(form.action, {
                method: form.method || 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            if (response.ok) {
                const result = await response.json();
                if (result.success && successCallback) {
                    successCallback(result);
                } else if (result.success) {
                    showMessage('Akce úspěšná!', 'success');
                } else {
                    showMessage(result.detail || 'Došlo k chybě', 'error');
                }
            } else {
                const error = await response.json();
                showMessage(error.detail || 'Došlo k chybě', 'error');
                if (errorCallback) errorCallback(error);
            }
        } catch (err) {
            showMessage('Chyba při spojení se serverem', 'error');
        } finally {
            // Restore button state
            if (submitBtn) {
                submitBtn.textContent = originalText;
                submitBtn.disabled = false;
            }
        }
    });
}

// Initialize AJAX forms on page load
document.addEventListener('DOMContentLoaded', function() {
    // Setup AJAX for forms that should use AJAX (only those with data-use-ajax attribute)
    const forms = document.querySelectorAll('form[data-use-ajax="true"]');
    forms.forEach(form => {
        const formId = form.id;
        setupAJAXForm(formId, 
            (result) => {
                // Default: redirect to post detail if it's a post creation
                if (result.post && result.post.id) {
                    window.location.href = '/posts/' + result.post.id;
                } else if (result.comment) {
                    window.location.reload();
                }
            },
            (error) => {
                console.error('Form error:', error);
            }
        );
    });

    // Add smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href === '#') return;
            
            const target = document.querySelector(href);
            if (target) {
                e.preventDefault();
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    // Add keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Only work when not in an input field
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

        // Quick create post (n)
        if (e.key === 'n' && !e.ctrlKey && !e.metaKey && !e.altKey) {
            window.location.href = '/create';
        }
        
        // Quick search (s)
        if (e.key === 's' && !e.ctrlKey && !e.metaKey && !e.altKey) {
            const searchInput = document.getElementById('search-input');
            if (searchInput) {
                searchInput.focus();
            } else {
                window.location.href = '/search';
            }
        }
        
        // Go home (h)
        if (e.key === 'h' && !e.ctrlKey && !e.metaKey && !e.altKey) {
            window.location.href = '/';
        }
    });

    // Add tooltip-like behavior for vote buttons
    document.querySelectorAll('.vote-btn').forEach(btn => {
        const title = btn.title;
        if (title) {
            btn.addEventListener('mouseenter', function() {
                // Simple tooltip
                const tooltip = document.createElement('div');
                tooltip.className = 'vote-tooltip';
                tooltip.textContent = title;
                tooltip.style.cssText = `
                    position: absolute;
                    background: #333;
                    color: white;
                    padding: 4px 8px;
                    border-radius: 4px;
                    font-size: 12px;
                    z-index: 1000;
                    white-space: nowrap;
                `;
                document.body.appendChild(tooltip);
                
                const rect = btn.getBoundingClientRect();
                tooltip.style.top = rect.top - tooltip.offsetHeight - 4 + 'px';
                tooltip.style.left = rect.left + (rect.width - tooltip.offsetWidth) / 2 + 'px';
                
                btn._tooltip = tooltip;
            });
            
            btn.addEventListener('mouseleave', function() {
                if (btn._tooltip) {
                    btn._tooltip.remove();
                    delete btn._tooltip;
                }
            });
        }
    });
});

// Add click-to-copy for post links
function setupCopyLinks() {
    document.querySelectorAll('.post-title a[href^="/posts/"]').forEach(link => {
        link.addEventListener('click', function(e) {
            if (e.ctrlKey || e.metaKey) return; // Allow normal open in new tab
            
            // Double click to copy link
            let lastClick = 0;
            link.addEventListener('click', function(e) {
                const now = Date.now();
                if (now - lastClick < 300) {
                    e.preventDefault();
                    navigator.clipboard.writeText(window.location.origin + link.href);
                    showMessage('Odkaz zkopírován!', 'success', 1500);
                }
                lastClick = now;
            }, { capture: true });
        });
    });
}

// Call on load
document.addEventListener('DOMContentLoaded', setupCopyLinks);
