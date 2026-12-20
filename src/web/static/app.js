/* Biley Top-10 Highlights Radar — Frontend Controller (RU / EN i18n) */

const I18N = {
  ru: {
    month_title: "Месяц",
    all_months: "Все месяцы",
    manual_queue_btn: "📥 Ждут демки:",
    manual_queue_title: "Матчи с 3K+, которым нужна ручная загрузка .dem",
    btn_sync_twitch: "↻ Twitch VOD/Clips",
    btn_sync_faceit: "↻ FACEIT",
    btn_parse_inbox: "⚡ Парсить Inbox",
    btn_rescore: "⚖ Пересчитать",
    btn_rescore_title: "Пересчитать очки по scoring.yaml",
    btn_prune: "🧹 Очистить .dem",
    btn_prune_title: "Удалить слабые .dem.zst (оставив Топ-30 месяца и выбранные)",
    st_matches: "Матчей:",
    st_with_3k: "с 3K+",
    st_parsed: "Разобрано демок:",
    st_candidates: "Кандидатов:",
    st_twitch_db: "Twitch база:",
    warn_no_api_key: "⚠ FACEIT_API_KEY не задан (.env)",
    filter_all_maps: "Все карты",
    filter_all_types: "Все типы",
    filter_vod_all: "VOD + Off-stream",
    filter_vod_only: "Только с Twitch VOD ✓",
    filter_offstream_only: "Только Off-stream",
    filter_all_weapons: "Любое оружие",
    limit_30: "Топ-30",
    limit_50: "Топ-50",
    limit_150: "Топ-150",
    feed_empty_title: "Пока нет хайлайтов",
    feed_empty_desc: "Нажми «↻ Twitch VOD/Clips» и «↻ FACEIT» сверху, либо положи .dem / .dem.zst файлы в <code>data/demos_inbox/</code> и нажми «⚡ Парсить Inbox».",
    btn_in_top: "✓ В Топе",
    btn_add_top_short: "+ Топ",
    btn_add_top_full: "+ В Топ-10",
    btn_remove_top_full: "✓ Убрать из Топ-10",
    insp_empty_title: "Выбери хайлайт слева",
    insp_empty_desc: "Откроется встроенный Twitch VOD плеер ровно на нужной секунде, разбивка баллов, подстройка таймкодов и тики для HLAE.",
    round_word: "Раунд",
    weapon_label: "Оружие:",
    pace_label: "Темп:",
    lobby_elo: "Лобби ~{elo} ELO",
    sec_short: "с",
    offstream_title: "📴 Off-stream матч — совпадений с Twitch VOD не найдено.",
    offstream_desc: "Можно снять геймплей целиком из .dem файла через HLAE — тики указаны ниже.",
    link_open_vod: "↗ Открыть Twitch VOD (?t=)",
    link_faceit: "🎮 Комната FACEIT",
    btn_seek_start: "▶ Перемотать на старт",
    trim_title: "✂ Подстройка вырезки Twitch VOD",
    trim_delay_detected: "Учтён +{s}с DELAY из названия VOD",
    trim_delay_none: "Задержка не указана",
    trim_start_label: "Старт (мм:сс)",
    trim_end_label: "Конец (мм:сс)",
    nudge_m10: "-10с",
    nudge_m5: "-5с",
    nudge_p5: "+5с",
    nudge_p10: "+10с",
    btn_from_player: "⏱ Из плеера",
    btn_from_player_title: "Взять текущую секунду из встроенного плеера",
    trim_invalid: "Проверь формат мм:сс (конец > старт)",
    trim_duration: "Длительность вырезки: {s} сек",
    btn_reset_auto: "Сбросить авто",
    btn_save_trim: "💾 Сохранить таймкоды",
    btn_saved: "✓ Сохранено",
    brk_title: "📊 Разбивка оценки",
    brk_subtitle: "настраивается в scoring.yaml",
    brk_kills_base: "База киллов",
    brk_tempo_burst: "Темп / Burst",
    brk_tempo_gap: "Штраф за паузы",
    brk_flick: "Флик (deg + deg/s)",
    brk_modifiers: "Модификаторы CS2",
    brk_weapon: "Оружие",
    brk_clutch: "Клатч 1vX",
    brk_pressure: "Овертайм / МП",
    brk_eco_hero: "Герой эко",
    brk_twitch_clip: "Twitch Clip буст",
    brk_anti_eco: "Анти-эко множитель",
    hlae_title: "🎬 Хронология киллов и HLAE тики",
    btn_copy_hlae: "📋 Копировать demo_gototick",
    btn_copied: "✓ Скопировано",
    note_title: "📝 Заметка монтажёра (попадёт в manifest.json)",
    note_placeholder: "Например: пролёт камеры с B-main + дикий крик в конце",
    btn_save_note: "Сохранить",
    sel_title: "🏆 Финальный Топ",
    sel_subtitle: "#1 = лучший; экспорт нумерует 10 → 01",
    sel_empty: "Отметь до 10 лучших хайлайтов кнопкой «+ Топ», расставь порядок #1..#10 и нажми «Скачать выбранные».",
    chk_overwrite: "Перезаписывать скачанные файлы",
    btn_export: "⬇ Скачать выбранные (Twitch 1080p60 + .dem + HLAE)",
    export_folder_hint: "Папка экспорта: {dir}\\{month}_top10",
    modal_title: "📥 Матчи с 3K+, ожидающие .dem файлы",
    modal_desc: "Пока FACEIT Downloads API не одобрен, скачай демки (кнопка Watch Demo) со страниц ниже и положи файлы в:",
    modal_btn_parse: "⚡ Просканировать demos_inbox/ и распарсить",
    modal_empty: "Очередь пуста — все демки уже скачаны!",
    modal_open_faceit: "↗ Открыть FACEIT",
    modal_age_warn: "⚠ {d}д (на FACEIT >30д)",
    job_starting: "Запуск задачи...",
    job_working: "Работает...",
    job_done_suffix: "готово",
    job_err_suffix: "ошибка",
    job_sync_twitch: "Синхронизация Twitch VOD/Clips",
    job_sync_faceit: "Синхронизация FACEIT",
    job_parse_inbox: "Парсинг демок (demos_inbox)",
    job_export: "Экспорт Топ-{n} ({month})",
    rescore_done_title: "⚖ Пересчёт scoring.yaml завершён",
    rescore_done_log: "Обновлены баллы для {n} хайлайтов.",
    prune_confirm: "Удалить .dem.zst слабых матчей (Топ-30 месяца и выбранные сохранятся)?",
    prune_done_title: "🧹 Очистка слабых .dem завершена",
    prune_done_log: "Удалено файлов: {deleted} ({mb} МБ), защищено матчей: {protected}",
    alert_job_error: "Ошибка запуска: {msg}",
    alert_no_sdk: "Встроенный Twitch SDK не активен — введи время вручную или нажми ±5с/±10с.",
    alert_bad_trim: "Некорректные таймкоды (конец должен быть позже старта).",
    alert_pick_month: "Сначала выбери конкретный месяц (например, 2026-12) в верхнем меню.",
    locale: "ru-RU",
  },
  en: {
    month_title: "Month",
    all_months: "All months",
    manual_queue_btn: "📥 Need demos:",
    manual_queue_title: "3K+ matches waiting for manual .dem download",
    btn_sync_twitch: "↻ Twitch VOD/Clips",
    btn_sync_faceit: "↻ FACEIT",
    btn_parse_inbox: "⚡ Parse Inbox",
    btn_rescore: "⚖ Rescore",
    btn_rescore_title: "Recalculate scores using scoring.yaml",
    btn_prune: "🧹 Prune .dem",
    btn_prune_title: "Delete weak .dem.zst files (keeps Top-30 per month & selected)",
    st_matches: "Matches:",
    st_with_3k: "with 3K+",
    st_parsed: "Parsed demos:",
    st_candidates: "Candidates:",
    st_twitch_db: "Twitch index:",
    warn_no_api_key: "⚠ FACEIT_API_KEY not set (.env)",
    filter_all_maps: "All maps",
    filter_all_types: "All types",
    filter_vod_all: "VOD + Off-stream",
    filter_vod_only: "Twitch VOD only ✓",
    filter_offstream_only: "Off-stream only",
    filter_all_weapons: "Any weapon",
    limit_30: "Top 30",
    limit_50: "Top 50",
    limit_150: "Top 150",
    feed_empty_title: "No highlights yet",
    feed_empty_desc: "Click «↻ Twitch VOD/Clips» and «↻ FACEIT» above, or drop .dem / .dem.zst files into <code>data/demos_inbox/</code> and click «⚡ Parse Inbox».",
    btn_in_top: "✓ In Top",
    btn_add_top_short: "+ Top",
    btn_add_top_full: "+ Add to Top-10",
    btn_remove_top_full: "✓ Remove from Top-10",
    insp_empty_title: "Select a highlight on the left",
    insp_empty_desc: "Opens the embedded Twitch VOD player at the exact moment, score breakdown, trim controls, and HLAE ticks.",
    round_word: "Round",
    weapon_label: "Weapon:",
    pace_label: "Pace:",
    lobby_elo: "Lobby ~{elo} ELO",
    sec_short: "s",
    offstream_title: "📴 Off-stream match — no matching Twitch VOD found.",
    offstream_desc: "You can record the gameplay straight from the .dem file via HLAE — ticks are listed below.",
    link_open_vod: "↗ Open Twitch VOD (?t=)",
    link_faceit: "🎮 FACEIT Matchroom",
    btn_seek_start: "▶ Seek to start",
    trim_title: "✂ Twitch VOD Trim Controls",
    trim_delay_detected: "+{s}s DELAY detected from VOD title",
    trim_delay_none: "No stream delay detected",
    trim_start_label: "Start (mm:ss)",
    trim_end_label: "End (mm:ss)",
    nudge_m10: "-10s",
    nudge_m5: "-5s",
    nudge_p5: "+5s",
    nudge_p10: "+10s",
    btn_from_player: "⏱ From player",
    btn_from_player_title: "Capture current timestamp from the embedded Twitch player",
    trim_invalid: "Check mm:ss format (end must be > start)",
    trim_duration: "Clip duration: {s}s",
    btn_reset_auto: "Reset auto",
    btn_save_trim: "💾 Save trim",
    btn_saved: "✓ Saved",
    brk_title: "📊 Score Breakdown",
    brk_subtitle: "configurable in scoring.yaml",
    brk_kills_base: "Kill base",
    brk_tempo_burst: "Tempo / Burst",
    brk_tempo_gap: "Dead-air penalty",
    brk_flick: "Flick (deg + deg/s)",
    brk_modifiers: "CS2 Modifiers",
    brk_weapon: "Weapon bonus",
    brk_clutch: "1vX Clutch",
    brk_pressure: "Overtime / MP",
    brk_eco_hero: "Eco hero",
    brk_twitch_clip: "Twitch Clip boost",
    brk_anti_eco: "Anti-eco multiplier",
    hlae_title: "🎬 Kill Timeline & HLAE Ticks",
    btn_copy_hlae: "📋 Copy demo_gototick",
    btn_copied: "✓ Copied",
    note_title: "📝 Editor note (saved to manifest.json)",
    note_placeholder: "e.g. smooth campath from B-main + huge reaction at the end",
    btn_save_note: "Save",
    sel_title: "🏆 Final Top",
    sel_subtitle: "#1 = best; export numbers 10 → 01",
    sel_empty: "Pick up to 10 highlights using «+ Top», arrange #1..#10 order, then click «Export Selected».",
    chk_overwrite: "Overwrite already downloaded files",
    btn_export: "⬇ Export Selected (Twitch 1080p60 + .dem + HLAE)",
    export_folder_hint: "Export folder: {dir}\\{month}_top10",
    modal_title: "📥 3K+ Matches Waiting for .dem Files",
    modal_desc: "While FACEIT Downloads API isn't approved yet, click Watch Demo on the pages below and drop the files into:",
    modal_btn_parse: "⚡ Scan demos_inbox/ & Parse",
    modal_empty: "Queue is empty — all demos are downloaded!",
    modal_open_faceit: "↗ Open FACEIT",
    modal_age_warn: "⚠ {d}d (>30d on FACEIT)",
    job_starting: "Starting job...",
    job_working: "Working...",
    job_done_suffix: "done",
    job_err_suffix: "error",
    job_sync_twitch: "Syncing Twitch VOD/Clips",
    job_sync_faceit: "Syncing FACEIT",
    job_parse_inbox: "Parsing demos (demos_inbox)",
    job_export: "Exporting Top-{n} ({month})",
    rescore_done_title: "⚖ scoring.yaml rescore complete",
    rescore_done_log: "Updated scores for {n} highlights.",
    prune_confirm: "Delete .dem.zst files for weak matches (Top-30 per month & selected are protected)?",
    prune_done_title: "🧹 Weak .dem cleanup complete",
    prune_done_log: "Deleted {deleted} files ({mb} MB), protected matches: {protected}",
    alert_job_error: "Failed to start job: {msg}",
    alert_no_sdk: "Embedded Twitch SDK not active — enter time manually or use ±5s/±10s.",
    alert_bad_trim: "Invalid timestamps (end must be after start).",
    alert_pick_month: "Please select a specific month (e.g. 2026-12) in the top dropdown first.",
    locale: "en-US",
  },
};

function detectInitialLang() {
  const urlLang = new URLSearchParams(window.location.search).get("lang");
  if (urlLang === "en" || urlLang === "ru") {
    localStorage.setItem("biley_lang", urlLang);
    return urlLang;
  }
  const saved = localStorage.getItem("biley_lang");
  if (saved === "en" || saved === "ru") return saved;
  return null; // fall back to config.yaml default_language once overview loads
}

const state = {
  lang: detectInitialLang() || "ru",
  langExplicit: detectInitialLang() !== null,
  month: null,
  overview: null,
  highlights: [],
  selected: [],
  activeId: null,
  twitchPlayer: null,
  activeJobId: null,
  jobTimer: null,
};

const $ = (id) => document.getElementById(id);

function T(key, vars = null) {
  const dict = I18N[state.lang] || I18N.en;
  let str = dict[key] ?? I18N.en[key] ?? key;
  if (vars) {
    for (const [k, v] of Object.entries(vars)) {
      str = str.replaceAll(`{${k}}`, String(v));
    }
  }
  return str;
}

function applyStaticTranslations() {
  document.documentElement.lang = state.lang;
  $("langBtnRu").classList.toggle("active", state.lang === "ru");
  $("langBtnEn").classList.toggle("active", state.lang === "en");

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = T(el.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => {
    el.title = T(el.dataset.i18nTitle);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    el.placeholder = T(el.dataset.i18nPlaceholder);
  });
}

function setLanguage(lang) {
  if (lang !== "ru" && lang !== "en") return;
  state.lang = lang;
  state.langExplicit = true;
  localStorage.setItem("biley_lang", lang);

  applyStaticTranslations();

  // Re-render all dynamic views without destroying active Twitch player
  if (state.overview) {
    renderOverviewUI(state.overview);
  }
  renderHighlightsList();
  renderSelectionTray();
  if (state.activeId) {
    const cur =
      state.highlights.find((x) => x.highlight_id === state.activeId) ||
      state.selected.find((x) => x.highlight_id === state.activeId);
    if (cur) renderInspector(cur, false);
  }
}

function fmtMap(m) {
  if (!m) return "Unknown";
  const s = m.toLowerCase().startsWith("de_") ? m.slice(3) : m;
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function secToHms(sec) {
  if (sec === null || sec === undefined || Number.isNaN(Number(sec))) return "";
  const total = Math.max(0, Math.floor(Number(sec)));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  if (h > 0) {
    return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }
  return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function parseTimeStr(str) {
  const clean = (str || "").trim();
  if (!clean) return null;
  if (/^\d+$/.test(clean)) return parseInt(clean, 10);
  const parts = clean.split(":").map((p) => parseInt(p, 10));
  if (parts.some((n) => Number.isNaN(n) || n < 0)) return null;
  if (parts.length === 2) return parts[0] * 60 + parts[1];
  if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
  return null;
}

function secToTwitchT(sec) {
  const total = Math.max(0, Math.floor(Number(sec || 0)));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return `${h}h${m}m${s}s`;
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: {
      "Content-Type": "application/json",
      "X-Lang": state.lang,
    },
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `HTTP ${res.status}`);
  }
  return data;
}

/* ---------- Data Loading ---------- */

async function loadOverview(keepMonth = true) {
  const q = keepMonth && state.month ? `?month=${encodeURIComponent(state.month)}` : "";
  const ov = await api(`/api/overview${q}`);
  state.overview = ov;

  // Apply config.yaml default_language if user hasn't picked one yet
  if (!state.langExplicit && (ov.default_language === "en" || ov.default_language === "ru")) {
    state.lang = ov.default_language;
    applyStaticTranslations();
  }

  if (!state.month || !keepMonth) {
    state.month = ov.active_month || "all";
  }
  renderOverviewUI(ov);
}

function renderOverviewUI(ov) {
  const mSel = $("monthSelect");
  const months = ov.months || [];
  mSel.innerHTML = "";
  const optAll = document.createElement("option");
  optAll.value = "all";
  optAll.textContent = T("all_months");
  mSel.appendChild(optAll);
  for (const m of months) {
    const o = document.createElement("option");
    o.value = m;
    o.textContent = m;
    mSel.appendChild(o);
  }
  mSel.value = state.month;

  populateSelect("filterMap", ov.maps || [], T("filter_all_maps"), fmtMap);
  populateSelect("filterWeapon", ov.weapons || [], T("filter_all_weapons"), (w) => w.toUpperCase());

  const st = ov.stats || {};
  $("stMatches").textContent = st.matches_total ?? 0;
  $("stMk").textContent = st.matches_with_multikill ?? 0;
  $("stParsed").textContent = st.matches_parsed ?? 0;
  $("stHl").textContent = st.highlights_total ?? 0;
  $("stVod").textContent = st.highlights_with_vod ?? 0;
  $("stOff").textContent = st.highlights_offstream ?? 0;
  $("stVods").textContent = st.twitch_vods_indexed ?? 0;
  $("stClips").textContent = st.twitch_clips_indexed ?? 0;

  $("apiKeyWarn").classList.toggle("hidden", !!ov.has_faceit_api_key);
  $("inboxPathCode").textContent = ov.demos_inbox_dir || "data/demos_inbox";
  $("exportPathHint").textContent = T("export_folder_hint", {
    dir: ov.exports_dir || "exports",
    month: state.month || "YYYY-MM",
  });

  const mq = ov.manual_queue || [];
  $("manualQueueCount").textContent = mq.length;
  $("btnManualQueue").classList.toggle("hidden", mq.length === 0);
  renderManualQueue(mq);
}

function populateSelect(elId, values, allLabel, formatter) {
  const el = $(elId);
  const prev = el.value || "all";
  el.innerHTML = `<option value="all">${allLabel}</option>`;
  for (const v of values) {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = formatter ? formatter(v) : v;
    el.appendChild(o);
  }
  if ([...el.options].some((o) => o.value === prev)) {
    el.value = prev;
  }
}

async function loadHighlights() {
  const params = new URLSearchParams({
    month: state.month || "all",
    map_name: $("filterMap").value || "all",
    category: $("filterCategory").value || "all",
    weapon: $("filterWeapon").value || "all",
    vod: $("filterVod").value || "all",
    limit: $("filterLimit").value || "30",
  });
  const data = await api(`/api/highlights?${params.toString()}`);
  state.highlights = data.highlights || [];
  state.selected = data.selected || [];

  renderHighlightsList();
  renderSelectionTray();

  if (state.activeId) {
    const found =
      state.highlights.find((h) => h.highlight_id === state.activeId) ||
      state.selected.find((h) => h.highlight_id === state.activeId);
    if (found) {
      renderInspector(found, false);
    }
  } else if (state.highlights.length > 0) {
    selectActiveHighlight(state.highlights[0].highlight_id);
  }
}

/* ---------- Rendering Feed ---------- */

function buildModifierChips(h) {
  const chips = [];
  if (h.twitch_vod_id) {
    chips.push(`<span class="chip chip-vod">🎥 Twitch VOD</span>`);
  } else {
    chips.push(`<span class="chip chip-off">📴 Off-stream</span>`);
  }
  if (h.twitch_clip_id) {
    chips.push(`<span class="chip chip-clip">📎 Clip (${h.twitch_clip_views || 0})</span>`);
  }
  chips.push(`<span class="chip">${(h.primary_weapon || "").toUpperCase()}</span>`);
  if (h.kills_count >= 2) {
    chips.push(`<span class="chip">⚡ ${Number(h.best_burst_s).toFixed(1)}s</span>`);
  }
  if (h.flick_max_deg >= 12 && h.flick_max_deg_s >= 140) {
    chips.push(`<span class="chip chip-mod">🎯 ${Math.round(h.flick_max_deg)}° (${Math.round(h.flick_max_deg_s)}°/s)</span>`);
  }
  if (h.kills_count >= 3 && h.headshots === h.kills_count) {
    chips.push(`<span class="chip chip-mod">💀 ALL HS</span>`);
  } else if (h.headshots > 0) {
    chips.push(`<span class="chip">💀 ${h.headshots}/${h.kills_count} HS</span>`);
  }
  if (h.clutch_vs > 0) {
    chips.push(`<span class="chip chip-mod">🔥 1v${h.clutch_vs}${h.clutch_won ? " WON" : ""}</span>`);
  }
  if (h.through_smoke > 0) chips.push(`<span class="chip chip-mod">💨 SMOKE ×${h.through_smoke}</span>`);
  if (h.blind_kills > 0) chips.push(`<span class="chip chip-mod">⚡ BLIND ×${h.blind_kills}</span>`);
  if (h.in_air_kills > 0) chips.push(`<span class="chip chip-mod">✈️ AIR ×${h.in_air_kills}</span>`);
  if (h.noscope_kills > 0) chips.push(`<span class="chip chip-mod">🔭 NOSCOPE ×${h.noscope_kills}</span>`);
  if (h.wallbang_kills > 0) chips.push(`<span class="chip chip-mod">🧱 WB ×${h.wallbang_kills}</span>`);
  if (h.collateral_count > 0) chips.push(`<span class="chip chip-mod">💥 COLLATERAL</span>`);
  if (h.is_overtime) chips.push(`<span class="chip">⏱ OT</span>`);
  return chips.join("");
}

function renderHighlightsList() {
  const list = $("highlightsList");
  if (!state.highlights.length) {
    list.innerHTML = `
      <div class="empty-state" style="padding:40px 16px;">
        <div class="empty-icon">📭</div>
        <h3>${T("feed_empty_title")}</h3>
        <p>${T("feed_empty_desc")}</p>
      </div>`;
    return;
  }

  const selIds = new Set(state.selected.map((s) => s.highlight_id));
  list.innerHTML = state.highlights
    .map((h, idx) => {
      const isActive = h.highlight_id === state.activeId;
      const isSel = selIds.has(h.highlight_id);
      return `
        <article class="hl-card ${isActive ? "active" : ""}" data-id="${h.highlight_id}">
          <div class="hl-card-top">
            <div class="hl-left">
              <span class="rank-num">#${idx + 1}</span>
              <span class="cat-badge cat-${h.category}">${h.category === "5K" ? "5K ACE" : h.category}</span>
              <span class="hl-map">${fmtMap(h.map_name)}</span>
              <span class="hl-round">R${h.round_num} (${h.score_text || "?"})</span>
            </div>
            <div class="hl-right">
              <span class="score-pill">${Number(h.score).toFixed(1)}</span>
              <button class="btn btn-xs ${isSel ? "btn-primary" : "btn-ghost"}" data-toggle-sel="${h.highlight_id}">
                ${isSel ? T("btn_in_top") : T("btn_add_top_short")}
              </button>
            </div>
          </div>
          <div class="chips-row">${buildModifierChips(h)}</div>
        </article>`;
    })
    .join("");

  list.querySelectorAll(".hl-card").forEach((card) => {
    card.addEventListener("click", (ev) => {
      const toggleBtn = ev.target.closest("[data-toggle-sel]");
      if (toggleBtn) {
        ev.stopPropagation();
        toggleSelection(toggleBtn.dataset.toggleSel);
        return;
      }
      selectActiveHighlight(card.dataset.id);
    });
  });
}

/* ---------- Inspector & Embedded Twitch Player ---------- */

function selectActiveHighlight(highlightId) {
  state.activeId = highlightId;
  const h =
    state.highlights.find((x) => x.highlight_id === highlightId) ||
    state.selected.find((x) => x.highlight_id === highlightId);
  if (!h) return;
  renderHighlightsList();
  renderInspector(h, true);
}

function mountTwitchPlayer(vodId, startS) {
  const mount = $("twitchPlayerMount");
  mount.innerHTML = "";
  state.twitchPlayer = null;
  const host = window.location.hostname || "localhost";
  const parents = Array.from(new Set([host, "localhost", "127.0.0.1"]));

  if (window.Twitch && window.Twitch.Player) {
    try {
      state.twitchPlayer = new window.Twitch.Player("twitchPlayerMount", {
        video: String(vodId).replace(/^v/, ""),
        time: secToTwitchT(startS || 0),
        width: "100%",
        height: "100%",
        autoplay: false,
        parent: parents,
      });
      return;
    } catch (e) {
      console.warn("Twitch JS SDK mount failed, falling back to iframe:", e);
    }
  }

  const parentQuery = parents.map((p) => `parent=${encodeURIComponent(p)}`).join("&");
  const src = `https://player.twitch.tv/?video=v${encodeURIComponent(String(vodId).replace(/^v/, ""))}&time=${secToTwitchT(startS || 0)}&${parentQuery}&autoplay=false`;
  mount.innerHTML = `<iframe src="${src}" allowfullscreen="true"></iframe>`;
}

function renderInspector(h, reloadPlayer = true) {
  $("inspectorEmpty").classList.add("hidden");
  $("inspectorContent").classList.remove("hidden");

  const catEl = $("inspCat");
  catEl.textContent = h.category === "5K" ? "5K ACE" : h.category;
  catEl.className = `cat-badge cat-${h.category}`;

  $("inspTitle").textContent = `${fmtMap(h.map_name)} · ${T("round_word")} ${h.round_num} (${h.score_text || "?"})`;
  $("inspScore").textContent = `${Number(h.score).toFixed(1)} pts`;
  const sUnit = T("sec_short");
  $("inspMeta").textContent = [
    h.player_name || "Biley",
    `${T("weapon_label")} ${(h.primary_weapon || "").toUpperCase()}`,
    `${T("pace_label")} ${Number(h.span_s).toFixed(1)}${sUnit} (burst ${Number(h.best_burst_s).toFixed(1)}${sUnit})`,
    h.lobby_elo ? T("lobby_elo", { elo: h.lobby_elo }) : null,
    h.month_key,
  ]
    .filter(Boolean)
    .join("  •  ");

  const isSel = state.selected.some((s) => s.highlight_id === h.highlight_id);
  const selBtn = $("btnInspToggleSelect");
  selBtn.textContent = isSel ? T("btn_remove_top_full") : T("btn_add_top_full");
  selBtn.className = `btn ${isSel ? "btn-ghost" : "btn-primary"}`;
  selBtn.onclick = () => toggleSelection(h.highlight_id);

  const hasVod = !!h.twitch_vod_id;
  $("twitchPlayerMount").classList.toggle("hidden", !hasVod);
  $("offstreamNotice").classList.toggle("hidden", hasVod);
  $("trimBox").classList.toggle("hidden", !hasVod);
  $("btnSeekStart").classList.toggle("hidden", !hasVod);

  const effStart = h.effective_vod_start_s ?? 0;
  const effEnd = h.effective_vod_end_s ?? effStart + 45;

  if (hasVod) {
    if (reloadPlayer) {
      mountTwitchPlayer(h.twitch_vod_id, effStart);
    }
    $("inputStartTime").value = secToHms(effStart);
    $("inputEndTime").value = secToHms(effEnd);
    $("trimDelayInfo").textContent = h.vod_delay_s
      ? T("trim_delay_detected", { s: h.vod_delay_s })
      : T("trim_delay_none");
    updateTrimDurationLabel();

    const vodLink = $("linkTwitchVod");
    vodLink.href = `${h.twitch_vod_url}?t=${secToTwitchT(effStart)}`;
    vodLink.classList.remove("hidden");
  } else {
    $("twitchPlayerMount").innerHTML = "";
    state.twitchPlayer = null;
    $("linkTwitchVod").classList.add("hidden");
  }

  const clipLink = $("linkTwitchClip");
  if (h.twitch_clip_url) {
    clipLink.href = h.twitch_clip_url;
    clipLink.textContent = `📎 Twitch Clip (${h.twitch_clip_views || 0} views)`;
    clipLink.classList.remove("hidden");
  } else {
    clipLink.classList.add("hidden");
  }

  const faceitLink = $("linkFaceitMatch");
  if (h.match_url) {
    faceitLink.href = h.match_url;
    faceitLink.classList.remove("hidden");
  } else {
    faceitLink.classList.add("hidden");
  }

  // Score breakdown bars
  const b = h.score_breakdown || {};
  const rows = [
    { key: "brk_kills_base", val: b.kills_base || 0, max: 76, cls: "gold", always: true },
    { key: "brk_tempo_burst", val: b.tempo_burst || 0, max: 22, cls: "" },
    { key: "brk_tempo_gap", val: b.tempo_gap_penalty || 0, max: 14, cls: "neg" },
    { key: "brk_flick", val: b.flick || 0, max: 30, cls: "gold" },
    { key: "brk_modifiers", val: b.modifiers || 0, max: 35, cls: "gold" },
    { key: "brk_weapon", val: b.weapon || 0, max: 14, cls: "" },
    { key: "brk_clutch", val: b.clutch || 0, max: 36, cls: "gold" },
    { key: "brk_pressure", val: b.pressure || 0, max: 12, cls: "" },
    { key: "brk_eco_hero", val: b.eco_hero || 0, max: 10, cls: "" },
    { key: "brk_twitch_clip", val: b.twitch_clip_boost || 0, max: 12, cls: "purple" },
  ];
  let brkHtml = rows
    .filter((r) => r.val !== 0 || r.always)
    .map((r) => {
      const pct = Math.min(100, Math.round((Math.abs(r.val) / r.max) * 100));
      const sign = r.val > 0 ? `+${r.val.toFixed(1)}` : r.val.toFixed(1);
      return `
        <div class="brk-row">
          <span class="muted-text">${T(r.key)}</span>
          <div class="brk-track"><div class="brk-fill ${r.val < 0 ? "neg" : r.cls}" style="width:${pct}%"></div></div>
          <span class="brk-val">${sign}</span>
        </div>`;
    })
    .join("");
  if (b.anti_eco_multiplier && b.anti_eco_multiplier < 1) {
    brkHtml += `<div class="brk-row"><span class="warn-text">${T("brk_anti_eco")}</span><div></div><span class="brk-val warn-text">×${b.anti_eco_multiplier}</span></div>`;
  }
  $("breakdownBars").innerHTML = brkHtml;

  // Per-kill timeline & HLAE snippet
  const kills = h.kills_detail || [];
  $("killsTimeline").innerHTML = kills
    .map((k, i) => {
      const mods = [];
      if (k.headshot) mods.push("HS");
      if (k.through_smoke) mods.push("SMOKE");
      if (k.blind) mods.push("BLIND");
      if (k.in_air) mods.push("AIR");
      if (k.noscope) mods.push("NOSCOPE");
      if (k.wallbang) mods.push("WB");
      if (k.is_flick) mods.push(`FLICK ${Math.round(k.flick_deg)}°`);
      return `
        <div class="kill-row">
          <span>K${i + 1} · tick <b>${k.tick}</b> · ${(k.weapon_norm || k.weapon || "").toUpperCase()} → ${k.victim_name || "?"}</span>
          <span class="accent">${mods.join(" + ") || "clean"}</span>
        </div>`;
    })
    .join("");

  const tickrate = Number(h.tickrate || 64);
  const preroll = Math.max(1, Number(h.first_kill_tick || 0) - Math.round(5 * tickrate));
  const hlaeCmd = `demo_gototick ${preroll}; spec_player "${h.player_name || "Biley"}"`;
  $("hlaeSnippet").textContent =
    `// Pre-roll (-5s): tick ${preroll} | Kill #1: ${h.first_kill_tick} | Last kill: ${h.last_kill_tick}\n${hlaeCmd}`;
  $("btnCopyHlae").onclick = () => {
    navigator.clipboard?.writeText(hlaeCmd);
    $("btnCopyHlae").textContent = T("btn_copied");
    setTimeout(() => ($("btnCopyHlae").textContent = T("btn_copy_hlae")), 1400);
  };

  $("inputEditorNote").value = h.editor_note || "";
}

function updateTrimDurationLabel() {
  const s = parseTimeStr($("inputStartTime").value);
  const e = parseTimeStr($("inputEndTime").value);
  if (s === null || e === null || e <= s) {
    $("trimDurationLabel").textContent = T("trim_invalid");
    return;
  }
  $("trimDurationLabel").textContent = T("trim_duration", { s: e - s });
}

/* ---------- Selection Tray (#1..#10) ---------- */

function renderSelectionTray() {
  const list = $("selectionList");
  const sel = state.selected || [];
  $("selCount").textContent = sel.length;
  $("btnExportTop").disabled = sel.length === 0 || state.month === "all";

  if (!sel.length) {
    list.innerHTML = `<div class="muted-text" style="font-size:12px; padding:12px 4px;">${T("sel_empty")}</div>`;
    return;
  }

  list.innerHTML = sel
    .map((h, idx) => {
      const rank = idx + 1;
      return `
        <div class="sel-item">
          <span class="sel-rank">#${rank}</span>
          <div class="sel-info" data-open-id="${h.highlight_id}">
            <div class="sel-info-top">${h.category} · ${fmtMap(h.map_name)} R${h.round_num}</div>
            <div class="sel-info-sub">${Number(h.score).toFixed(1)} pts · ${h.twitch_vod_id ? "Twitch VOD ✓" : "Off-stream"}</div>
          </div>
          <div class="sel-btns">
            <button class="btn btn-xs" data-move="${idx}" data-dir="-1" ${idx === 0 ? "disabled" : ""}>↑</button>
            <button class="btn btn-xs" data-move="${idx}" data-dir="1" ${idx === sel.length - 1 ? "disabled" : ""}>↓</button>
            <button class="btn btn-xs" data-rm="${h.highlight_id}">✕</button>
          </div>
        </div>`;
    })
    .join("");

  list.querySelectorAll("[data-open-id]").forEach((el) => {
    el.addEventListener("click", () => selectActiveHighlight(el.dataset.openId));
  });
  list.querySelectorAll("[data-move]").forEach((btn) => {
    btn.addEventListener("click", () => moveSelection(Number(btn.dataset.move), Number(btn.dataset.dir)));
  });
  list.querySelectorAll("[data-rm]").forEach((btn) => {
    btn.addEventListener("click", () => toggleSelection(btn.dataset.rm));
  });
}

async function persistSelection(orderedIds) {
  const targetMonth = state.month || "all";
  const res = await api(`/api/selection/${encodeURIComponent(targetMonth)}`, {
    method: "POST",
    body: JSON.stringify({ ordered_ids: orderedIds }),
  });
  state.selected = res.selected || [];
  renderHighlightsList();
  renderSelectionTray();
  if (state.activeId) {
    const cur =
      state.highlights.find((x) => x.highlight_id === state.activeId) ||
      state.selected.find((x) => x.highlight_id === state.activeId);
    if (cur) renderInspector(cur, false);
  }
}

async function toggleSelection(highlightId) {
  const ids = state.selected.map((s) => s.highlight_id);
  const idx = ids.indexOf(highlightId);
  if (idx >= 0) {
    ids.splice(idx, 1);
  } else {
    ids.push(highlightId);
  }
  await persistSelection(ids);
}

async function moveSelection(index, delta) {
  const ids = state.selected.map((s) => s.highlight_id);
  const target = index + delta;
  if (target < 0 || target >= ids.length) return;
  [ids[index], ids[target]] = [ids[target], ids[index]];
  await persistSelection(ids);
}

/* ---------- Manual Queue Modal ---------- */

function renderManualQueue(queue) {
  const box = $("manualQueueTable");
  if (!queue.length) {
    box.innerHTML = `<div class="muted-text">${T("modal_empty")}</div>`;
    return;
  }
  const nowSec = Math.floor(Date.now() / 1000);
  const loc = T("locale");
  box.innerHTML = queue
    .map((m) => {
      const dt = m.finished_at ? new Date(m.finished_at * 1000).toLocaleString(loc) : "—";
      const ageDays = m.finished_at ? Math.floor((nowSec - m.finished_at) / 86400) : 0;
      const aceBadge = m.penta_kills > 0 ? `<span class="cat-badge cat-5K" style="margin-right:6px;">🏆 ${m.penta_kills}× ACE</span>` : "";
      const quadBadge = m.quadro_kills > 0 ? `<span class="cat-badge cat-4K" style="margin-right:6px;">${m.quadro_kills}× 4K</span>` : "";
      const ageWarn = ageDays >= 30 ? `<span class="chip chip-off" style="margin-left:6px;">${T("modal_age_warn", { d: ageDays })}</span>` : "";
      const mk = `3K:${m.triple_kills} · 4K:${m.quadro_kills} · 5K:${m.penta_kills}`;
      return `
        <div class="manual-row">
          <div>
            ${aceBadge}${quadBadge}<b>${fmtMap(m.map_name)}</b> (${m.score_text || "?"}) · <span class="accent">${mk}</span>${ageWarn}
            <div class="muted-text" style="font-size:11px;">${dt} · ${m.match_id}</div>
          </div>
          <a class="link-btn" href="${m.match_url}" target="_blank" rel="noopener">${T("modal_open_faceit")}</a>
        </div>`;
    })
    .join("");
}

/* ---------- Background Jobs ---------- */

async function startJob(endpoint, label, body = null) {
  try {
    const job = await api(endpoint, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
    state.activeJobId = job.job_id;
    $("jobBanner").classList.remove("hidden");
    $("jobTitle").textContent = `⏳ ${label}...`;
    $("jobLogs").textContent = T("job_starting");
    pollJob(job.job_id, label);
  } catch (err) {
    alert(T("alert_job_error", { msg: err.message }));
  }
}

function pollJob(jobId, label) {
  if (state.jobTimer) clearInterval(state.jobTimer);
  state.jobTimer = setInterval(async () => {
    try {
      const j = await api(`/api/jobs/${jobId}`);
      $("jobLogs").textContent = (j.logs || []).join("\n") || T("job_working");
      $("jobLogs").scrollTop = $("jobLogs").scrollHeight;
      if (j.status === "done" || j.status === "error") {
        clearInterval(state.jobTimer);
        state.jobTimer = null;
        $("jobTitle").textContent =
          j.status === "done"
            ? `✅ ${label} — ${T("job_done_suffix")}`
            : `❌ ${label} — ${T("job_err_suffix")}`;
        await loadOverview(true);
        await loadHighlights();
      }
    } catch (e) {
      clearInterval(state.jobTimer);
    }
  }, 1200);
}

/* ---------- Event Listeners ---------- */

function bindEvents() {
  $("langBtnRu").addEventListener("click", () => setLanguage("ru"));
  $("langBtnEn").addEventListener("click", () => setLanguage("en"));

  $("monthSelect").addEventListener("change", async (e) => {
    state.month = e.target.value;
    state.activeId = null;
    await loadOverview(true);
    await loadHighlights();
  });

  ["filterMap", "filterCategory", "filterVod", "filterWeapon", "filterLimit"].forEach((id) => {
    $(id).addEventListener("change", loadHighlights);
  });

  $("btnSyncTwitch").addEventListener("click", () => startJob("/api/actions/sync-twitch", T("job_sync_twitch")));
  $("btnSyncFaceit").addEventListener("click", () => startJob("/api/actions/sync-faceit", T("job_sync_faceit")));
  $("btnParseInbox").addEventListener("click", () => startJob("/api/actions/parse-inbox", T("job_parse_inbox")));
  $("btnRescore").addEventListener("click", async () => {
    const res = await api("/api/actions/rescore", { method: "POST" });
    $("jobBanner").classList.remove("hidden");
    $("jobTitle").textContent = T("rescore_done_title");
    $("jobLogs").textContent = T("rescore_done_log", { n: res.rescored });
    await loadHighlights();
  });
  $("btnPrune").addEventListener("click", async () => {
    if (!confirm(T("prune_confirm"))) return;
    const res = await api("/api/actions/prune", { method: "POST" });
    $("jobBanner").classList.remove("hidden");
    $("jobTitle").textContent = T("prune_done_title");
    $("jobLogs").textContent = T("prune_done_log", {
      deleted: res.deleted_files,
      mb: res.freed_mb,
      protected: res.protected_matches,
    });
    await loadOverview(true);
  });

  $("btnCloseJob").addEventListener("click", () => $("jobBanner").classList.add("hidden"));

  $("btnManualQueue").addEventListener("click", () => $("manualModal").classList.remove("hidden"));
  $("btnCloseModal").addEventListener("click", () => $("manualModal").classList.add("hidden"));
  $("btnModalParse").addEventListener("click", () => {
    $("manualModal").classList.add("hidden");
    startJob("/api/actions/parse-inbox", T("job_parse_inbox"));
  });

  $("inputStartTime").addEventListener("input", updateTrimDurationLabel);
  $("inputEndTime").addEventListener("input", updateTrimDurationLabel);

  document.querySelectorAll("[data-nudge]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.dataset.nudge === "start" ? "inputStartTime" : "inputEndTime";
      const cur = parseTimeStr($(targetId).value) ?? 0;
      const next = Math.max(0, cur + Number(btn.dataset.delta));
      $(targetId).value = secToHms(next);
      updateTrimDurationLabel();
    });
  });

  $("btnGrabStart").addEventListener("click", () => {
    if (!state.twitchPlayer || typeof state.twitchPlayer.getCurrentTime !== "function") {
      alert(T("alert_no_sdk"));
      return;
    }
    const sec = Math.floor(state.twitchPlayer.getCurrentTime());
    $("inputStartTime").value = secToHms(sec);
    updateTrimDurationLabel();
  });

  $("btnGrabEnd").addEventListener("click", () => {
    if (!state.twitchPlayer || typeof state.twitchPlayer.getCurrentTime !== "function") {
      alert(T("alert_no_sdk"));
      return;
    }
    const sec = Math.ceil(state.twitchPlayer.getCurrentTime());
    $("inputEndTime").value = secToHms(sec);
    updateTrimDurationLabel();
  });

  $("btnSeekStart").addEventListener("click", () => {
    const s = parseTimeStr($("inputStartTime").value);
    if (s !== null && state.twitchPlayer && typeof state.twitchPlayer.seek === "function") {
      state.twitchPlayer.seek(s);
    }
  });

  $("btnSaveTrim").addEventListener("click", async () => {
    if (!state.activeId) return;
    const s = parseTimeStr($("inputStartTime").value);
    const e = parseTimeStr($("inputEndTime").value);
    if (s === null || e === null || e <= s) {
      alert(T("alert_bad_trim"));
      return;
    }
    await api(`/api/highlights/${encodeURIComponent(state.activeId)}/trim`, {
      method: "POST",
      body: JSON.stringify({ custom_vod_start_s: s, custom_vod_end_s: e }),
    });
    await loadHighlights();
    $("btnSaveTrim").textContent = T("btn_saved");
    setTimeout(() => ($("btnSaveTrim").textContent = T("btn_save_trim")), 1300);
  });

  $("btnResetTrim").addEventListener("click", async () => {
    if (!state.activeId) return;
    await api(`/api/highlights/${encodeURIComponent(state.activeId)}/trim`, {
      method: "POST",
      body: JSON.stringify({ custom_vod_start_s: null, custom_vod_end_s: null }),
    });
    await loadHighlights();
  });

  $("btnSaveNote").addEventListener("click", async () => {
    if (!state.activeId) return;
    await api(`/api/highlights/${encodeURIComponent(state.activeId)}/note`, {
      method: "POST",
      body: JSON.stringify({ editor_note: $("inputEditorNote").value }),
    });
    $("btnSaveNote").textContent = "✓";
    setTimeout(() => ($("btnSaveNote").textContent = T("btn_save_note")), 1200);
  });

  $("btnExportTop").addEventListener("click", () => {
    if (!state.month || state.month === "all") {
      alert(T("alert_pick_month"));
      return;
    }
    const overwrite = $("chkOverwriteExport").checked;
    startJob(
      `/api/actions/export/${encodeURIComponent(state.month)}`,
      T("job_export", { n: state.selected.length, month: state.month }),
      { download_twitch: true, overwrite }
    );
  });
}

/* ---------- Boot ---------- */

(async function init() {
  applyStaticTranslations();
  bindEvents();
  await loadOverview(false);
  await loadHighlights();
})();
