async function loadAdminData() {
  const settingsPanel = document.getElementById('settings-panel');
  const fuelPanel = document.getElementById('fuel-panel');

  if (!settingsPanel || !fuelPanel) {
    return;
  }

  try {
    const [settingsRes, fuelRes] = await Promise.all([
      fetch('/admin/api/settings', { credentials: 'same-origin' }),
      fetch('/admin/api/fuel-prices', { credentials: 'same-origin' }),
    ]);

    const settings = settingsRes.ok ? await settingsRes.json() : {};
    const fuels = fuelRes.ok ? await fuelRes.json() : [];

    settingsPanel.innerHTML = `
      <p><strong>Name:</strong> ${settings.station_name || 'Not set'}</p>
      <p><strong>Phone:</strong> ${settings.phone || 'Not set'}</p>
      <p><strong>Email:</strong> ${settings.email || 'Not set'}</p>
      <p><strong>Address:</strong> ${settings.address || 'Not set'}</p>
      <p><strong>Hours:</strong> ${settings.open_hours || 'Not set'}</p>
    `;

    fuelPanel.innerHTML = fuels.length
      ? fuels
          .map(
            (fuel) => `
              <p><strong>${fuel.fuel_name}</strong>: ${Number(fuel.price).toFixed(2)} Tk</p>
            `
          )
          .join('')
      : '<p>No fuel prices available.</p>';
  } catch (error) {
    settingsPanel.textContent = 'Unable to load settings.';
    fuelPanel.textContent = 'Unable to load fuel prices.';
  }
}

loadAdminData();
