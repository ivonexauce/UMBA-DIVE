/* UMBA DIVE site interactions: accessible mobile navigation and docs search.
   Loaded as an external file (defer) so the site works under a strict
   Content-Security-Policy with script-src 'self'. */
(function () {
  'use strict';

  var btn = document.getElementById('menu-btn');
  var nav = document.getElementById('main-nav');

  if (btn && nav) {
    var desktop = window.matchMedia('(min-width: 721px)');

    function firstFocusable() {
      return nav.querySelector('a[href], button, [tabindex]:not([tabindex="-1"])');
    }

    function setOpen(open, returnFocus) {
      nav.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      btn.setAttribute('aria-label', open ? 'Close navigation menu' : 'Open navigation menu');
      if (!open) {
        if (returnFocus) {
          btn.focus();
        } else if (nav.contains(document.activeElement)) {
          btn.focus();
        }
      }
    }

    function isOpen() {
      return nav.classList.contains('open');
    }

    btn.addEventListener('click', function () {
      setOpen(!isOpen(), false);
      if (isOpen()) {
        var target = firstFocusable();
        if (target) {
          target.focus();
        }
      }
    });

    nav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        setOpen(false, false);
      });
    });

    document.addEventListener('keydown', function (event) {
      if ((event.key === 'Escape' || event.key === 'Esc') && isOpen()) {
        event.preventDefault();
        setOpen(false, true);
      }
    });

    document.addEventListener('click', function (event) {
      if (isOpen() && !nav.contains(event.target) && !btn.contains(event.target)) {
        setOpen(false, false);
      }
    });

    var closeOnDesktop = function (event) {
      if (event.matches) {
        setOpen(false, false);
      }
    };
    if (desktop.addEventListener) {
      desktop.addEventListener('change', closeOnDesktop);
    } else if (desktop.addListener) {
      desktop.addListener(closeOnDesktop);
    }
  }

  // Simple client-side search over guide titles and descriptions.
  var input = document.getElementById('doc-search');
  var items = document.querySelectorAll('.doc-list li');
  if (input && items.length) {
    input.addEventListener('input', function () {
      var query = input.value.toLowerCase().trim();
      items.forEach(function (item) {
        var text = (item.textContent || '').toLowerCase();
        item.style.display = !query || text.indexOf(query) >= 0 ? 'block' : 'none';
      });
    });
  }
})();
