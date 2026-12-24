// Language, currency, brochure and sharing on the project pages. Language and currency are shared with the homepage.
{
  const $ = id => document.getElementById(id), root = document.documentElement, words = JSON.parse($('words').textContent);
  const sel = $('lang'), cur = $('cur'), blang = $('blang'), pdf = $('pdf'), rate = $('rate');
  const read = k => { try { return localStorage.getItem(k); } catch (e) {} }, save = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };

  // Prices are kept in AED. The dirham is fixed to the dollar; the euro rate is refreshed below.
  const per = {AED: 1, USD: 1 / 3.6725, EUR: 1 / 3.92};
  let day = '2026-12-24', asked = false, picked = false;
  const money = () => {
    const c = cur.value, off = c === 'AED', l = root.lang;
    document.querySelectorAll('[data-aed]').forEach(e => {
      const aed = 'AED ' + (+e.dataset.aed).toLocaleString('en-US'), v = e.dataset.aed * per[c], step = 10 ** (Math.floor(Math.log10(v)) - 3);
      e.textContent = off ? aed : `${c} ${(Math.round(v / step) * step).toLocaleString('en-US')}`;
      e.nextElementSibling.firstChild.textContent = off ? '' : aed;
    });
    if (rate) {
      rate.hidden = off;
      const loc = {en: 'en-GB', pt: 'pt-BR', ar: 'ar-AE-u-nu-latn', hi: 'hi-u-nu-latn'}[l] || l;
      rate.lastChild.textContent = `1 ${c} = ${(1 / per[c]).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 4})} AED` + (c === 'EUR' ? ' · ' + new Intl.DateTimeFormat(loc, {dateStyle: 'long', timeZone: 'UTC'}).format(new Date(day)) : '');
    }
    if (c === 'EUR' && rate && !asked) {
      asked = true;
      fetch('https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/aed.min.json').then(r => { if (!r.ok) throw r.status; return r.json(); }).then(d => {
        // Ignore anything that is not a believable euro rate
        if (!(d.aed.eur > .15 && d.aed.eur < .4) || !/^\d{4}-\d\d-\d\d$/.test(d.date)) return;
        per.EUR = d.aed.eur; day = d.date; money();
      }).catch(() => {});
    }
  };
  // The brochure follows the language of the page until the visitor picks another one
  const file = () => {
    if (!picked) blang.value = root.lang;
    pdf.href = pdf.dataset.base + (blang.value === 'en' ? '' : '-' + blang.value) + '.pdf';
    pdf.hreflang = blang.value;
  };
  const set = l => {
    if (!words[l]) l = 'en';
    document.querySelectorAll('[data-t]').forEach(e => { e.textContent = words[l][e.dataset.t]; });
    root.lang = l; root.dir = l === 'ar' ? 'rtl' : 'ltr'; sel.value = l;
    cur.setAttribute('aria-label', words[l].cur);
    money(); file();
  };
  if (per[read('currency')]) cur.value = read('currency'); else cur.value = 'AED';
  set(new URLSearchParams(location.search).get('lang') || read('lang') || (navigator.languages || [navigator.language || 'en']).map(x => x.slice(0, 2).toLowerCase()).find(x => words[x]));
  sel.addEventListener('change', () => { set(sel.value); save('lang', sel.value); });
  cur.addEventListener('change', () => { save('currency', cur.value); money(); });
  blang.addEventListener('change', () => { picked = true; file(); });

  const share = $('share');
  if (navigator.share) {
    share.hidden = false;
    share.addEventListener('click', () => navigator.share({title: document.title, url: document.querySelector('link[rel=canonical]').href}).catch(() => {}));
  }
}
