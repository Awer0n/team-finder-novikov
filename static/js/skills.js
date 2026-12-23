for (const box of document.querySelectorAll('.skillbox')) {
    const add = box.querySelector('[data-add]');
    if (!add) continue;
    const editor = box.querySelector('.lookup');
    const input = editor.querySelector('input');
    const list = editor.querySelector('.suggestions');
    const tags = box.querySelector('.tags');
    const base = box.dataset.base + 'skills/';
    let timer, revision = 0;

    function close() {
        revision++;
        clearTimeout(timer);
        list.replaceChildren();
        input.value = '';
        editor.hidden = true;
        add.hidden = false;
    }

    function choice(name, id) {
        const button = document.createElement('button');
        button.textContent = id ? name : 'Создать «' + name + '»';
        button.onclick = async () => {
            button.disabled = true;
            try {
                const result = await post(base + 'add', id ? {skill_id: id} : {name});
                if (result.added) {
                    const tag = document.createElement('span');
                    tag.className = 'tag';
                    const remove = document.createElement('button');
                    remove.dataset.remove = result.skill_id;
                    remove.setAttribute('aria-label', 'Удалить ' + name);
                    remove.textContent = '×';
                    tag.append(name, remove);
                    tags.append(tag);
                } else notify('Этот навык уже добавлен');
                close();
            } catch (error) {
                button.disabled = false;
                notify(error.message);
            }
        };
        list.append(button);
    }

    function suggest() {
        const q = input.value.trim();
        const current = ++revision;
        clearTimeout(timer);
        list.replaceChildren();
        timer = setTimeout(async () => {
            try {
                const response = await fetch(box.dataset.source + '?q=' + encodeURIComponent(q));
                if (!response.ok) throw Error();
                const items = await response.json();
                if (revision !== current) return;
                for (const item of items) choice(item.name, item.id);
                if (q && !items.some(item => item.name.toLowerCase() === q.toLowerCase())) choice(q);
            } catch {
                notify('Не удалось получить подсказки');
            }
        }, 180);
    }

    add.onclick = () => {
        add.hidden = true;
        editor.hidden = false;
        input.focus();
        suggest();
    };
    input.oninput = suggest;
    input.onkeydown = event => {
        if (event.key === 'Enter') list.querySelector('button')?.click();
    };
    box.addEventListener('keydown', event => {
        if (event.key === 'Escape') close();
    });
    document.addEventListener('click', event => {
        if (!box.contains(event.target)) close();
    });
    tags.onclick = async event => {
        const button = event.target.closest('[data-remove]');
        if (!button) return;
        button.disabled = true;
        try {
            await post(base + button.dataset.remove + '/remove/');
            button.parentElement.remove();
        } catch (error) {
            button.disabled = false;
            notify(error.message);
        }
    };
}

const profileSkills = document.querySelector('#id_skill_names');
if (profileSkills) {
    const options = [...document.querySelectorAll('#skills option')];
    profileSkills.oninput = () => {
        const text = profileSkills.value;
        const prefix = text.substring(0, text.lastIndexOf(',') + 1);
        for (const option of options) {
            option.dataset.name ??= option.value;
            option.value = prefix + (prefix ? ' ' : '') + option.dataset.name;
        }
    };
}
