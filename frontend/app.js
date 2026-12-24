const $ = s => document.querySelector(s);
let user, tasks = [], register = false, refreshing;

const tokens = () => JSON.parse(localStorage.getItem('tokens') || 'null');
const save = t => localStorage.setItem('tokens', JSON.stringify(t));
const send = (url, method, body) => fetch(url, {
  method,
  headers: {'Content-Type': 'application/json', ...(tokens() && {Authorization: 'Bearer ' + tokens().access_token})},
  body: body && JSON.stringify(body)
});

// Бэкенд отзывает все сессии при повторном refresh-токене,
// поэтому обновляем строго по одному (в том числе между вкладками).
function refresh(used) {
  const run = async () => {
    const t = tokens();
    if (!t) return false;
    if (t.access_token !== used) return true; // уже обновили
    const r = await send('/auth/refresh', 'POST', {refresh_token: t.refresh_token});
    if (r.ok) save(await r.json());
    else if (r.status === 401) localStorage.removeItem('tokens');
    return r.ok;
  };
  refreshing ??= (navigator.locks ? navigator.locks.request('refresh', run) : run())
    .finally(() => refreshing = null);
  return refreshing;
}

async function api(url, method = 'GET', body) {
  const used = tokens()?.access_token;
  let r = await send(url, method, body);
  if (r.status === 401 && used && !url.startsWith('/auth')) {
    if (await refresh(used)) r = await send(url, method, body);
    else if (!tokens()) show(false);
  }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const known = {'incorrect user or password': 'Неверное имя или пароль', 'username already exist': 'Это имя уже занято'};
    throw new Error(known[data.detail] || (r.status === 401 ? 'Войдите снова' : 'Не получилось. Проверьте данные и попробуйте ещё раз'));
  }
  return data;
}

let timer;
function toast(text) {
  $('#toast').textContent = text;
  $('#toast').classList.add('show');
  clearTimeout(timer);
  timer = setTimeout(() => $('#toast').classList.remove('show'), 3000);
}
const guard = async fn => { try { await fn(); } catch (e) { toast(e.message); } };

function show(logged) {
  $('#app').hidden = !logged;
  $('#auth').hidden = logged;
}

// Отметки «выполнено» пока живут в браузере: в модели Task нет такого поля
const doneKey = () => 'done:' + user.id;
const done = () => new Set(JSON.parse(localStorage.getItem(doneKey()) || '[]'));

function progress() {
  const set = done(), n = tasks.filter(t => set.has(t.id)).length;
  const p = tasks.length ? Math.round(n / tasks.length * 100) : 0;
  $('#percent').textContent = p + '%';
  $('#bar').style.strokeDashoffset = 100 - p;
  $('#bar').style.opacity = p ? 1 : 0;
  $('#stats').textContent = `Выполнено ${n} из ${tasks.length}`;
  $('#empty').hidden = tasks.length > 0;
}

function item(task, isNew) {
  const li = document.createElement('li');
  li.innerHTML = '<button class="check" aria-label="Выполнено"></button><span class="text"></span><button class="icon" aria-label="Изменить">✎</button><button class="icon" aria-label="Удалить">✕</button>';
  const [check, text, edit, del] = li.children;
  text.textContent = task.message;
  li.classList.toggle('done', done().has(task.id));
  if (isNew) li.className = 'new';

  check.onclick = () => {
    const set = done();
    li.classList.toggle('done') ? set.add(task.id) : set.delete(task.id);
    li.classList.remove('new');
    localStorage.setItem(doneKey(), JSON.stringify([...set]));
    progress();
  };
  edit.onclick = () => { text.contentEditable = 'plaintext-only'; text.focus(); };
  text.onkeydown = e => {
    if (e.key === 'Enter') { e.preventDefault(); text.blur(); }
    if (e.key === 'Escape') { text.textContent = task.message; text.blur(); }
  };
  text.onblur = () => guard(async () => {
    text.contentEditable = 'false';
    const message = text.textContent.trim();
    if (!message || message === task.message) return text.textContent = task.message;
    try { await api('/tasks/' + task.id, 'PATCH', {message}); task.message = message; toast('Сохранено'); }
    catch (e) { text.textContent = task.message; throw e; }
  });
  del.onclick = () => guard(async () => {
    del.disabled = true;
    try { await api('/tasks/' + task.id, 'DELETE'); } finally { del.disabled = false; }
    li.classList.add('gone');
    tasks = tasks.filter(t => t !== task);
    setTimeout(() => { li.remove(); progress(); }, 350);
  });
  return li;
}

async function load() {
  user = await api('/users/me');
  tasks = user.tasks.sort((a, b) => b.id - a.id);
  $('#who').textContent = user.username;
  $('#list').replaceChildren(...tasks.map(t => item(t)));
  progress();
  show(true);
}

$('#switch').onclick = () => {
  register = !register;
  $('#authForm button').textContent = register ? 'Зарегистрироваться' : 'Войти';
  $('#switch').textContent = register ? 'У меня уже есть аккаунт' : 'Создать аккаунт';
};

function onSubmit(form, fn) {
  form.onsubmit = e => {
    e.preventDefault();
    const button = form.querySelector('button');
    if (button.disabled) return;
    button.disabled = true;
    guard(fn).finally(() => button.disabled = false);
  };
}

onSubmit($('#authForm'), async () => {
  const body = Object.fromEntries(new FormData($('#authForm')));
  if (register) await api('/users/', 'POST', body);
  save(await api('/auth/login', 'POST', body));
  $('#authForm').reset();
  await load();
});

onSubmit($('#addForm'), async () => {
  const input = $('#addForm input'), message = input.value.trim();
  if (!message) return;
  const task = await api('/tasks/', 'POST', {message, user_id: user.id});
  tasks.unshift(task);
  $('#list').prepend(item(task, true));
  input.value = '';
  progress();
});

$('#logout').onclick = () => guard(async () => {
  const t = tokens();
  localStorage.removeItem('tokens');
  show(false);
  if (t) await api('/auth/logout', 'POST', {refresh_token: t.refresh_token});
});

document.addEventListener('pointerdown', e => {
  const b = e.target.closest('.btn');
  if (!b) return;
  const r = b.getBoundingClientRect(), dot = document.createElement('span');
  dot.className = 'ripple';
  dot.style.cssText = `left:${e.clientX - r.left}px;top:${e.clientY - r.top}px`;
  b.append(dot);
  setTimeout(() => dot.remove(), 600);
});

$('#date').textContent = new Date().toLocaleDateString('ru', {weekday: 'long', day: 'numeric', month: 'long'});
if (tokens()) load().catch(e => { show(false); toast(e.message); });
else show(false);
