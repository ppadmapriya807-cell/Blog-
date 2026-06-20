/* =====================================================================
   InsightHub — main.js
   Shared interactivity: navbar scroll state, mobile drawer, user menu
   dropdown, toast notifications, search autosuggest, like/bookmark
   AJAX toggles, confirm modals.
   ===================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  initNavbarScroll();
  initMobileDrawer();
  initUserMenu();
  initToasts();
  initSearchSuggestions();
  initLikeButtons();
  initBookmarkButtons();
  initConfirmModals();
  initReadingProgress();
});

/* --- Navbar gains a soft shadow once the page scrolls ------------------- */
function initNavbarScroll() {
  const navbar = document.querySelector('.navbar');
  if (!navbar) return;
  const onScroll = () => navbar.classList.toggle('is-scrolled', window.scrollY > 8);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });
}

/* --- Mobile drawer -------------------------------------------------------- */
function initMobileDrawer() {
  const toggle = document.querySelector('.mobile-toggle');
  const drawer = document.querySelector('.mobile-drawer');
  if (!toggle || !drawer) return;

  const open = () => drawer.classList.add('is-open');
  const close = () => drawer.classList.remove('is-open');

  toggle.addEventListener('click', open);
  drawer.querySelector('.mobile-drawer__backdrop')?.addEventListener('click', close);
  drawer.querySelector('.mobile-drawer__close')?.addEventListener('click', close);
}

/* --- User avatar dropdown ------------------------------------------------- */
function initUserMenu() {
  const menu = document.querySelector('.user-menu');
  if (!menu) return;
  const trigger = menu.querySelector('.user-menu__trigger');

  trigger?.addEventListener('click', (e) => {
    e.stopPropagation();
    menu.classList.toggle('is-open');
  });

  document.addEventListener('click', (e) => {
    if (!menu.contains(e.target)) menu.classList.remove('is-open');
  });
}

/* --- Toast notifications --------------------------------------------------- */
function ensureToastStack() {
  let stack = document.querySelector('.toast-stack');
  if (!stack) {
    stack = document.createElement('div');
    stack.className = 'toast-stack';
    document.body.appendChild(stack);
  }
  return stack;
}

const TOAST_ICONS = {
  success: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M8.5 12.5l2.2 2.2L16 9.5"/></svg>',
  error: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/></svg>',
  info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 8h.01M11 12h1v4h1"/></svg>',
};

function showToast(message, category = 'info', duration = 4200) {
  const stack = ensureToastStack();
  const toast = document.createElement('div');
  toast.className = `toast toast--${category}`;
  toast.innerHTML = `
    <span class="toast__icon" style="color:${category === 'success' ? '#2F9E55' : category === 'error' ? '#C0463B' : '#4F709C'}">
      ${TOAST_ICONS[category] || TOAST_ICONS.info}
    </span>
    <span>${message}</span>
    <button class="toast__close" aria-label="Dismiss">
      <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 6l12 12M18 6L6 18"/></svg>
    </button>
  `;
  stack.appendChild(toast);

  const remove = () => {
    toast.classList.add('is-leaving');
    setTimeout(() => toast.remove(), 220);
  };
  toast.querySelector('.toast__close').addEventListener('click', remove);
  setTimeout(remove, duration);
}
window.showToast = showToast;

function initToasts() {
  // Flask flash messages are rendered server-side as data attributes
  // on a hidden container; pick them up and show as toasts.
  document.querySelectorAll('[data-flash]').forEach((el) => {
    showToast(el.dataset.flash, el.dataset.category || 'info');
  });
}

/* --- Search autosuggest --------------------------------------------------- */
function initSearchSuggestions() {
  const input = document.querySelector('.navbar__search input');
  const dropdown = document.querySelector('.search-suggestions');
  if (!input || !dropdown) return;

  let timer = null;

  input.addEventListener('input', () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (q.length < 2) {
      dropdown.classList.remove('is-open');
      return;
    }
    timer = setTimeout(() => fetchSuggestions(q, dropdown), 220);
  });

  document.addEventListener('click', (e) => {
    if (!dropdown.contains(e.target) && e.target !== input) dropdown.classList.remove('is-open');
  });
}

async function fetchSuggestions(query, dropdown) {
  try {
    const res = await fetch(`/api/search-suggestions?q=${encodeURIComponent(query)}`);
    const data = await res.json();
    const hasResults = data.posts.length || data.authors.length || data.categories.length;

    if (!hasResults) {
      dropdown.innerHTML = `<div class="search-suggestions__empty">No matches yet — try a different term.</div>`;
      dropdown.classList.add('is-open');
      return;
    }

    let html = '';
    if (data.posts.length) {
      html += `<div class="search-suggestions__group-label">Articles</div>`;
      data.posts.forEach((p) => {
        html += `<a class="search-suggestions__item" href="/blog/${p.slug}">
          <img src="${p.image || 'https://picsum.photos/seed/' + p.slug + '/64'}" alt="">
          <span>${p.title}</span>
        </a>`;
      });
    }
    if (data.authors.length) {
      html += `<div class="search-suggestions__group-label">Authors</div>`;
      data.authors.forEach((a) => {
        html += `<a class="search-suggestions__item" href="/author/${a.username}">
          <img src="${a.avatar || 'https://i.pravatar.cc/64?u=' + a.username}" alt="">
          <span>${a.name}</span>
        </a>`;
      });
    }
    if (data.categories.length) {
      html += `<div class="search-suggestions__group-label">Categories</div>`;
      data.categories.forEach((c) => {
        html += `<a class="search-suggestions__item" href="/blog?category=${c.slug}">
          <span>${c.name}</span>
        </a>`;
      });
    }
    dropdown.innerHTML = html;
    dropdown.classList.add('is-open');
  } catch (err) {
    dropdown.classList.remove('is-open');
  }
}

/* --- Like toggles (post + comment) ------------------------------------------ */
function initLikeButtons() {
  document.querySelectorAll('[data-like-url]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        const res = await fetch(btn.dataset.likeUrl, { method: 'POST' });
        if (res.status === 401 || res.redirected) {
          showToast('Please log in to like this.', 'info');
          return;
        }
        const data = await res.json();
        btn.classList.toggle('is-liked', data.liked);
        const countEl = btn.querySelector('[data-like-count]');
        if (countEl) countEl.textContent = data.likes_count;
      } catch (err) {
        showToast('Something went wrong. Please try again.', 'error');
      }
    });
  });
}

/* --- Bookmark toggles -------------------------------------------------------- */
function initBookmarkButtons() {
  document.querySelectorAll('[data-bookmark-url]').forEach((btn) => {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      try {
        const res = await fetch(btn.dataset.bookmarkUrl, { method: 'POST' });
        if (res.status === 401 || res.redirected) {
          showToast('Please log in to save articles.', 'info');
          return;
        }
        const data = await res.json();
        btn.classList.toggle('is-active', data.bookmarked);
        showToast(data.bookmarked ? 'Saved to your bookmarks.' : 'Removed from bookmarks.', 'success');
      } catch (err) {
        showToast('Something went wrong. Please try again.', 'error');
      }
    });
  });
}

/* --- Confirm modals (delete post / comment / etc.) ---------------------------- */
function initConfirmModals() {
  document.querySelectorAll('[data-confirm-form]').forEach((form) => {
    form.addEventListener('submit', (e) => {
      const message = form.dataset.confirmForm;
      const overlay = document.querySelector('.modal-overlay[data-shared-confirm]');
      if (!overlay) return; // no modal markup present, allow default submit
      e.preventDefault();
      overlay.querySelector('[data-confirm-message]').textContent = message;
      overlay.classList.add('is-open');
      overlay.querySelector('[data-confirm-yes]').onclick = () => form.submit();
      overlay.querySelector('[data-confirm-no]').onclick = () => overlay.classList.remove('is-open');
    });
  });
}

/* --- Reading progress bar (article pages) ------------------------------------- */
function initReadingProgress() {
  const bar = document.querySelector('.reading-progress');
  const article = document.querySelector('.article-body');
  if (!bar || !article) return;

  const update = () => {
    const total = article.offsetTop + article.offsetHeight - window.innerHeight;
    const current = Math.max(0, window.scrollY - article.offsetTop + 200);
    const pct = Math.min(100, Math.max(0, (current / total) * 100));
    bar.style.width = `${pct}%`;
  };
  update();
  window.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
}
