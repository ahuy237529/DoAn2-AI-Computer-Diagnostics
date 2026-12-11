(() => {
    const scroll = document.getElementById('cw-scroll');
    const form = document.getElementById('chat-form');
    const input = document.getElementById('id_message');
    if (scroll && !new URLSearchParams(location.search).has('page') && document.getElementById('latest-turn')) requestAnimationFrame(() => document.getElementById('latest-turn').scrollIntoView({
        block: 'start'
    }));
    if (input) {
        input.rows = 2;
        input.placeholder = 'Nhập câu hỏi hoặc kết quả vừa kiểm tra…';
    }
    if (form && input) input.addEventListener('keydown', e => {
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && !e.isComposing && !document.getElementById('chat-submit')?.disabled) {
            e.preventDefault();
            form.requestSubmit();
        }
    });
    window.addEventListener('pageshow', e => {
        if (e.persisted) {
            const b = document.getElementById('chat-submit');
            if (b) {
                b.disabled = false;
                b.textContent = 'Gửi ↑';
            }
        }
    });
})();

(() => {
    const form = document.getElementById('quick-composer');
    if (!form) return;
    const input = form.querySelector('textarea[name="message"]');
    const send = document.getElementById('quick-send');
    const status = document.getElementById('quick-wait');
    document.querySelectorAll('[data-topic]').forEach(button => button.addEventListener('click', () => {
        input.value = button.dataset.topic;
        input.focus();
    }));
    input.addEventListener('keydown', event => {
        if ((event.ctrlKey || event.metaKey) && event.key === 'Enter' && !event.isComposing && !send.disabled) {
            event.preventDefault();
            form.requestSubmit();
        }
    });
    form.addEventListener('submit', () => {
        send.disabled = true;
        send.textContent = 'Đang xử lý…';
        status.textContent = 'Đang tra cứu và phân tích câu hỏi. Vui lòng không gửi lại.';
    });
    window.addEventListener('pageshow', () => {
        send.disabled = false;
        send.textContent = 'Gửi câu hỏi ↑';
    });
})();