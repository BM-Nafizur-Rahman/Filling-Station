document.addEventListener('DOMContentLoaded', () => {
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
  const accountStatus = document.getElementById('customer-account-status');
  const loginTab = document.getElementById('show-login');
  const registerTab = document.getElementById('show-register');

  function showAccountTab(tab) {
    const login = tab === 'login';
    loginForm.hidden = !login;
    registerForm.hidden = login;
    loginTab.classList.toggle('active', login);
    registerTab.classList.toggle('active', !login);
    accountStatus.textContent = '';
  }

  async function refreshCustomerState() {
    try {
      const response = await fetch('/api/customer/me', { credentials: 'same-origin' });
      const state = await response.json();
      if (state.logged_in) {
        accountButton.textContent = state.name;
        accountButton.hidden = true;
        logoutButton.hidden = false;
      } else {
        accountButton.textContent = 'Customer Login';
        accountButton.hidden = false;
        logoutButton.hidden = true;
      }
    } catch (_) {
      accountButton.hidden = false;
      logoutButton.hidden = true;
    }
  }

  accountButton?.addEventListener('click', () => dialog.showModal());
  document.getElementById('customer-dialog-close')?.addEventListener('click', () => dialog.close());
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
      setTimeout(() => dialog.close(), 700);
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
    await fetch('/api/customer/logout', { method: 'POST', credentials: 'same-origin' });
    await refreshCustomerState();
  });

  const feedbackForm = document.getElementById('feedback-form');
  feedbackForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('feedback-status');
    const payload = Object.fromEntries(new FormData(feedbackForm).entries());
    try {
      const response = await fetch('/api/feedback', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin', body: JSON.stringify(payload)
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Unable to submit feedback.');
      feedbackForm.reset();
      status.textContent = result.message;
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

      const stockArea = document.getElementById('live-stock');
      if (stockArea) {
        stockArea.innerHTML = data.stock.map((item) => {
          const capacity = Number(item.capacity || 0);
          const level = Number(item.level || 0);
          const percentage = capacity ? Math.round((level / capacity) * 100) : 0;
          return `<article class="live-stock-card"><div><strong>${item.fuel_name}</strong><span>${percentage}% available</span></div><div class="stock-bar"><span style="width:${Math.min(percentage, 100)}%"></span></div></article>`;
        }).join('');
      }
    } catch (_) {}
  }

  refreshCustomerState();
  refreshLiveFuels();
  window.setInterval(refreshLiveFuels, 30000);
});
