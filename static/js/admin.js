async function api(url, options = {}) {
  const response = await fetch(url, {
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || 'Request failed');
  }
  return response.json();
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>'"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' })[char]);
}

function renderAdminLiveStock(prices, stock) {
  const stockByType = new Map();
  stock.forEach((tank) => {
    const typeId = String(tank.type_id || '');
    if (!typeId) return;
    const totals = stockByType.get(typeId) || { level: 0, capacity: 0 };
    totals.level += Number(tank.level || 0);
    totals.capacity += Number(tank.capacity || 0);
    stockByType.set(typeId, totals);
  });

  const panel = document.getElementById('admin-live-stock');
  panel.innerHTML = prices.length ? prices.map((fuel) => {
    const totals = stockByType.get(String(fuel.id)) || { level: 0, capacity: 0 };
    const percentage = totals.capacity ? Math.round((totals.level / totals.capacity) * 100) : 0;
    return `<article class="admin-live-stock-card"><div><strong>${escapeHtml(fuel.fuel_name)}</strong><span>${percentage}% available</span></div><div class="admin-stock-bar"><span style="width:${Math.min(percentage, 100)}%"></span></div></article>`;
  }).join('') : '<p>No active fuel types found.</p>';
}

async function loadCustomers() {
  const rows = await api('/admin/api/customers');
  const panel = document.getElementById('customers-panel');
  panel.innerHTML = rows.length ? rows.map((row) => `
    <tr>
      <td>${row.cust_id}</td><td>${escapeHtml(row.name)}</td><td>${escapeHtml(row.phone)}</td>
      <td>${row.vehicle_count || 0}</td>
      <td><button type="button" class="table-action" data-edit-customer="${row.cust_id}" data-name="${escapeHtml(row.name)}" data-phone="${escapeHtml(row.phone)}">Edit</button>
      <button type="button" class="table-action danger" data-delete-customer="${row.cust_id}">Delete</button></td>
    </tr>`).join('') : '<tr><td colspan="5">No customers found.</td></tr>';
}

async function loadFuel() {
  const [prices, stock] = await Promise.all([
    api('/admin/api/fuel-prices'),
    api('/admin/api/fuel-stock'),
  ]);
  renderAdminLiveStock(prices, stock);

  const pricesPanel = document.getElementById('fuel-prices-panel');
  pricesPanel.innerHTML = prices.length ? prices.map((row) => `
    <div class="price-row"><div><strong>${escapeHtml(row.fuel_name)}</strong><span>${Number(row.price).toFixed(2)} Tk / ${escapeHtml(row.unit)}</span></div>
      <div><button type="button" class="table-action" data-edit-fuel="${row.id}" data-name="${escapeHtml(row.fuel_name)}" data-price="${row.price}" data-unit="${escapeHtml(row.unit)}">Edit</button>
      <button type="button" class="table-action danger" data-delete-fuel="${row.id}">Delete</button></div></div>`).join('') : '<p>No fuel prices available.</p>';

  document.getElementById('stock-fuel-type').innerHTML = '<option value="">Select fuel type</option>' + prices.map((row) => `<option value="${row.id}">${escapeHtml(row.fuel_name)}</option>`).join('');

  const stockPanel = document.getElementById('fuel-stock-panel');
  stockPanel.innerHTML = stock.length ? stock.map((row) => {
    const percentage = Number(row.percentage || 0);
    const status = percentage <= 20 ? 'Low stock' : 'Available';
    return `<tr><td>${row.tank_id}</td><td>${escapeHtml(row.fuel_name || 'Not assigned')}</td><td>${Number(row.level).toFixed(2)}</td><td>${Number(row.capacity).toFixed(2)}</td>
      <td><span class="stock-status ${percentage <= 20 ? 'low' : ''}">${status} (${percentage.toFixed(1)}%)</span></td>
      <td><button type="button" class="table-action" data-edit-stock="${row.tank_id}" data-capacity="${row.capacity}" data-level="${row.level}" data-type="${row.type_id || ''}">Edit</button></td></tr>`;
  }).join('') : '<tr><td colspan="6">No fuel tanks found.</td></tr>';
}

async function refreshAdminLiveStock() {
  const panel = document.getElementById('admin-live-stock');
  try {
    const [prices, stock] = await Promise.all([
      api('/admin/api/fuel-prices'),
      api('/admin/api/fuel-stock'),
    ]);
    renderAdminLiveStock(prices, stock);
  } catch (error) {
    panel.textContent = `Unable to refresh fuel stock: ${error.message}`;
  }
}

async function loadStaff() {
  const data = await api('/admin/api/staff');
  const staffPanel = document.getElementById('staff-panel');
  staffPanel.innerHTML = data.employees.length ? data.employees.map((row) => `
    <tr><td>${row.emp_id}</td><td>${escapeHtml(row.name)}</td><td>${escapeHtml(row.job_role)}</td><td>${escapeHtml(row.station_name || 'Main station')}</td>
    <td><button type="button" class="table-action" data-edit-staff="${row.emp_id}" data-name="${escapeHtml(row.name)}" data-role="${escapeHtml(row.job_role)}">Edit</button>
    <button type="button" class="table-action danger" data-delete-staff="${row.emp_id}">Delete</button></td></tr>`).join('') : '<tr><td colspan="5">No staff records found.</td></tr>';

  document.getElementById('admins-panel').innerHTML = data.admins.length ? data.admins.map((row) => `
    <tr><td>${row.admin_id}</td><td>${escapeHtml(row.username)}</td><td>${escapeHtml(row.name)}</td><td>${escapeHtml(row.phone)}</td></tr>`).join('') : '<tr><td colspan="4">No admin accounts found.</td></tr>';
}

async function loadDeliveryOrders() {
  const rows = await api('/admin/api/delivery-orders');
  document.getElementById('delivery-orders-panel').innerHTML = rows.length ? rows.map((order) => {
    const closed = ['cancelled', 'delivered'].includes(order.status);
    const statuses = ['confirmed', 'preparing', 'out for delivery', 'delivered', 'cancelled'];
    return `<tr><td>#${order.order_id}<br>${escapeHtml(order.created_at)}</td>
      <td>${escapeHtml(order.customer_name)}<br>${escapeHtml(order.delivery_phone)}</td>
      <td>${escapeHtml(order.fuel_name)}</td><td>${Number(order.quantity).toFixed(2)} ${escapeHtml(order.unit)}</td>
      <td>${Number(order.total_amount).toFixed(2)} Tk<br>${escapeHtml(order.payment_method)}</td>
      <td>${escapeHtml(order.delivery_area)}<br>${escapeHtml(order.delivery_address)}</td>
      <td>${escapeHtml(order.status)}</td><td><select data-order-status="${order.order_id}" ${closed ? 'disabled' : ''}>
        ${statuses.map((status) => `<option value="${status}" ${status === order.status ? 'selected' : ''}>${escapeHtml(status)}</option>`).join('')}
      </select><button type="button" class="table-action" data-save-order="${order.order_id}" ${closed ? 'disabled' : ''}>Save</button></td></tr>`;
  }).join('') : '<tr><td colspan="8">No delivery orders yet.</td></tr>';
}

async function loadCustomerReviews() {
  const rows = await api('/admin/api/customer-reviews');
  document.getElementById('customer-reviews-panel').innerHTML = rows.length ? rows.map((review) => {
    const approved = Number(review.is_approved) === 1;
    return `<tr><td>${escapeHtml(review.customer_name)}</td><td>${'★'.repeat(Number(review.rating))}</td>
      <td>${escapeHtml(review.comment)}</td><td>${escapeHtml(review.created_at)}</td>
      <td>${approved ? 'Published' : 'Waiting approval'}</td>
      <td><button type="button" class="table-action ${approved ? 'danger' : ''}" data-review-id="${review.review_id}" data-review-approved="${approved ? '1' : '0'}">${approved ? 'Hide' : 'Approve'}</button></td></tr>`;
  }).join('') : '<tr><td colspan="6">No customer reviews submitted.</td></tr>';
}

async function loadCustomerOperations() {
  await Promise.all([loadDeliveryOrders(), loadCustomerReviews()]);
}

async function reloadAll() {
  await Promise.all([loadCustomers(), loadFuel(), loadStaff(), loadCustomerOperations()]).catch((error) => alert(error.message));
}

document.getElementById('customer-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const id = form.elements.cust_id.value;
  const data = { name: form.elements.name.value, phone: form.elements.phone.value };
  await api(id ? `/admin/api/customers/${id}` : '/admin/api/customers', { method: id ? 'PUT' : 'POST', body: JSON.stringify(data) });
  form.reset();
  await loadCustomers();
});

document.getElementById('fuel-price-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const id = form.elements.type_id.value;
  const data = { fuel_name: form.elements.fuel_name.value, price: form.elements.price.value, unit: form.elements.unit.value };
  await api(id ? `/admin/api/fuel-prices/${id}` : '/admin/api/fuel-prices', { method: id ? 'PUT' : 'POST', body: JSON.stringify(data) });
  form.reset();
  form.elements.unit.value = 'Litre';
  await loadFuel();
});

document.getElementById('fuel-stock-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = { tank_id: form.elements.tank_id.value || null, capacity: form.elements.capacity.value, level: form.elements.level.value, type_id: form.elements.type_id.value || null };
  await api('/admin/api/fuel-stock', { method: 'POST', body: JSON.stringify(data) });
  form.reset();
  await loadFuel();
});

document.getElementById('staff-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const id = form.elements.emp_id.value;
  const data = { name: form.elements.name.value, job_role: form.elements.job_role.value };
  await api(id ? `/admin/api/staff/${id}` : '/admin/api/staff', { method: id ? 'PUT' : 'POST', body: JSON.stringify(data) });
  form.reset();
  await loadStaff();
});

document.addEventListener('click', async (event) => {
  const target = event.target;

  if (target.dataset.editCustomer) {
    const form = document.getElementById('customer-form'); form.elements.cust_id.value = target.dataset.editCustomer; form.elements.name.value = target.dataset.name; form.elements.phone.value = target.dataset.phone;
  }
  if (target.dataset.deleteCustomer && confirm('Delete this customer?')) {
    await api(`/admin/api/customers/${target.dataset.deleteCustomer}`, { method: 'DELETE' }); await loadCustomers();
  }
  if (target.dataset.editFuel) {
    const form = document.getElementById('fuel-price-form'); form.elements.type_id.value = target.dataset.editFuel; form.elements.fuel_name.value = target.dataset.name; form.elements.price.value = target.dataset.price; form.elements.unit.value = target.dataset.unit;
  }
  if (target.dataset.deleteFuel && confirm('Delete this fuel price?')) {
    await api(`/admin/api/fuel-prices/${target.dataset.deleteFuel}`, { method: 'DELETE' }); await loadFuel();
  }
  if (target.dataset.editStock) {
    const form = document.getElementById('fuel-stock-form'); form.elements.tank_id.value = target.dataset.editStock; form.elements.capacity.value = target.dataset.capacity; form.elements.level.value = target.dataset.level; form.elements.type_id.value = target.dataset.type;
  }
  if (target.dataset.editStaff) {
    const form = document.getElementById('staff-form'); form.elements.emp_id.value = target.dataset.editStaff; form.elements.name.value = target.dataset.name; form.elements.job_role.value = target.dataset.role;
  }
  if (target.dataset.deleteStaff && confirm('Delete this staff record?')) {
    await api(`/admin/api/staff/${target.dataset.deleteStaff}`, { method: 'DELETE' }); await loadStaff();
  }
  if (target.dataset.saveOrder) {
    const select = document.querySelector(`[data-order-status="${target.dataset.saveOrder}"]`);
    await api(`/admin/api/delivery-orders/${target.dataset.saveOrder}`, {
      method: 'PUT', body: JSON.stringify({ status: select.value }),
    });
    await loadDeliveryOrders();
  }
  if (target.dataset.reviewId) {
    const currentlyApproved = target.dataset.reviewApproved === '1';
    await api(`/admin/api/customer-reviews/${target.dataset.reviewId}`, {
      method: 'PUT', body: JSON.stringify({ is_approved: !currentlyApproved }),
    });
    await loadCustomerReviews();
  }
});

const dashboardTabs = document.querySelectorAll('[data-dashboard-tab]');
const dashboardSections = document.querySelectorAll('[data-dashboard-section]');

function showDashboardSection(sectionName, scrollToSection = null) {
  dashboardTabs.forEach((tab) => {
    tab.classList.toggle('active', tab.dataset.dashboardTab === sectionName);
  });

  dashboardSections.forEach((section) => {
    section.hidden = section.dataset.dashboardSection !== sectionName;
  });

  document.querySelectorAll('[data-dashboard-nav]').forEach((link) => {
    link.classList.toggle('active', link.dataset.dashboardNav === sectionName);
  });

  if (scrollToSection) {
    setTimeout(() => document.querySelector(scrollToSection)?.scrollIntoView({ behavior: 'smooth' }), 30);
  }
}

dashboardTabs.forEach((tab) => {
  tab.addEventListener('click', () => showDashboardSection(tab.dataset.dashboardTab));
});

document.querySelectorAll('[data-dashboard-nav]').forEach((link) => {
  link.addEventListener('click', (event) => {
    event.preventDefault();
    showDashboardSection(link.dataset.dashboardNav, link.getAttribute('href'));
  });
});

showDashboardSection('customer');

reloadAll();
window.setInterval(refreshAdminLiveStock, 30000);
