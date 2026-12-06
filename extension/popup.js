const box = document.getElementById('enabled');
chrome.storage.local.get({ enabled: true }).then(({ enabled }) => (box.checked = enabled !== false));
box.addEventListener('change', () => chrome.storage.local.set({ enabled: box.checked }));
