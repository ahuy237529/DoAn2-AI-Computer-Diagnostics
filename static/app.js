(() => {
    const toggle = document.querySelector('.menu-toggle');
    const overlay = document.querySelector('.nav-overlay');
    const closeMenu = () => {
        document.body.classList.remove('nav-open');
        toggle?.setAttribute('aria-expanded', 'false');
        if (overlay) overlay.hidden = true;
    };
    toggle?.addEventListener('click', () => {
        const open = !document.body.classList.contains('nav-open');
        document.body.classList.toggle('nav-open', open);
        toggle.setAttribute('aria-expanded', String(open));
        overlay.hidden = !open;
    });
    overlay?.addEventListener('click', closeMenu);
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            closeMenu();
            toggle?.focus();
        }
    });
    const upload = document.querySelector('#id_image'),
        preview = document.querySelector('#image-preview');
    let objectUrl;
    const clearPreview = () => {
        if (objectUrl) URL.revokeObjectURL(objectUrl);
        objectUrl = null;
        if (preview) preview.hidden = true;
    };
    upload?.addEventListener('change', () => {
        clearPreview();
        const file = upload.files[0];
        if (!file || !preview) return;
        if (!['image/jpeg', 'image/png'].includes(file.type) || file.size > 5 * 1024 * 1024) return;
        objectUrl = URL.createObjectURL(file);
        preview.querySelector('img').src = objectUrl;
        preview.hidden = false;
    });
    document.querySelector('#remove-image')?.addEventListener('click', () => {
        upload.value = '';
        clearPreview();
        upload.focus();
    });
    document.querySelector('#chat-form')?.addEventListener('submit', () => {
        const button = document.querySelector('#chat-submit');
        if (button) {
            button.disabled = true;
            button.textContent = 'Đang xử lý…';
        }
        const status = document.querySelector('#chat-wait');
        if (status) status.textContent = 'Đang tìm hướng dẫn. Lần nạp mô hình local đầu tiên có thể chậm, vui lòng chờ.';
    });
    document.querySelectorAll('[data-confirm]').forEach(form => form.addEventListener('submit', event => {
        if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    }));
    document.querySelectorAll('[data-reply]').forEach(button => button.addEventListener('click', () => {
        const input = document.querySelector('#id_message');
        if (input) {
            input.value = button.dataset.reply;
            input.focus();
            input.scrollIntoView({
                block: 'center',
                behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
            });
        }
    }));
    const invalid = document.querySelector('[aria-invalid="true"]');
    if (invalid) invalid.focus();
})();