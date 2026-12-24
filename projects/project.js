// Language and sharing on the project pages. The choice is shared with the homepage.
{
  const root = document.documentElement, words = JSON.parse(document.getElementById('words').textContent), sel = document.getElementById('lang');
  const set = l => {
    if (!words[l]) l = 'en';
    document.querySelectorAll('[data-t]').forEach(e => { e.textContent = words[l][e.dataset.t]; });
    root.lang = l; root.dir = l === 'ar' ? 'rtl' : 'ltr'; sel.value = l;
  };
  let l = new URLSearchParams(location.search).get('lang');
  try { l = l || localStorage.getItem('lang'); } catch (e) {}
  l = l || (navigator.languages || [navigator.language || 'en']).map(x => x.slice(0, 2).toLowerCase()).find(x => words[x]);
  set(l);
  sel.addEventListener('change', () => { set(sel.value); try { localStorage.setItem('lang', sel.value); } catch (e) {} });
  const share = document.getElementById('share');
  if (navigator.share) {
    share.hidden = false;
    share.addEventListener('click', () => navigator.share({title: document.title, url: document.querySelector('link[rel=canonical]').href}).catch(() => {}));
  }
}
