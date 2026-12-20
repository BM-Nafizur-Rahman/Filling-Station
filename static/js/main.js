document.addEventListener('DOMContentLoaded', () => {
  const escapeHtml = (value) => String(value ?? '').replace(/[&<>'"]/g, (char) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
  })[char]);
  const contactForm = document.getElementById('contact-form');
  const contactStatus = document.getElementById('form-status');

  if (contactForm && contactStatus) {
    contactForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      contactStatus.textContent = 'Sending…';
      const payload = Object.fromEntries(new FormData(contactForm).entries());
      try {
        const response = await fetch('/api/contact', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || 'Unable to send your message.');
        contactForm.reset();
        contactStatus.textContent = result.message;
      } catch (error) {
        contactStatus.textContent = error.message;
      }
    });
  }

  const dialog = document.getElementById('customer-dialog');
  const accountButton = document.getElementById('customer-account-button');
  const logoutButton = document.getElementById('customer-logout-button');
  const loginForm = document.getElementById('customer-login-form');
  const registerForm = document.getElementById('customer-register-form');
  const signedInSection = document.getElementById('customer-signed-in');
  const signedInName = document.getElementById('customer-signed-in-name');
  const accountStatus = document.getElementById('customer-account-status');
  const accountModeArea = document.querySelector('.account-mode-prompt');
  const accountTabs = document.querySelector('.account-tabs');
  const accountModeSwitch = document.getElementById('account-mode-switch');
  const accountModePrompt = document.getElementById('account-mode-prompt-text');
  const dialogTitle = document.getElementById('customer-dialog-title');
  const dialogDescription = document.getElementById('customer-dialog-description');
  const profileForm = document.getElementById('customer-profile-form');
  const profileEditButton = document.getElementById('customer-profile-edit');
  const profileSaveButton = document.getElementById('customer-profile-save');
  const profileCancelButton = document.getElementById('customer-profile-cancel');
  const profileStatus = document.getElementById('customer-profile-status');
  const profileInputs = [...profileForm.querySelectorAll('input')];
  let savedProfile = null;
  const loginTab = document.getElementById('show-login');
  const registerTab = document.getElementById('show-register');
  let customerLoggedIn = false;

  function setProfileEditing(editing) {
    profileInputs.forEach((input) => {
      input.readOnly = !editing;
    });
    profileEditButton.hidden = editing;
    profileSaveButton.hidden = !editing;
    profileCancelButton.hidden = !editing;
  }

  function showAccountTab(tab) {
    const login = tab === 'login';
    loginForm.hidden = customerLoggedIn || !login;
    registerForm.hidden = customerLoggedIn || login;
    if (accountModeArea) accountModeArea.hidden = customerLoggedIn;
    if (accountTabs) accountTabs.hidden = customerLoggedIn;
    if (dialogTitle) dialogTitle.textContent = login ? 'Welcome back' : 'Create your account';
    if (dialogDescription) {
      dialogDescription.textContent = login
        ? 'Sign in to your customer account.'
        : 'Join us for a faster, more personal experience.';
    }
    if (accountModePrompt) {
      accountModePrompt.textContent = login
        ? 'New to Milon & Brothers?'
        : 'Already have an account?';
    }
    if (accountModeSwitch) accountModeSwitch.textContent = login ? 'Create a new account' : 'Log in';
    loginTab?.classList.toggle('active', login);
    registerTab?.classList.toggle('active', !login);
    accountStatus.textContent = '';
  }

  function updateCustomerView(state) {
    customerLoggedIn = Boolean(state.logged_in);
    accountButton.textContent = 'Customer';
    accountButton.hidden = false;
    dialog?.classList.toggle('customer-dialog-logged-in', customerLoggedIn);
    if (!customerLoggedIn) {
      savedProfile = null;
      profileStatus.textContent = '';
      setProfileEditing(false);
    }

    if (!signedInSection) {
      if (logoutButton) logoutButton.hidden = !customerLoggedIn;
      showAccountTab('login');
      return;
    }

    signedInSection.hidden = !customerLoggedIn;
    if (signedInName) signedInName.textContent = state.name || 'Customer';
    if (customerLoggedIn) {
      loginForm.hidden = true;
      registerForm.hidden = true;
      if (accountModeArea) accountModeArea.hidden = true;
      if (accountTabs) accountTabs.hidden = true;
      if (dialogTitle) dialogTitle.textContent = `Welcome, ${state.name || 'Customer'}`;
      if (dialogDescription) dialogDescription.textContent = 'You are signed in to your customer account.';
      accountStatus.textContent = '';
    } else {
      showAccountTab('login');
    }
  }

  async function refreshCustomerState() {
    try {
      const response = await fetch('/api/customer/me', { credentials: 'same-origin' });
      const state = await response.json();
      if (!response.ok) throw new Error(state.error || 'Unable to load customer status.');
      updateCustomerView(state);
      if (state.logged_in) await loadCustomerPortal();
    } catch (error) {
      accountButton.textContent = 'Customer';
      accountButton.hidden = false;
      accountStatus.textContent = error.message || 'Unable to load customer status.';
    }
  }

  accountButton?.addEventListener('click', async () => {
    await refreshCustomerState();
    dialog.showModal();
  });
  document.getElementById('customer-dialog-close')?.addEventListener('click', () => dialog.close());
  accountModeSwitch?.addEventListener('click', () => {
    showAccountTab(registerForm.hidden ? 'register' : 'login');
  });
  loginTab?.addEventListener('click', () => showAccountTab('login'));
  registerTab?.addEventListener('click', () => showAccountTab('register'));

  async function submitCustomerAccount(form, url) {
    accountStatus.textContent = 'Please wait…';
    const payload = Object.fromEntries(new FormData(form).entries());
    try {
      const response = await fetch(url, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin', body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Request failed.');
      accountStatus.textContent = `Welcome, ${result.name}.`;
      form.reset();
      await refreshCustomerState();
    } catch (error) {
      accountStatus.textContent = error.message;
    }
  }

  loginForm?.addEventListener('submit', (event) => {
    event.preventDefault();
    submitCustomerAccount(loginForm, '/api/customer/login');
  });
  registerForm?.addEventListener('submit', (event) => {
    event.preventDefault();
    submitCustomerAccount(registerForm, '/api/customer/register');
  });

  logoutButton?.addEventListener('click', async () => {
    logoutButton.disabled = true;
    accountStatus.textContent = 'Signing out…';
    try {
      const response = await fetch('/api/customer/logout', { method: 'POST', credentials: 'same-origin' });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to log out.');
      await refreshCustomerState();
      accountStatus.textContent = 'You have been logged out.';
    } catch (error) {
      accountStatus.textContent = error.message || 'Unable to log out.';
    } finally {
      logoutButton.disabled = false;
    }
  });

  async function loadCustomerHistory() {
    const filter = document.getElementById('customer-history-filter');
    const params = new URLSearchParams(new FormData(filter));
    const response = await fetch(`/api/customer/history?${params}`, { credentials: 'same-origin' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Unable to load purchase history.');

    document.getElementById('customer-history-count').textContent = data.purchase_count;
    document.getElementById('customer-history-totals').innerHTML = data.lifetime_fuels.length
      ? data.lifetime_fuels.map((fuel) => `<strong>${escapeHtml(fuel.fuel_name)}: ${Number(fuel.total_quantity).toFixed(2)} ${escapeHtml(fuel.unit)}</strong>`).join('<br>')
      : 'No recorded purchases yet.';
    renderHistoryRows(data);
  }

  async function loadCustomerPortal() {
    const [profileResponse, vehiclesResponse, historyResponse, ordersResponse, fuelsResponse, reviewsResponse] = await Promise.all([
      fetch('/api/customer/profile', { credentials: 'same-origin' }),
      fetch('/api/customer/vehicles', { credentials: 'same-origin' }),
      fetch('/api/customer/history', { credentials: 'same-origin' }),
      fetch('/api/customer/orders', { credentials: 'same-origin' }),
      fetch('/api/live-fuels', { credentials: 'same-origin' }),
      fetch('/api/customer/reviews', { credentials: 'same-origin' }),
    ]);
    const responses = [profileResponse, vehiclesResponse, historyResponse, ordersResponse, fuelsResponse, reviewsResponse];
    const payloads = await Promise.all(responses.map((response) => response.json()));
    const failed = responses.findIndex((response) => !response.ok);
    if (failed >= 0) throw new Error(payloads[failed].error || 'Unable to load your customer account.');

    const [profile, vehicles, history, orders, fuelData, reviews] = payloads;
    document.getElementById('customer-profile-name').value = profile.name || '';
    document.getElementById('customer-profile-phone').value = profile.phone || '';
    document.getElementById('customer-order-phone').value = profile.phone || '';
    document.getElementById('customer-vehicles-list').innerHTML = vehicles.length
      ? vehicles.map((vehicle) => `<p><strong>${escapeHtml(vehicle.model)}</strong> — ${escapeHtml(vehicle.plate_no)}</p>`).join('')
      : '<p>No vehicles added yet.</p>';
    document.getElementById('customer-order-vehicle').innerHTML = '<option value="">No vehicle selected</option>' +
      vehicles.map((vehicle) => `<option value="${vehicle.veh_id}">${escapeHtml(vehicle.model)} — ${escapeHtml(vehicle.plate_no)}</option>`).join('');
    document.getElementById('customer-order-fuel').innerHTML = '<option value="">Select fuel type</option>' +
      fuelData.fuels.map((fuel) => `<option value="${fuel.id}">${escapeHtml(fuel.fuel_name)} — ${Number(fuel.price).toFixed(2)} Tk/${escapeHtml(fuel.unit)}</option>`).join('');

    document.getElementById('customer-history-count').textContent = history.purchase_count;
    document.getElementById('customer-history-totals').innerHTML = history.lifetime_fuels.length
      ? history.lifetime_fuels.map((fuel) => `<strong>${escapeHtml(fuel.fuel_name)}: ${Number(fuel.total_quantity).toFixed(2)} ${escapeHtml(fuel.unit)}</strong>`).join('<br>')
      : 'No recorded purchases yet.';
    renderHistoryRows(history);

    document.getElementById('customer-orders-list').innerHTML = orders.length
      ? orders.map((order) => `<article class="portal-list-item"><strong>Order #${order.order_id} · ${escapeHtml(order.fuel_name)}</strong>
          <span>${Number(order.quantity).toFixed(2)} ${escapeHtml(order.unit)} · ${Number(order.total_amount).toFixed(2)} Tk · ${escapeHtml(order.status)}</span>
          <span>${escapeHtml(order.delivery_area)} · ${escapeHtml(order.created_at)}</span></article>`).join('')
      : '<p>No delivery orders yet.</p>';
    document.getElementById('customer-reviews-list').innerHTML = reviews.length
      ? reviews.map((review) => `<article class="portal-list-item"><strong>${'★'.repeat(Number(review.rating))}</strong>
          <span>${escapeHtml(review.comment)}</span>
          <span class="review-state">${Number(review.is_approved) === 1 ? 'Published' : 'Waiting for admin approval'}</span></article>`).join('')
      : '<p>You have not submitted a review yet.</p>';
  }

  function renderHistoryRows(data) {
    const dailyTotals = new Map();
    data.daily.forEach((row) => {
      dailyTotals.set(`${row.sale_date}|${row.fuel_name}`, `${Number(row.total_quantity).toFixed(2)} ${row.unit}`);
    });
    const panel = document.getElementById('customer-history-list');
    panel.innerHTML = data.sales.length ? data.sales.map((sale) => `
      <tr><td>${escapeHtml(String(sale.sale_time).slice(0, 16))}</td><td>${escapeHtml(sale.fuel_name)}</td>
      <td>${Number(sale.liters).toFixed(2)} ${escapeHtml(sale.unit)}</td>
      <td>${escapeHtml(dailyTotals.get(String(sale.sale_time).slice(0, 10) + '|' + sale.fuel_name) || '—')}</td></tr>`).join('')
      : '<tr><td colspan="4">No purchases found for these dates.</td></tr>';
  }

  profileEditButton?.addEventListener('click', () => {
    savedProfile = Object.fromEntries(new FormData(profileForm).entries());
    profileStatus.textContent = '';
    setProfileEditing(true);
    profileInputs[0]?.focus();
  });

  profileCancelButton?.addEventListener('click', () => {
    if (savedProfile) {
      profileInputs.forEach((input) => {
        input.value = savedProfile[input.name] || '';
      });
    }
    savedProfile = null;
    profileStatus.textContent = '';
    setProfileEditing(false);
  });

  profileForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      const response = await fetch('/api/customer/profile', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin', body: JSON.stringify(Object.fromEntries(new FormData(form).entries()))
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to save profile.');
      await refreshCustomerState();
      savedProfile = null;
      setProfileEditing(false);
      profileStatus.textContent = 'Profile saved.';
    } catch (error) {
      profileStatus.textContent = error.message;
    }
  });

  document.getElementById('customer-password-form')?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const status = document.getElementById('customer-password-status');
    const submitButton = form.querySelector('button[type="submit"]');
    submitButton.disabled = true;
    status.textContent = 'Updating password…';
    try {
      const response = await fetch('/api/customer/password', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin', body: JSON.stringify(Object.fromEntries(new FormData(form).entries()))
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to change password.');
      form.reset();
      status.textContent = result.message;
    } catch (error) {
      status.textContent = error.message;
    } finally {
      submitButton.disabled = false;
    }
  });

  document.getElementById('customer-vehicle-form')?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const status = document.getElementById('customer-vehicle-status');
    try {
      const response = await fetch('/api/customer/vehicles', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin',
        body: JSON.stringify(Object.fromEntries(new FormData(form).entries()))
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to add vehicle.');
      form.reset();
      await loadCustomerPortal();
      status.textContent = 'Vehicle added.';
    } catch (error) {
      status.textContent = error.message;
    }
  });

  document.getElementById('customer-history-filter')?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('customer-history-list');
    try {
      const params = new URLSearchParams(new FormData(event.currentTarget));
      const response = await fetch(`/api/customer/history?${params}`, { credentials: 'same-origin' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Unable to filter history.');
      renderHistoryRows(data);
    } catch (error) {
      status.innerHTML = `<tr><td colspan="4">${escapeHtml(error.message)}</td></tr>`;
    }
  });
  document.getElementById('customer-history-filter')?.addEventListener('reset', () => {
    setTimeout(() => loadCustomerHistory().catch((error) => {
      document.getElementById('customer-history-list').innerHTML = `<tr><td colspan="4">${escapeHtml(error.message)}</td></tr>`;
    }), 0);
  });

  document.getElementById('customer-order-form')?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const status = document.getElementById('customer-order-status');
    try {
      const response = await fetch('/api/customer/orders', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin',
        body: JSON.stringify(Object.fromEntries(new FormData(form).entries()))
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to place order.');
      status.textContent = `Order #${result.order_id} confirmed. Total: ${Number(result.total_amount).toFixed(2)} Tk, cash on delivery.`;
      form.reset();
      await loadCustomerPortal();
    } catch (error) {
      status.textContent = error.message;
    }
  });

  document.getElementById('customer-review-form')?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const status = document.getElementById('customer-review-status');
    try {
      const response = await fetch('/api/customer/reviews', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin',
        body: JSON.stringify(Object.fromEntries(new FormData(form).entries()))
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to submit review.');
      form.reset();
      status.textContent = result.message;
      await loadCustomerPortal();
    } catch (error) {
      status.textContent = error.message;
    }
  });

  async function refreshLiveFuels() {
    try {
      const response = await fetch('/api/live-fuels', { credentials: 'same-origin' });
      if (!response.ok) return;
      const data = await response.json();
      const priceCard = document.getElementById('prices');
      if (priceCard) {
        const existingRows = priceCard.querySelectorAll('.price-row');
        existingRows.forEach((row) => row.remove());
        data.fuels.forEach((fuel) => {
          const row = document.createElement('div');
          row.className = 'price-row';
          row.innerHTML = `<span>${fuel.fuel_name}</span><strong>${Number(fuel.price).toFixed(2)} Tk</strong>`;
          priceCard.appendChild(row);
        });
      }

    } catch (_) {}
  }

  refreshCustomerState();
  refreshLiveFuels();
  window.setInterval(refreshLiveFuels, 30000);
});
