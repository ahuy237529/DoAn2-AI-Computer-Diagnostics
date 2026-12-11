(() => {
    const add = document.querySelector('#add-device');
    document.querySelector('[data-open-device]')?.addEventListener('click', () => {
        if (add) {
            add.open = true;
            add.querySelector('input:not([type=hidden])')?.focus();
        }
    });
    const search = document.querySelector('[data-device-search]');
    const input = document.querySelector('#device-search');
    if (!search || !input) return;
    const cards = [...document.querySelectorAll('[data-device-card]')];
    const empty = document.querySelector('[data-device-empty]');
    const count = document.querySelector('[data-device-count]');
    const normalize = value => value.toLocaleLowerCase('vi').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd');
    const update = () => {
        const query = normalize(input.value.trim());
        let visible = 0;
        cards.forEach(card => {
            const match = normalize(card.querySelector('[data-device-text]').textContent).includes(query);
            card.hidden = !match;
            if (match) visible++;
        });
        count.textContent = `${visible}/${cards.length} thiết bị`;
        empty.hidden = visible !== 0;
    };
    search.hidden = false;
    input.addEventListener('input', update);
    update();
})();