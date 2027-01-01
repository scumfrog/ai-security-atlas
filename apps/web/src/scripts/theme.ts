const root = document.documentElement;
const button = document.querySelector<HTMLButtonElement>('[data-theme-toggle]');
const prefersDark = matchMedia('(prefers-color-scheme: dark)');

const isDark = (): boolean =>
  root.dataset['theme'] ? root.dataset['theme'] === 'dark' : prefersDark.matches;

if (button) {
  const describe = () => {
    button.textContent = isDark() ? 'Light theme' : 'Dark theme';
  };
  button.hidden = false;
  describe();
  prefersDark.addEventListener('change', describe);
  button.addEventListener('click', () => {
    const theme = isDark() ? 'light' : 'dark';
    root.dataset['theme'] = theme;
    try {
      localStorage.setItem('theme', theme);
    } catch {
      // Without storage the choice lasts until the page is closed.
    }
    describe();
  });
}

export {};
