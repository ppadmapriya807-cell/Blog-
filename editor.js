/* =====================================================================
   InsightHub — editor.js
   A lightweight contenteditable rich text editor: headings, bold/italic,
   lists, blockquote, code block, links, and image uploads. Keeps a
   hidden <textarea name="content"> in sync so the Flask form posts
   plain HTML — no external editor dependency required.
   ===================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  const canvas = document.querySelector('.editor-canvas');
  const hiddenInput = document.querySelector('#content-hidden-input');
  const toolbar = document.querySelector('.editor-toolbar');
  if (!canvas || !hiddenInput) return;

  // Restore any previously-entered content (e.g. on validation re-render)
  if (hiddenInput.value) {
    canvas.innerHTML = hiddenInput.value;
  }

  const sync = () => { hiddenInput.value = canvas.innerHTML; };
  canvas.addEventListener('input', sync);
  sync();

  toolbar?.querySelectorAll('[data-cmd]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      canvas.focus();
      const cmd = btn.dataset.cmd;
      const value = btn.dataset.value || null;

      if (cmd === 'createLink') {
        const url = window.prompt('Paste a URL:');
        if (!url) return;
        document.execCommand('createLink', false, url);
      } else if (cmd === 'formatBlock') {
        document.execCommand('formatBlock', false, value);
      } else if (cmd === 'insertCodeBlock') {
        document.execCommand('formatBlock', false, 'pre');
      } else {
        document.execCommand(cmd, false, value);
      }
      sync();
    });
  });

  // --- Inline image upload --------------------------------------------------
  const imageInput = document.querySelector('#editor-image-upload');
  const imageBtn = document.querySelector('[data-cmd="insertImagePrompt"]');

  imageBtn?.addEventListener('click', (e) => {
    e.preventDefault();
    imageInput?.click();
  });

  imageInput?.addEventListener('change', async () => {
    const file = imageInput.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('image', file);

    try {
      const res = await fetch('/blog/editor/upload-image', { method: 'POST', body: formData });
      const data = await res.json();
      if (data.url) {
        canvas.focus();
        document.execCommand('insertImage', false, data.url);
        sync();
        window.showToast?.('Image inserted.', 'success');
      } else {
        window.showToast?.(data.error || 'Upload failed.', 'error');
      }
    } catch (err) {
      window.showToast?.('Could not upload image. Please try again.', 'error');
    }
    imageInput.value = '';
  });

  // --- Featured image drag & drop / preview -----------------------------------
  const dropzone = document.querySelector('.featured-image-drop');
  const featuredInput = document.querySelector('#featured-image-input');
  const previewWrap = document.querySelector('.featured-image-preview');

  if (dropzone && featuredInput) {
    dropzone.addEventListener('click', () => featuredInput.click());

    ['dragenter', 'dragover'].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.add('is-dragover'); })
    );
    ['dragleave', 'drop'].forEach((evt) =>
      dropzone.addEventListener(evt, (e) => { e.preventDefault(); dropzone.classList.remove('is-dragover'); })
    );
    dropzone.addEventListener('drop', (e) => {
      if (e.dataTransfer.files.length) {
        featuredInput.files = e.dataTransfer.files;
        previewFeaturedImage();
      }
    });
    featuredInput.addEventListener('change', previewFeaturedImage);
  }

  function previewFeaturedImage() {
    const file = featuredInput.files[0];
    if (!file || !previewWrap) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      dropzone.style.display = 'none';
      previewWrap.style.display = 'block';
      previewWrap.querySelector('img').src = e.target.result;
    };
    reader.readAsDataURL(file);
  }

  document.querySelector('.featured-image-preview__remove')?.addEventListener('click', () => {
    featuredInput.value = '';
    previewWrap.style.display = 'none';
    dropzone.style.display = 'block';
  });

  // --- Tag input (comma-separated chips) ---------------------------------------
  const tagsHidden = document.querySelector('#tags-hidden-input');
  const tagsDisplay = document.querySelector('.tags-input-display');
  const tagsField = document.querySelector('.tags-input-field');
  let currentTags = (tagsHidden?.value || '').split(',').map((t) => t.trim()).filter(Boolean);

  function renderTags() {
    if (!tagsDisplay) return;
    tagsDisplay.innerHTML = currentTags.map((t, i) => `
      <span class="chip" style="padding:6px 12px;">
        ${t}
        <button type="button" data-remove-tag="${i}" style="background:none;border:none;color:var(--slate-faint);margin-left:4px;">×</button>
      </span>
    `).join('');
    tagsHidden.value = currentTags.join(', ');
    tagsDisplay.querySelectorAll('[data-remove-tag]').forEach((b) => {
      b.addEventListener('click', () => {
        currentTags.splice(Number(b.dataset.removeTag), 1);
        renderTags();
      });
    });
  }

  tagsField?.addEventListener('keydown', (e) => {
    if ((e.key === 'Enter' || e.key === ',') && tagsField.value.trim()) {
      e.preventDefault();
      const val = tagsField.value.replace(',', '').trim();
      if (val && !currentTags.includes(val) && currentTags.length < 8) currentTags.push(val);
      tagsField.value = '';
      renderTags();
    }
  });

  renderTags();

  // --- Word count / save state indicator ----------------------------------------
  const wordCountEl = document.querySelector('[data-word-count]');
  if (wordCountEl) {
    const updateCount = () => {
      const text = canvas.innerText.trim();
      const words = text ? text.split(/\s+/).length : 0;
      wordCountEl.textContent = `${words} words · ${Math.max(1, Math.ceil(words / 200))} min read`;
    };
    canvas.addEventListener('input', updateCount);
    updateCount();
  }
});
