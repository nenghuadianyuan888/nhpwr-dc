(function () {
  var hdr = document.getElementById('hdr');
  var burger = document.getElementById('burger');
  if (burger) burger.addEventListener('click', function () { hdr.classList.toggle('open'); });
  document.addEventListener('click', function (e) {
    if (hdr && !hdr.contains(e.target)) hdr.classList.remove('open');
    var pop = document.getElementById('qrPop');
    if (pop && pop.classList.contains('on') && !pop.contains(e.target) && !(e.target.closest && e.target.closest('[data-qr]'))) {
      pop.classList.remove('on');
    }
  });
  document.querySelectorAll('[data-qr]').forEach(function (b) {
    b.addEventListener('click', function () {
      var pop = document.getElementById('qrPop');
      if (!pop) return;
      var r = b.getBoundingClientRect();
      pop.classList.toggle('on');
      if (pop.classList.contains('on')) {
        pop.style.top = Math.max(80, r.top - 40) + 'px';
      }
    });
  });
  document.querySelectorAll('[data-top]').forEach(function (b) {
    b.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
  });
  // 复制公众号/联络方式
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var t = b.getAttribute('data-copy');
      if (navigator.clipboard) navigator.clipboard.writeText(t);
      var old = b.textContent; b.textContent = '已复制'; setTimeout(function () { b.textContent = old; }, 1200);
    });
  });
})();
