const API_URL = '/api/stanje';

async function fetchData() {
    try {
        const response = await fetch(API_URL);
        const data = await response.json();
        updateDashboard(data);
    } catch (error) {
        console.error("Greška pri dohvatanju podataka:", error);
    }
}

function updateDashboard(data) {
    // Ažuriraj prihod
    const incomeEl = document.getElementById('income-value');
    incomeEl.textContent = `${data.prihod_danas.toFixed(2)} KM`;

    // Ažuriraj zalihe
    const inventoryGrid = document.getElementById('inventory-grid');
    inventoryGrid.innerHTML = '';

    data.proizvodi.forEach(product => {
        const card = document.createElement('div');
        card.className = 'product-card';

        const cleanName = product.naziv.replace(/_/g, ' ');

        card.innerHTML = `
            <div class="product-name ${product.naziv}">${cleanName}</div>
            <div class="product-price">${product.cijena.toFixed(2)} KM</div>
            <div class="product-stock">
                <span class="stock-label">Na stanju:</span>
                <span class="stock-badge">${product.stanje} kom</span>
            </div>
            <button class="refill-btn" onclick="refillProduct(${product.id})" style="margin-top: 10px; padding: 5px 10px; background-color: #10b981; color: white; border: none; border-radius: 5px; cursor: pointer; width: 100%;">Dopuni (Max)</button>
        `;
        inventoryGrid.appendChild(card);
    });

    // Ažuriraj transakcije
    const txList = document.getElementById('transactions-list');
    txList.innerHTML = '';

    if (data.transakcije.length === 0) {
        txList.innerHTML = '<div class="transaction-item"><span class="tx-product">Nema zabilježenih transakcija danas.</span></div>';
    } else {
        // Prikaz zadnjih transakcija prvo (obrnuti redoslijed)
        const reversedTx = [...data.transakcije].reverse();
        reversedTx.forEach(tx => {
            const item = document.createElement('li');
            item.className = 'transaction-item';

            const cleanName = tx.proizvod.replace(/_/g, ' ');

            item.innerHTML = `
                <span class="tx-time">${tx.timestamp}</span>
                <span class="tx-product">${cleanName}</span>
                <span class="tx-amount">+${tx.iznos.toFixed(2)} KM</span>
            `;
            txList.appendChild(item);
        });
    }
}

// Inicijalno učitavanje
fetchData();

// Osvježavanje svake 3 sekunde
setInterval(fetchData, 3000);

async function refillProduct(id) {
    try {
        const response = await fetch('/api/proizvodi/dopuni', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ id: id })
        });

        if (response.ok) {
            alert('Proizvod uspješno dopunjen do maskimuma!');
            fetchData();
        } else {
            alert('Greška prilikom dopunjavanja.');
        }
    } catch (error) {
        console.error("Greška pri slanju zahtjeva za refill:", error);
    }
}

async function refillAll() {
    try {
        const response = await fetch('/api/refill');
        if (response.ok) {
            alert('Sve zalihe na automatu su uspješno dopunjene na maksimum!');
            fetchData();
        } else {
            alert('Greška prilikom dopunjavanja svih zaliha.');
        }
    } catch (error) {
        console.error("Greška pri slanju zahtjeva za refill svih zaliha:", error);
    }
}
