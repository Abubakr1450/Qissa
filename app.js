'use strict';
const byId = id => document.getElementById(id);
const video = byId('video');
const seek = byId('seek');
const picker = byId('picker');
const translations = {
 ru: {feed:'Лента',series:'Сериалы',saved:'Мой список',empty:'Сохранённые сериалы появятся здесь.',unavailable:'Каталог недоступен. Проверьте подключение и попробуйте ещё раз.',retry:'Повторить',demo:'Демо',short:'До 60 сек',ep:'Серия',all:'Все серии',save:'♡ Сохранить',added:'♥ Сохранено',mute:'Включить звук',sound:'Выключить звук',play:'Воспроизвести',pause:'Пауза',previous:'Предыдущая серия',next:'Следующая серия',seek:'Перемотка',close:'Закрыть',fail:'Видео недоступно. Попробуйте ещё раз.',of:(n,total)=>'Серия '+n+' из '+total,nextEpisode:'Следующая серия',nextSeries:'Следующий сериал',lastYet:'Пока это последняя серия',openCatalog:'Открыть каталог',endOf:n=>'Серия '+n+' закончилась',resume:'Продолжить просмотр',episodeCount:n=>new Intl.PluralRules('ru').select(n)==='one'?n+' серия':n+(new Intl.PluralRules('ru').select(n)==='few'?' серии':' серий')},
 uz: {feed:'Lenta',series:'Seriallar',saved:'Ro‘yxatim',empty:'Saqlangan seriallar shu yerda ko‘rinadi.',unavailable:'Katalogni ochib bo‘lmadi. Internetni tekshirib, qayta urinib ko‘ring.',retry:'Qayta urinish',demo:'Namuna',short:'60 soniyagacha',ep:'Qism',all:'Barcha qismlar',save:'♡ Saqlash',added:'♥ Saqlandi',mute:'Ovozni yoqish',sound:'Ovozni o‘chirish',play:'Ijro etish',pause:'Pauza',previous:'Oldingi qism',next:'Keyingi qism',seek:'Video holati',close:'Yopish',fail:'Videoni ochib bo‘lmadi. Qayta urinib ko‘ring.',of:(n,total)=>n+'-qism, jami '+total,nextEpisode:'Keyingi qism',nextSeries:'Keyingi serial',lastYet:'Hozircha bu oxirgi qism',openCatalog:'Katalogni ochish',endOf:n=>n+'-qism tugadi',resume:'Tomoshani davom ettirish',episodeCount:n=>n+' qism'}
};
const storagePrefix = 'qissa60:' + new URL('.',location.href).pathname + ':';
function read(key, fallback) {
  try { return JSON.parse(localStorage.getItem(storagePrefix + key)) ?? fallback; } catch { return fallback; }
}
function persist(key, value) {
  try { localStorage.setItem(storagePrefix + key, JSON.stringify(value)); } catch {}
}
let language = read('language', navigator.language.startsWith('uz') ? 'uz' : 'ru');
if (!translations[language]) language = 'ru';
let muted = true; // звук включается только кнопкой в текущем визите
const saved = new Set(read('saved', []));
const progress = read('progress', {});
let catalog = { series: [] };
let catalogBase = new URL('./catalog.json', location.href);
let queue = [];
let index = 0;
let tab = 'feed';
let catalogFailed = false;
let pendingPosition = 0;
let loadedId;
let seeking = false;
let gestures;
let lastSwipe = 0;
let previousSecond;
let finished = false;
let awaitingResume = false;
let startVia = 'feed';
let startLogged = false;
const completed = new Set(read('completed', []));
const peak = read('peak', {});
// Локальный журнал теста: хранится только на устройстве, без сервера и сторонней аналитики.
function logEvent(name, extra = {}) {
  const events = read('events', []);
  events.push({ e:name, ep:loadedId, at:new Date().toISOString(), ...extra });
  persist('events', events.slice(-500));
}
const words = () => translations[language];
const local = value => value?.[language] ?? value?.ru ?? '';
const current = () => queue[index];
const elapsed = value => '0:' + String(Math.min(59, Math.floor(value))).padStart(2,'0');
const clock = value => value >= 60 ? '1:00' : elapsed(value || 0);
const asset = value => {
  if (typeof value !== 'string' || !value) return '';
  try {
    const url = new URL(value, catalogBase);
    return url.protocol === 'https:' || (url.protocol === 'http:' && url.origin === location.origin) ? url.href : '';
  } catch { return ''; }
};
function savePosition() {
  if (!loadedId || pendingPosition !== null || !Number.isFinite(video.duration)) return;
  progress[loadedId] = finished || video.ended || video.currentTime >= Number(seek.max) ? 0 : Math.floor(video.currentTime);
  persist('progress', progress);
  if (Math.floor(video.currentTime) > (peak[loadedId] || 0)) { peak[loadedId] = Math.floor(video.currentTime); persist('peak', peak); }
}
window.pauseViewer = () => { video.pause(); savePosition(); };
window.addEventListener('pagehide', window.pauseViewer);
document.addEventListener('visibilitychange', () => { if (document.hidden) window.pauseViewer(); });
function press(id, handler) { byId(id).addEventListener('click', handler); }
function play() {
  if (tab !== 'feed' || document.hidden) return;
  if (finished || video.ended || video.currentTime >= current()?.episode.duration) { video.currentTime = 0; finished = false; byId('finale').hidden = true; }
  video.play().catch(() => {});
}
function applyLocale() {
  const t = words();
  document.documentElement.lang = language;
  byId('server-label').textContent=language==='ru'?'Адрес сервера':'Server manzili';
  byId('connect').textContent=language==='ru'?'Сохранить адрес':'Manzilni saqlash';
  byId('add-series').textContent=language==='ru'?'Добавить серию':'Qism qo‘shish';
  const endpoint=new URL(read('catalog-url',null)||window.CATALOG_URL||'./catalog.json',location.href);
  byId('server-url').value=read('catalog-url',null)?endpoint.origin:'';
  byId('add-series').hidden=endpoint.href === new URL('./catalog.json',location.href).href;
  byId('add-series').href=new URL('/publish.html',endpoint).href;
  for (const code of ['ru','uz']) byId(code).setAttribute('aria-pressed', String(code === language));
  for (const item of ['feed','series','saved']) byId(item+'-label').textContent = t[item];
  byId('previous').setAttribute('aria-label', t.previous);
  byId('next').setAttribute('aria-label', t.next);
  byId('seek').setAttribute('aria-label', t.seek);
  byId('close').setAttribute('aria-label', t.close);
  byId('episodes').textContent = t.all;
  byId('picker-title').textContent = t.all;
  byId('reload').textContent = t.retry;
  byId('retry').textContent = t.retry;
  byId('error-text').textContent = t.fail;
  byId('finale-catalog').textContent = t.openCatalog;
}
function entryLabel(entry, seconds) {
  const t = words();
  return local(entry.series.title)+' · '+t.of(entry.number, entry.series.episodes.length)+' · '+clock(seconds);
}
// Что предложить в «Продолжить просмотр»: незаконченная серия или следующая после досмотренной.
function resumeTarget() {
  const at = queue.findIndex(item => item.episode.id === read('recent',''));
  if (at < 0) return null;
  const entry = queue[at];
  const seconds = progress[entry.episode.id] || 0;
  if (seconds > 0) return { at, seconds };
  const next = queue[at+1];
  if (completed.has(entry.episode.id) && next?.series.id === entry.series.id) return { at:at+1, seconds:progress[next.episode.id] || 0 };
  return null;
}
function drawResume(button, target) {
  const t = words();
  const title = document.createElement('strong');
  title.textContent = '▶ ' + t.resume;
  const info = document.createElement('small');
  info.textContent = entryLabel(queue[target.at], target.seconds);
  button.replaceChildren(title, info);
}
function startResume(target) {
  awaitingResume = false;
  byId('resume-overlay').hidden = true;
  startVia = 'resume';
  if (index === target.at && loadedId === current().episode.id && tab === 'feed') { play(); return; }
  index = target.at;
  if (tab === 'feed') loadEpisode(); else showTab('feed');
}
function drawFinale() {
  const entry = current();
  const t = words();
  const next = queue[index+1];
  const hasNext = next?.series.id === entry.series.id;
  byId('finale-text').textContent = hasNext ? t.endOf(entry.number) : t.lastYet;
  byId('finale-next').hidden = !hasNext;
  if (hasNext) byId('finale-next').textContent = t.nextEpisode+' ▸ '+next.number+'. '+local(next.episode.title);
  byId('finale-catalog').hidden = hasNext;
}
function finishEpisode() {
  if (finished) return;
  finished = true;
  video.pause();
  progress[loadedId] = 0;
  persist('progress', progress);
  peak[loadedId] = current().episode.duration;
  persist('peak', peak);
  completed.add(loadedId);
  persist('completed', [...completed]);
  logEvent('complete');
  drawFinale();
  byId('finale').hidden = false;
  drawPlayback();
}
function showTab(name) {
  if (name !== 'feed') window.pauseViewer();
  tab = name;
  for (const item of ['feed','series','saved']) {
    const button = byId(item+'-tab');
    if (item === name) button.setAttribute('aria-current','page');
    else button.removeAttribute('aria-current');
  }
  const watching = name === 'feed' && Boolean(current());
  byId('watch').hidden = !watching;
  byId('browse').hidden = watching;
  if (watching) {
    if (loadedId !== current().episode.id) loadEpisode();
    else { drawEpisode(); if (byId('finale').hidden) play(); }
  } else renderCards();
}
function renderCards() {
  const t = words();
  byId('browse-title').textContent = t[tab];
  const grid = byId('grid');
  grid.replaceChildren();
  const list = tab === 'saved' ? catalog.series.filter(series=>saved.has(series.id)) : catalog.series;
  const empty = byId('empty');
  empty.hidden = list.length > 0 || (!catalogFailed && tab !== 'saved');
  empty.textContent = catalogFailed ? t.unavailable : t.empty;
  byId('reload').hidden = !catalogFailed;
  const target = catalogFailed ? null : resumeTarget();
  byId('resume-card').hidden = !target;
  if (target) drawResume(byId('resume-card'), target);
  for (const series of list) {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'card';
    const posterUrl = asset(series.poster);
    const poster = document.createElement(posterUrl ? 'img' : 'div');
    if (posterUrl) { poster.src = posterUrl; poster.alt = ''; poster.loading = 'lazy'; }
    else poster.className = 'placeholder';
    const body = document.createElement('span');
    body.className = 'card-text';
    const title = document.createElement('strong');
    title.textContent = local(series.title);
    const count = document.createElement('small');
    count.textContent = t.episodeCount(series.episodes.length);
    body.append(title, count);
    card.append(poster, body);
    card.addEventListener('click', () => {
      const first = queue.findIndex(entry=>entry.series.id === series.id);
      const recentEpisode = read('recent-series', {})[series.id];
      const resume = queue.findIndex(entry=>entry.series.id === series.id && entry.episode.id === recentEpisode);
      index = resume >= 0 ? resume : first;
      startVia = 'catalog';
      awaitingResume = false;
      showTab('feed');
    });
    grid.append(card);
  }
}
function drawEpisode() {
  const {series,episode,number} = current();
  const t = words();
  byId('badge').textContent = catalog.demo ? t.demo : t.short;
  byId('ep-count').textContent = t.of(number, series.episodes.length);
  byId('title').textContent = local(series.title);
  byId('genre').textContent = local(series.genre);
  byId('episode').textContent = t.of(number, series.episodes.length)+' · '+local(episode.title);
  byId('description').textContent = local(episode.description);
  byId('previous').disabled = index === 0;
  byId('next').disabled = index === queue.length-1;
  byId('next').setAttribute('aria-label', queue[index+1] && queue[index+1].series.id !== series.id ? t.nextSeries : t.next);
  if (!byId('finale').hidden) drawFinale();
  const target = awaitingResume ? resumeTarget() : null;
  byId('resume-overlay').hidden = !target;
  if (target) drawResume(byId('resume-stage'), target);
  byId('voice').hidden = Boolean(episode.silent);
  byId('voice').textContent = muted ? t.mute : t.sound;
  byId('voice').setAttribute('aria-pressed', String(!muted));
  byId('save').textContent = saved.has(series.id) ? t.added : t.save;
  byId('save').setAttribute('aria-pressed', String(saved.has(series.id)));
  drawPlayback();
}
function drawPlayback() {
  const paused = video.paused;
  byId('stage').classList.toggle('playing', !paused);
  byId('toggle').setAttribute('aria-label', paused ? words().play : words().pause);
  byId('toggle').textContent = paused ? '▶' : 'Ⅱ';
  const episode = current()?.episode;
  if (!episode) return;
  const duration = Number.isFinite(video.duration) ? Math.min(video.duration,episode.duration) : episode.duration;
  const position = pendingPosition ?? video.currentTime;
  seek.max = duration;
  seek.disabled = !Number.isFinite(video.duration);
  if (!seeking) seek.value = position;
  byId('time').textContent = clock(seeking ? Number(seek.value) : position);
  byId('duration').textContent = clock(duration);
  const caption = episode.subtitles?.find(cue => position >= cue.start && position < cue.end);
  const captionBox = byId('caption');
  captionBox.hidden = !caption || !byId('error').hidden;
  if (caption && captionBox.firstElementChild?.textContent !== local(caption.text)) {
    const line = document.createElement('span');
    line.textContent = local(caption.text);
    captionBox.replaceChildren(line);
  }
}
function loadEpisode(resumeAt, options = {}) {
  savePosition();
  const {episode,series} = current();
  const recent = read('recent-series', {});
  recent[series.id] = episode.id;
  persist('recent-series', recent);
  const sameEpisode = loadedId === episode.id;
  loadedId = episode.id;
  if (!sameEpisode) { finished = false; startLogged = false; byId('finale').hidden = true; }
  pendingPosition = Math.min(resumeAt ?? progress[loadedId] ?? 0, Math.max(0, episode.duration-1));
  previousSecond = undefined;
  seeking = false;
  video.pause();
  video.muted = muted || Boolean(episode.silent);
  byId('error').hidden = true;
  const cover = byId('cover');
  const poster = asset(episode.poster || series.poster);
  if (poster) { cover.src = poster; cover.hidden = false; }
  else { cover.removeAttribute('src'); cover.hidden = true; }
  const source = asset(episode.audio?.[language] || episode.video);
  if (source) video.src = source;
  else { video.removeAttribute('src'); byId('error').hidden = false; }
  video.load();
  drawEpisode();
  if (options.autoplay !== false && !awaitingResume && !finished) play();
}
function move(step, via = 'feed') {
  const candidate = index + step;
  if (tab !== 'feed' || candidate < 0 || candidate >= queue.length) return;
  awaitingResume = false;
  startVia = via;
  index = candidate;
  loadEpisode();
}
function showPicker() {
  const entry = current();
  const panel = byId('picker-list');
  panel.replaceChildren();
  entry.series.episodes.forEach((episode, number) => {
    const button = document.createElement('button');
    button.className = 'outline';
    button.textContent = (number+1)+'. '+local(episode.title);
    button.setAttribute('aria-pressed',String(episode.id === entry.episode.id));
    button.addEventListener('click', () => {
      picker.close();
      const nextIndex = queue.findIndex(item => item.episode.id === episode.id);
      if (index !== nextIndex) { index = nextIndex; awaitingResume = false; startVia = 'picker'; loadEpisode(); }
    });
    panel.append(button);
  });
  if (!picker.open) picker.showModal();
}
for (const code of ['ru','uz']) press(code, () => {
  if (code === language) return;
  const episode = current()?.episode;
  const oldSource = episode?.audio?.[language] || episode?.video;
  language = code;
  persist('language',code);
  applyLocale();
  if (tab !== 'feed' || !current()) renderCards();
  else if (oldSource !== (episode?.audio?.[language] || episode?.video)) {
    const wasPlaying = !video.paused;
    loadEpisode(finished ? 0 : (pendingPosition ?? video.currentTime), { autoplay: wasPlaying });
  } else drawEpisode();
});
for (const name of ['feed','series','saved']) press(name+'-tab',()=>showTab(name));
press('previous',()=>move(-1,'button'));
press('next',()=>move(1,'button'));
press('finale-next', () => move(1, 'finale'));
press('finale-catalog', () => showTab('series'));
press('resume-stage', () => { const target = resumeTarget(); if (target) startResume(target); });
press('resume-card', () => { const target = resumeTarget(); if (target) startResume(target); });
press('episodes',showPicker);
press('save', () => {
  const id = current().series.id;
  if (saved.has(id)) saved.delete(id); else saved.add(id);
  persist('saved',[...saved]);
  drawEpisode();
});
press('voice', () => { muted = !muted; video.muted = muted; persist('muted',muted); logEvent(muted ? 'sound-off' : 'sound-on'); drawEpisode(); });
press('toggle', () => { awaitingResume = false; byId('resume-overlay').hidden = true; if (video.paused) play(); else window.pauseViewer(); });
press('retry', () => loadEpisode(pendingPosition ?? video.currentTime));
press('reload', boot);
video.addEventListener('loadedmetadata', () => {
  if (pendingPosition !== null) {
    video.currentTime = Math.min(pendingPosition, Math.max(0,video.duration-0.25));
    pendingPosition = null;
  }
  drawPlayback();
});
video.addEventListener('loadeddata', () => { byId('cover').hidden = true; });
for (const event of ['play','pause','seeking']) video.addEventListener(event,drawPlayback);
video.addEventListener('timeupdate', () => {
  const episode = current()?.episode;
  if (!episode || pendingPosition !== null) return;
  if (finished) return;
  if (video.currentTime >= episode.duration && !video.ended) { finishEpisode(); return; }
  const second = Math.floor(video.currentTime);
  if (second !== previousSecond && second % 5 === 0) savePosition();
  previousSecond = second;
  drawPlayback();
});
video.addEventListener('ended', finishEpisode);
video.addEventListener('playing', () => {
  awaitingResume = false;
  byId('resume-overlay').hidden = true;
  byId('finale').hidden = true;
  persist('recent', loadedId); // «последняя просмотренная» — только то, что реально запускали
  if (!startLogged) { startLogged = true; logEvent('start', { via:startVia, from:Math.floor(video.currentTime), sound:!video.muted }); }
});
video.addEventListener('error', () => {
  byId('error').hidden = false;
  drawPlayback();
});
seek.addEventListener('input', () => { seeking = true; drawPlayback(); });
seek.addEventListener('change', () => { video.currentTime = Number(seek.value); seeking = false; drawPlayback(); });
const stage = byId('stage');
stage.addEventListener('pointerdown', event => {
  if (event.target.closest('button')) return;
  gestures = { id:event.pointerId, x:event.clientX, y:event.clientY };
  stage.setPointerCapture(event.pointerId);
});
stage.addEventListener('pointerup', event => {
  if (gestures?.id !== event.pointerId) return;
  const dy = event.clientY - gestures.y;
  const dx = event.clientX - gestures.x;
  gestures = undefined;
  if (Math.abs(dy) > 46 && Math.abs(dy) > Math.abs(dx)) {
    lastSwipe = Date.now();
    move(dy < 0 ? 1 : -1, 'swipe');
  } else if (Date.now()-lastSwipe > 250 && Math.abs(dy)<12 && Math.abs(dx)<12) {
    awaitingResume = false;
    byId('resume-overlay').hidden = true;
    if (video.paused) play(); else window.pauseViewer();
  }
});
stage.addEventListener('pointercancel',()=>{ gestures = undefined; });
document.addEventListener('keydown', event => {
  if (tab !== 'feed' || picker.open || event.target.closest('button,input')) return;
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault();
    move(event.key === 'ArrowDown' ? 1 : -1, 'keys');
  }
});
async function boot() {
  applyLocale();
  const endpoint = new URL(read('catalog-url',null) || window.CATALOG_URL || './catalog.json',location.href);
  try {
    const response = await fetch(endpoint,{cache:'no-cache',credentials:'omit'});
    if (!response.ok) throw new Error('Catalog unavailable');
    const result = await response.json();
    if (!Array.isArray(result.series) || !result.series.length) throw new Error('Empty catalog');
    const ids = new Set();
    const seriesIds = new Set();
    for (const series of result.series) {
      if (!series.id || seriesIds.has(series.id) || !series.title?.ru || !series.title?.uz || !series.episodes?.length) throw new Error('Invalid series');
      seriesIds.add(series.id);
      for (const episode of series.episodes) {
        if (!episode.id || ids.has(episode.id) || !episode.title?.ru || !episode.title?.uz
            || !episode.video || !Number.isFinite(episode.duration) || episode.duration<=0 || episode.duration>60) throw new Error('Invalid episode');
        ids.add(episode.id);
      }
    }
    catalog = result;
    catalogBase = new URL(response.url || endpoint);
    queue = catalog.series.flatMap(series=>series.episodes.map((episode,i)=>({series,episode,number:i+1})));
    const target = resumeTarget();
    index = target ? target.at : Math.max(0,queue.findIndex(item=>item.episode.id === read('recent','')));
    awaitingResume = Boolean(target);
    catalogFailed = false;
  } catch {
    catalogFailed = true;
  }
  showTab(tab);
  if (new URLSearchParams(location.search).has('report')) showReport();
}
// Отчёт для модератора теста: открыть сайт с ?report на телефоне зрителя.
function reportText() {
  const events = read('events', []);
  const lines = ['Qissa60 test · '+new Date().toLocaleString('ru-RU'), 'lang='+language];
  for (const entry of queue) {
    const id = entry.episode.id;
    const starts = events.filter(item => item.ep === id && item.e === 'start');
    if (!starts.length && !completed.has(id)) continue;
    lines.push(id+': start='+(starts.length ? 'yes('+starts.map(item=>item.via).join(',')+')' : 'no')
      +' max='+(peak[id] || 0)+'s'
      +' complete='+(completed.has(id) ? 'yes' : 'no'));
  }
  const sound = events.find(item => item.e === 'sound-on');
  lines.push('sound-on='+(sound ? 'yes' : 'no'));
  lines.push('events='+events.length);
  return lines.join('\n');
}
function showReport() {
  byId('report-text').textContent = reportText();
  if (!byId('report').open) byId('report').showModal();
}
press('report-copy', () => navigator.clipboard?.writeText(byId('report-text').textContent).catch(() => {}));
press('report-reset', () => {
  if (!confirm('Удалить просмотр, избранное и журнал теста на этом устройстве?')) return;
  for (const key of Object.keys(localStorage)) if (key.startsWith(storagePrefix)) localStorage.removeItem(key);
  location.href = location.pathname;
});
byId('studio-settings').onsubmit = event => {
  event.preventDefault();
  const input=byId('server-url');
  if (input.value && new URL(input.value).protocol!=='https:') {
    input.setCustomValidity(language==='ru'?'Введите HTTPS-адрес':'HTTPS manzilini kiriting');
    input.reportValidity();
    return;
  }
  persist('catalog-url',input.value?new URL('/catalog.json',input.value).href:null);
  location.reload();
};
byId('server-url').oninput=()=>byId('server-url').setCustomValidity('');
boot();
