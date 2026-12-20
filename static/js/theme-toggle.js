(() => {
  const storageKey = 'fuelstation-theme';
  const savedTheme = localStorage.getItem(storageKey);

  function applyTheme(theme) {
    const isDark = theme === 'dark';
    document.body.dataset.theme = isDark ? 'dark' : 'light';
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
      button.setAttribute('aria-label', `Switch to ${isDark ? 'light' : 'dark'} mode`);
      button.setAttribute('aria-pressed', String(isDark));
    });
  }

  applyTheme(savedTheme === 'dark' ? 'dark' : 'light');

  document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
    button.addEventListener('click', () => {
      const nextTheme = document.body.dataset.theme === 'dark' ? 'light' : 'dark';
      localStorage.setItem(storageKey, nextTheme);
      applyTheme(nextTheme);
    });
  });

  window.addEventListener('storage', (event) => {
    if (event.key === storageKey) {
      applyTheme(event.newValue === 'dark' ? 'dark' : 'light');
    }
  });
})();
