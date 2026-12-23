let noticeTimer;
function notify(message, copyValue) {
    const box = document.querySelector('#feedback');
    box.textContent = message;
    box.hidden = false;
    clearTimeout(noticeTimer);
    if (copyValue) {
        const input = document.createElement('input');
        input.value = copyValue;
        input.readOnly = true;
        box.append(input);
        input.select();
        input.addEventListener('blur', () => box.hidden = true);
    } else {
        noticeTimer = setTimeout(() => box.hidden = true, 2800);
    }
}

async function post(url, data = {}) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {'X-CSRFToken': document.querySelector('#token input').value},
        body: new URLSearchParams(data)
    });
    if (response.redirected) {
        location.assign(response.url);
        throw Error('Войдите в аккаунт.');
    }
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw Error(result.error || 'Не удалось сохранить. Обновите страницу.');
    return result;
}

document.addEventListener('click', async event => {
    const menu = document.querySelector('.menu');
    if (menu && !menu.contains(event.target)) menu.open = false;
    const button = event.target.closest('[data-action],[data-favorite],[data-share]');
    if (!button) return;
    if (button.hasAttribute('data-share')) {
        const link = location.origin + location.pathname;
        try {
            await navigator.clipboard.writeText(link);
            notify('Ссылка скопирована');
        } catch {
            notify('Скопируйте ссылку', link);
        }
        return;
    }
    if (button.dataset.confirm && !confirm(button.dataset.confirm)) return;
    button.disabled = true;
    try {
        if (button.dataset.favorite) {
            const {favorited} = await post(button.dataset.favorite);
            button.setAttribute('aria-pressed', String(favorited));
            button.setAttribute('aria-label', favorited ? 'Убрать из избранного' : 'Добавить в избранное');
            if (!favorited && button.closest('[data-favorites]')) location.reload();
            else notify(favorited ? 'Добавлено в избранное' : 'Удалено из избранного');
        } else {
            await post(button.dataset.action);
            location.reload();
        }
    } catch (error) {
        notify(error.message);
    } finally {
        button.disabled = false;
    }
});
