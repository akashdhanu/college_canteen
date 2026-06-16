async function addToCart(itemId) {
    try {
        const response = await fetch('/add_to_cart', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: itemId })
        });
        const data = await response.json();
        if (data.success) {
            const badge = document.getElementById('cart-count');
            if (badge) badge.innerText = data.count;
            showToast('Item added to cart!', 'success');
        } else {
            showToast(data.message || 'Failed to add item', 'error');
        }
    } catch (error) {
        console.error('Error adding to cart:', error);
        showToast('An error occurred while adding to cart.', 'error');
    }
}

async function updateQty(itemId, action) {
    try {
        const response = await fetch('/update_cart_qty', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: itemId, action: action })
        });
        const data = await response.json();
        if (data.success) {
            location.reload();
        } else {
            showToast(data.message || 'Failed to update quantity', 'error');
        }
    } catch (error) {
        console.error('Error updating qty:', error);
        showToast('An error occurred.', 'error');
    }
}

async function removeGroup(itemId) {
    try {
        const response = await fetch('/remove_item_group', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id: itemId })
        });
        const data = await response.json();
        if (data.success) {
            location.reload();
        } else {
            showToast(data.message || 'Failed to remove item', 'error');
        }
    } catch (error) {
        console.error('Error removing item:', error);
        showToast('An error occurred.', 'error');
    }
}

function showToast(message, type) {
    let toast = document.getElementById('toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toast';
        toast.style.cssText = 'position:fixed;top:20px;right:20px;padding:12px 20px;border-radius:8px;color:#fff;font-weight:600;z-index:9999;transition:opacity 0.3s;opacity:0;box-shadow:0 4px 12px rgba(0,0,0,0.15);';
        document.body.appendChild(toast);
    }
    toast.style.background = type === 'success' ? '#48bb78' : '#f56565';
    toast.textContent = message;
    toast.style.opacity = '1';
    setTimeout(() => { toast.style.opacity = '0'; }, 2500);
}

function initStarRating() {
    const container = document.getElementById('star-rating');
    const input = document.getElementById('rating-input');
    if (!container || !input) return;
    const stars = container.querySelectorAll('.star');
    let currentRating = 0;

    stars.forEach((star, index) => {
        star.addEventListener('mouseenter', () => {
            stars.forEach((s, i) => {
                s.classList.toggle('hover', i <= index);
            });
        });
        star.addEventListener('mouseleave', () => {
            stars.forEach(s => s.classList.remove('hover'));
            stars.forEach((s, i) => {
                s.classList.toggle('filled', i < currentRating);
            });
        });
        star.addEventListener('click', () => {
            currentRating = index + 1;
            input.value = currentRating;
            stars.forEach((s, i) => {
                s.classList.toggle('filled', i < currentRating);
            });
        });
    });
}

