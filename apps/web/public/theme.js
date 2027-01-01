// Runs before the first paint so that a stored theme does not flash.
try {
  const stored = localStorage.getItem('theme');
  if (stored === 'light' || stored === 'dark') document.documentElement.dataset.theme = stored;
} catch {
  // Storage can be blocked; the system theme applies.
}
