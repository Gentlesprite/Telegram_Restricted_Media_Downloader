document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('article a[href^="http"]').forEach(function (a) {
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
  });
});
