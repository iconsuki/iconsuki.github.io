// Shows how many times an article has been viewed, beside its date, once the
// total reaches the minimum set in content/articles.json ("min_shown").
// Below the minimum, or if the count cannot be read, the page shows nothing.
(function () {
  var s = document.currentScript;
  var el = document.getElementById('views');
  if (!s || !el || !window.fetch) return;
  var min = parseInt(s.getAttribute('data-min'), 10);
  if (!(min >= 0)) return;
  var url = s.getAttribute('data-counter') + encodeURIComponent(s.getAttribute('data-path')) + '.json';
  fetch(url)
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) {
      // The count arrives as text with thousands separators, e.g. "1,204".
      var n = d ? parseInt(String(d.count).replace(/\D/g, ''), 10) : NaN;
      if (!(n >= min) || n < 1) return;
      var lead = el.previousSibling ? ' \u00B7 ' : '';
      el.textContent = lead + n.toLocaleString('en-US') + (n === 1 ? ' view' : ' views');
      el.hidden = false;
    })
    .catch(function () {});
})();
