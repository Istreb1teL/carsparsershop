let allCars = [];

async function loadCars() {
    try {
        const response = await fetch('/api/cars');
        allCars = await response.json();
        document.getElementById('carCount').innerHTML = `${allCars.length} авто`;
        renderCars();
    } catch (error) {
        console.error('Error:', error);
        document.getElementById('carsGrid').innerHTML = '<div class="loading"><p>❌ Ошибка загрузки данных</p></div>';
    }
}

function renderCars() {
    const grid = document.getElementById('carsGrid');
    const searchTerm = document.getElementById('searchInput').value.toLowerCase();
    const sortType = document.getElementById('sortSelect').value;

    let filtered = allCars.filter(car =>
        `${car.brand} ${car.model}`.toLowerCase().includes(searchTerm)
    );

    switch(sortType) {
        case 'price_asc': filtered.sort((a,b) => a.price - b.price); break;
        case 'price_desc': filtered.sort((a,b) => b.price - a.price); break;
        case 'year_desc': filtered.sort((a,b) => b.year - a.year); break;
        case 'mileage_asc': filtered.sort((a,b) => a.mileage - b.mileage); break;
    }

    if (filtered.length === 0) {
        grid.innerHTML = '<div class="loading"><p>🚫 Автомобили не найдены</p></div>';
        return;
    }

    grid.innerHTML = filtered.map(car => `
        <div class="car-card" onclick="showCarDetails('${car.brand}', '${car.model}', ${car.year}, ${car.mileage}, ${car.price}, '${car.price_krw}')">
            <div class="car-image">
                <img src="${car.photo_url}" alt="${car.brand} ${car.model}" loading="lazy" onerror="this.src='https://placehold.co/600x400/1a1a1a/ff6b00?text=${car.brand}'">
                <div class="car-badge">${car.year}</div>
            </div>
            <div class="car-info">
                <div class="car-title">${car.brand} ${car.model}</div>
                <div class="car-specs">
                    <div class="spec-item">📅 ${car.year}</div>
                    <div class="spec-item">🛞 ${formatMileage(car.mileage)} км</div>
                </div>
                <div class="price-section">
                    <div class="car-price">$${formatPrice(car.price)}</div>
                    <div class="car-price-krw">₩ ${car.price_krw}</div>
                </div>
                <button class="view-btn" onclick="event.stopPropagation(); showCarDetails('${car.brand}', '${car.model}', ${car.year}, ${car.mileage}, ${car.price}, '${car.price_krw}')">
                    Подробнее →
                </button>
            </div>
        </div>
    `).join('');
}

function formatMileage(mileage) {
    if (mileage >= 1000) {
        return (mileage / 1000).toFixed(0) + 'k';
    }
    return mileage;
}

function formatPrice(price) {
    if (price >= 1000) {
        return (price / 1000).toFixed(0) + 'k';
    }
    return price;
}

function showCarDetails(brand, model, year, mileage, price, priceKrw) {
    alert(`🚗 ${brand} ${model}\n\n📅 Год: ${year}\n🛞 Пробег: ${mileage.toLocaleString()} км\n💰 Цена: $${price.toLocaleString()} (₩ ${priceKrw})\n\n📞 Свяжитесь с нами для деталей!\n✉️ sales@automarket.com`);
}

async function refreshData() {
    const btn = document.getElementById('refreshBtn');
    btn.textContent = '⟳ Обновление...';
    btn.disabled = true;
    try {
        const response = await fetch('/api/refresh', { method: 'POST' });
        if (response.ok) {
            alert('🔄 Обновление запущено! Данные обновятся через минуту.');
            setTimeout(() => loadCars(), 3000);
        }
    } catch (error) {
        alert('❌ Ошибка при обновлении');
    } finally {
        btn.textContent = '⟳ Обновить';
        btn.disabled = false;
    }
}

// Event Listeners
document.getElementById('searchInput').addEventListener('input', renderCars);
document.getElementById('sortSelect').addEventListener('change', renderCars);
document.getElementById('refreshBtn').addEventListener('click', refreshData);

// Initial load
loadCars();

// Auto-refresh every 5 minutes
setInterval(() => {
    loadCars();
}, 300000);