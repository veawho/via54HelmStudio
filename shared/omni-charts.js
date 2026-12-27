/* via54OmniHub Shared Chart, Ring, Donut & Theme Sync Utilities (Zero-CDN) */
export const esc = (s) =>
  String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

export const fmtNum = (n) => (n == null || isNaN(Number(n)) ? '0' : Number(n).toLocaleString('en-US'));

export function fmtDelta(val) {
  if (val == null || Number.isNaN(Number(val))) return null;
  const n = Number(val);
  const abs = Math.abs(n);
  const dir = n === 0 ? 'flat' : (n > 0 ? 'up' : 'down');
  const arrow = n > 0 ? '▲ ' : (n < 0 ? '▼ ' : '');
  let shortText;
  if (abs >= 1000) {
    const mult = (abs / 100).toFixed(abs >= 10000 ? 0 : 1);
    shortText = `${arrow}${mult}×`;
  } else if (abs >= 100) {
    shortText = `${arrow}${Math.round(abs)}%`;
  } else {
    shortText = `${arrow}${abs.toFixed(abs % 1 === 0 ? 0 : 1)}%`;
  }
  const exact = `${n > 0 ? '+' : ''}${n.toFixed(1)}%`;
  return { dir, text: shortText, exact };
}

export function exportJSON(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function renderSkeleton(el, rows = 3) {
  if (!el) return;
  el.innerHTML = Array.from({ length: rows }, (_, i) =>
    `<div class="skel" style="height:${i === 0 ? 22 : 15}px;width:${i === 0 ? '48%' : (92 - i * 8) + '%'};margin-bottom:9px;"></div>`
  ).join('');
}

export function fmtAxisNum(n, prefix = '') {
  const v = Number(n || 0);
  const abs = Math.abs(v);
  if (abs >= 1e8) return `${prefix}${(v / 1e8).toFixed(1)}亿`;
  if (abs >= 1e4) return `${prefix}${(v / 1e4).toFixed(abs >= 1e5 ? 0 : 1)}万`;
  if (abs >= 1e3) return `${prefix}${(v / 1e3).toFixed(1)}k`;
  return `${prefix}${Math.round(v)}`;
}

export function downloadCSV(filename, headers, rows) {
  const escCell = (v) => {
    const s = String(v ?? '').replace(/"/g, '""');
    return /[",\n\r]/.test(s) ? `"${s}"` : s;
  };
  const lines = [headers.map(escCell).join(','), ...rows.map((r) => r.map(escCell).join(','))];
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function getInitialBrandId() {
  try {
    const q = new URLSearchParams(window.location.search);
    const qb = (q.get('brand_id') || '').trim();
    if (qb) return qb;
    return (localStorage.getItem('v54_omni_brand') || 'all').trim() || 'all';
  } catch {
    return 'all';
  }
}

export function brandQuery(brandId, sep = '?') {
  const b = String(brandId || '').trim();
  if (!b || b === 'all') return '';
  return `${sep}brand_id=${encodeURIComponent(b)}`;
}

export function initThemeSync(onSync) {
  const apply = (theme) => {
    const t = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', t);
  };
  try {
    apply(localStorage.getItem('v54_omni_theme') || 'light');
  } catch {
    apply('light');
  }
  window.addEventListener('message', (ev) => {
    if (!ev.data || ev.data.type !== 'VIA54_SYNC_STATE') return;
    if (ev.data.theme) apply(ev.data.theme);
    if (typeof onSync === 'function') onSync(ev.data);
  });
  // Forward global Cmd/Ctrl+K and Escape from embedded module iframes to parent Hub
  if (window.parent && window.parent !== window) {
    window.addEventListener('keydown', (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        window.parent.postMessage({ type: 'VIA54_OPEN_CMDK' }, '*');
      } else if (e.key === '?' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName || '')) {
        e.preventDefault();
        window.parent.postMessage({ type: 'VIA54_OPEN_SHORTCUTS' }, '*');
      }
    });
  }
}

export function exportChartPNG(containerEl, filename = 'via54-chart.png') {
  const svg = containerEl?.querySelector('svg');
  if (!svg) return false;
  const cs = getComputedStyle(document.documentElement);
  const bg = (cs.getPropertyValue('--surface') || '#ffffff').trim();
  const resolveVars = (raw) => raw.replace(/var\((--[a-zA-Z0-9-]+)\)/g, (_, name) => (cs.getPropertyValue(name) || '#64748b').trim());
  const clone = svg.cloneNode(true);
  const vb = (svg.getAttribute('viewBox') || '0 0 860 240').split(/\s+/).map(Number);
  const w = vb[2] || 860, h = vb[3] || 240;
  clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  clone.setAttribute('width', String(w));
  clone.setAttribute('height', String(h));
  const bgRect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  bgRect.setAttribute('x', '0'); bgRect.setAttribute('y', '0');
  bgRect.setAttribute('width', String(w)); bgRect.setAttribute('height', String(h));
  bgRect.setAttribute('fill', bg);
  clone.insertBefore(bgRect, clone.firstChild);
  const xml = resolveVars(new XMLSerializer().serializeToString(clone));
  const blob = new Blob([xml], { type: 'image/svg+xml;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const img = new Image();
  img.onload = () => {
    const scale = 2;
    const canvas = document.createElement('canvas');
    canvas.width = w * scale;
    canvas.height = h * scale;
    const ctx = canvas.getContext('2d');
    ctx.scale(scale, scale);
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);
    ctx.drawImage(img, 0, 0, w, h);
    URL.revokeObjectURL(url);
    const a = document.createElement('a');
    a.download = filename;
    a.href = canvas.toDataURL('image/png');
    document.body.appendChild(a);
    a.click();
    a.remove();
  };
  img.src = url;
  return true;
}

export function initEmbeddedMode(onParams) {
  const read = (searchStr) => {
    const q = new URLSearchParams(searchStr || window.location.search);
    return {
      embed: q.get('embed') === '1',
      tab: q.get('tab') || '',
      view: q.get('view') || '',
      filter: q.get('filter') || '',
      channel: q.get('channel') || '',
      content_id: q.get('content_id') || '',
      demo: q.get('demo') === '1',
    };
  };
  const apply = (p) => {
    document.body.classList.toggle('is-embedded', !!p.embed);
    document.body.classList.toggle('has-locked-tab', !!(p.embed && (p.tab || p.view)));
    document.body.classList.toggle('show-demo', !!p.demo);
    if (typeof onParams === 'function') onParams(p);
  };
  const initial = read(window.location.search);
  apply(initial);
  window.addEventListener('message', (ev) => {
    if (!ev.data || ev.data.type !== 'VIA54_NAV_PARAMS') return;
    apply({ ...initial, ...ev.data.params });
  });
  return initial;
}

export function showToast(msg) {
  let el = document.getElementById('omni-toast');
  if (!el) {
    el = document.createElement('div');
    el.id = 'omni-toast';
    el.className = 'toast';
    document.body.appendChild(el);
  }
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.remove('show'), 2400);
}

export function scoreColor(s) {
  if (s >= 80) return 'var(--green)';
  if (s >= 55) return 'var(--amber)';
  return 'var(--red)';
}

export function renderScoreRing(score, label, sub) {
  const val = Math.max(0, Math.min(100, Number(score || 0)));
  const r = 21;
  const c = 2 * Math.PI * r;
  const off = c * (1 - val / 100);
  const col = scoreColor(val);
  return `<div class="score-box">
    <div class="ring" style="color:${col};">
      <svg viewBox="0 0 52 52"><circle cx="26" cy="26" r="${r}" fill="none" stroke="var(--line-2)" stroke-width="4.5"/>
      <circle cx="26" cy="26" r="${r}" fill="none" stroke="${col}" stroke-width="4.5" stroke-dasharray="${c.toFixed(1)}" stroke-dashoffset="${off.toFixed(1)}" stroke-linecap="round"/></svg>
      <span>${Math.round(val)}</span>
    </div>
    <div style="min-width:0;">
      <div style="font-weight:700;font-size:13px;">${esc(label)}</div>
      <div style="font-size:11.5px;color:var(--text-3);">${esc(sub)}</div>
    </div>
  </div>`;
}

export function renderDonut(title, items) {
  const tot = Math.max(1, items.reduce((a, b) => a + Number(b.value || 0), 0));
  const rawSum = items.reduce((a, b) => a + Number(b.value || 0), 0);
  const r = 39, cx = 58, cy = 58, c = 2 * Math.PI * r;
  let off = 0;
  const segs = items.map((it) => {
    const frac = Number(it.value || 0) / tot;
    const dash = frac * c;
    const el = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${it.color}" stroke-width="14" stroke-dasharray="${dash.toFixed(1)} ${c.toFixed(1)}" stroke-dashoffset="${(-off).toFixed(1)}" transform="rotate(-90 ${cx} ${cy})"/>`;
    off += dash;
    return el;
  }).join('');
  const leg = items.map((it) => {
    const pct = rawSum ? ((Number(it.value || 0) / rawSum) * 100).toFixed(1) : '0.0';
    return `<div><i style="background:${it.color};"></i>${esc(it.label)}: <b>${fmtNum(it.value)}</b> (${pct}%)</div>`;
  }).join('');
  return `<div class="donut-box">
    <div style="font-weight:700;font-size:12px;margin-bottom:4px;">${esc(title)}</div>
    <svg viewBox="0 0 116 116">
      <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--line)" stroke-width="14"/>${segs}
      <text x="${cx}" y="${cy + 5}" text-anchor="middle" font-size="14" font-weight="800" fill="var(--text)">${fmtNum(rawSum)}</text>
    </svg>
    <div class="donut-leg">${leg}</div>
  </div>`;
}

export function renderLineChart(containerEl, series, lines, opts = {}) {
  if (!containerEl) return;
  if (!series || !series.length || !lines || !lines.length) {
    containerEl.innerHTML = '<div class="card-sub" style="padding:28px 0;text-align:center;">暂无时间序列数据</div>';
    return;
  }

  // Optional weekly aggregation & cumulative mode
  let data = series.map((d) => ({ ...d }));
  if (opts.granularity === 'weekly' && data.length > 7) {
    const grouped = [];
    for (let i = 0; i < data.length; i += 7) {
      const slice = data.slice(i, i + 7);
      const item = {
        label: `${slice[0].label}~${slice[slice.length - 1].label}`,
        full_key: `${slice[0].full_key || slice[0].label} 至 ${slice[slice.length - 1].full_key || slice[slice.length - 1].label}`,
      };
      for (const l of lines) {
        item[l.key] = slice.reduce((acc, s) => acc + Number(s[l.key] || 0), 0);
      }
      grouped.push(item);
    }
    data = grouped;
  }
  if (opts.cumulative) {
    const running = {};
    lines.forEach((l) => { running[l.key] = 0; });
    data = data.map((d) => {
      const next = { ...d };
      for (const l of lines) {
        running[l.key] += Number(d[l.key] || 0);
        next[l.key] = running[l.key];
      }
      return next;
    });
  }

  // Interactive legend mute set (kept in closure for re-render on click)
  const hiddenKeys = opts._hiddenKeys instanceof Set ? opts._hiddenKeys : new Set();
  const activeLines = lines.filter((l) => !hiddenKeys.has(l.key));
  const visLines = activeLines.length ? activeLines : [lines[0]];

  const mode = opts.mode === 'bar' ? 'bar' : 'line';
  const scale = opts.scale === 'log' ? 'log' : (opts.scale === 'norm' ? 'norm' : 'linear');
  const prefix = opts.prefix || '';
  const w = 860, h = opts.height || 220, pl = 58, pr = 16, pt = 14, pb = 28;
  const plotW = w - pl - pr;
  const x = (i) => mode === 'bar'
    ? pl + ((i + 0.5) / Math.max(1, data.length)) * plotW
    : pl + (i / Math.max(1, data.length - 1)) * plotW;

  // Compute per-line peak for normalized % mode & global max for linear/log
  const linePeak = {};
  visLines.forEach((l) => {
    linePeak[l.key] = Math.max(1e-9, ...data.map((d) => Number(d[l.key] || 0)));
  });
  const rawMax = Math.max(5, ...data.flatMap((d) => visLines.map((l) => Number(d[l.key] || 0))));
  const logMax = Math.max(1, Math.log10(rawMax + 1));

  const mapVal = (val, lineKey) => {
    const v = Math.max(0, Number(val || 0));
    if (scale === 'norm') return (v / linePeak[lineKey]) * 100;
    if (scale === 'log') return Math.log10(v + 1);
    return v;
  };
  const yDomainMax = scale === 'norm' ? 100 : (scale === 'log' ? logMax : rawMax);
  const y = (mapped) => pt + (h - pt - pb) * (1 - mapped / Math.max(1e-9, yDomainMax));

  const grids = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const yy = y(yDomainMax * f);
    let tickText = '';
    if (scale === 'norm') {
      tickText = `${Math.round(f * 100)}%`;
    } else if (scale === 'log') {
      const realV = f === 0 ? 0 : Math.pow(10, logMax * f) - 1;
      tickText = fmtAxisNum(realV, prefix);
    } else {
      tickText = fmtAxisNum(rawMax * f, prefix);
    }
    return `<line x1="${pl}" y1="${yy}" x2="${w - pr}" y2="${yy}" stroke="var(--line)" stroke-dasharray="${f === 0 ? '' : '3 4'}"/>
            <text x="${pl - 8}" y="${yy + 3.5}" font-size="10" fill="var(--text-3)" text-anchor="end">${esc(tickText)}</text>`;
  }).join('');

  let shapes = '';
  if (mode === 'bar') {
    const groupW = plotW / Math.max(1, data.length);
    const barGap = 2;
    const usableW = Math.min(44, Math.max(8, groupW * 0.72));
    const singleW = Math.max(3, (usableW - barGap * (visLines.length - 1)) / Math.max(1, visLines.length));
    shapes = data.map((d, i) => {
      const gx = x(i) - usableW / 2;
      return visLines.map((l, li) => {
        const raw = Number(d[l.key] || 0);
        const yy = y(mapVal(raw, l.key));
        const bh = Math.max(raw > 0 ? 2.5 : 0, y(0) - yy);
        const bx = gx + li * (singleW + barGap);
        return `<rect x="${bx.toFixed(1)}" y="${yy.toFixed(1)}" width="${singleW.toFixed(1)}" height="${bh.toFixed(1)}" rx="2.5" fill="${l.color}" fill-opacity="0.88"/>`;
      }).join('');
    }).join('');
  } else {
    shapes = visLines.map((l, idx) => {
      const pts = data.map((d, i) => `${x(i).toFixed(1)},${y(mapVal(d[l.key], l.key)).toFixed(1)}`);
      const lineD = 'M' + pts.join(' L');
      const areaD = `${lineD} L${x(data.length - 1).toFixed(1)},${y(0).toFixed(1)} L${x(0).toFixed(1)},${y(0).toFixed(1)} Z`;
      const dots = data.length <= 16
        ? data.map((d, i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(mapVal(d[l.key], l.key)).toFixed(1)}" r="2.8" fill="${l.color}"/>`).join('')
        : '';
      return (idx === 0 ? `<path d="${areaD}" fill="${l.color}" fill-opacity="0.10"/>` : '') +
        `<path d="${lineD}" fill="none" stroke="${l.color}" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round"/>${dots}`;
    }).join('');
  }

  const step = Math.max(1, Math.ceil(data.length / 8));
  const xLabels = data.map((d, i) => {
    const isLast = i === data.length - 1;
    const tooCloseToLast = !isLast && (data.length - 1 - i) < Math.max(1, step * 0.65);
    return ((i % step === 0 && !tooCloseToLast) || isLast)
      ? `<text x="${x(i)}" y="${h - 6}" font-size="10" fill="var(--text-3)" text-anchor="middle">${esc(d.label)}</text>`
      : '';
  }).join('');

  const hitW = plotW / Math.max(1, data.length);
  const overlays = data.map((_, i) =>
    `<rect class="ch-hit" data-idx="${i}" x="${(x(i) - hitW / 2).toFixed(1)}" y="${pt}" width="${hitW.toFixed(1)}" height="${h - pt - pb}" fill="transparent"/>`
  ).join('');

  let avgRefLine = '';
  if (opts.showAvg && visLines.length >= 1 && data.length >= 2) {
    const k0 = visLines[0].key;
    const avgVal = data.reduce((a, d) => a + Number(d[k0] || 0), 0) / data.length;
    if (avgVal > 0) {
      const ay = y(mapVal(avgVal, k0));
      avgRefLine = `<line x1="${pl}" y1="${ay.toFixed(1)}" x2="${w - pr}" y2="${ay.toFixed(1)}" stroke="${visLines[0].color}" stroke-width="1.2" stroke-dasharray="5 4" opacity="0.65"/>
        <text x="${w - pr - 4}" y="${(ay - 4).toFixed(1)}" font-size="9.5" font-weight="700" fill="${visLines[0].color}" text-anchor="end">均值 ${esc(fmtAxisNum(avgVal, visLines[0].prefix || prefix))}</text>`;
    }
  }

  const scaleTag = scale === 'log' ? '<span class="badge neutral" style="font-size:10px;padding:1px 6px;">对数刻度</span>' : (scale === 'norm' ? '<span class="badge info" style="font-size:10px;padding:1px 6px;">归一化 %</span>' : '');
  const legendHint = lines.length > 1 ? '<span style="margin-left:auto;color:var(--text-3);font-size:11px;">点击图例可隐藏/显示系列</span>' : '';
  const legend = `<div class="chart-legend">${lines.map((l) => `<span class="leg-item ${hiddenKeys.has(l.key) ? 'is-muted' : ''}" data-leg-key="${esc(l.key)}"><i style="background:${l.color};"></i>${esc(l.label)}</span>`).join('')}${scaleTag}${legendHint}</div>`;
  containerEl.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">${grids}${shapes}${avgRefLine}${xLabels}<line class="ch-vline" y1="${pt}" y2="${h - pb}" stroke="var(--line-2)" stroke-dasharray="3 3" style="display:none;"/>${overlays}</svg><div class="chart-tip"></div>${legend}`;

  // Bind interactive legend click toggle
  if (lines.length > 1) {
    containerEl.querySelectorAll('.leg-item[data-leg-key]').forEach((item) => {
      item.addEventListener('click', () => {
        const k = item.dataset.legKey;
        const nextHidden = new Set(hiddenKeys);
        if (nextHidden.has(k)) {
          nextHidden.delete(k);
        } else if (lines.length - nextHidden.size > 1) {
          nextHidden.add(k);
        }
        renderLineChart(containerEl, series, lines, { ...opts, _hiddenKeys: nextHidden });
      });
    });
  }

  const tip = containerEl.querySelector('.chart-tip');
  const vline = containerEl.querySelector('.ch-vline');
  containerEl.querySelectorAll('.ch-hit').forEach((rect) => {
    rect.addEventListener('mouseenter', (ev) => {
      const i = Number(rect.dataset.idx);
      const d = data[i];
      if (!d) return;
      vline.setAttribute('x1', x(i));
      vline.setAttribute('x2', x(i));
      vline.style.display = 'block';
      tip.innerHTML = `<div style="font-weight:700;margin-bottom:3px;">${esc(d.full_key || d.label)}${opts.cumulative ? '（累计）' : ''}</div>` +
        visLines.map((l) => {
          const rawVal = Number(d[l.key] || 0);
          const normNote = scale === 'norm' ? ` <span style="opacity:.7;">(${Math.round((rawVal / linePeak[l.key]) * 100)}%)</span>` : '';
          return `<div><span style="color:${l.color};">●</span> ${esc(l.label)}: <b>${esc(l.prefix || prefix)}${fmtNum(rawVal)}${esc(l.suffix || '')}</b>${normNote}</div>`;
        }).join('');
      tip.style.display = 'block';
      const box = containerEl.getBoundingClientRect();
      const leftPct = Math.min(0.70, Math.max(0.04, (ev.clientX - box.left) / box.width));
      tip.style.left = (leftPct * 100) + '%';
      tip.style.top = '10px';
    });
  });
  containerEl.addEventListener('mouseleave', () => {
    tip.style.display = 'none';
    vline.style.display = 'none';
  });
}

export function renderBarChart(containerEl, rows, bars, opts = {}) {
  if (!containerEl) return;
  if (!rows || !rows.length || !bars || !bars.length) {
    containerEl.innerHTML = '<div class="card-sub" style="padding:28px 0;text-align:center;">当前筛选维度暂无对比数据</div>';
    return;
  }
  const isDense = rows.length > 10;
  const isVeryDense = rows.length > 18;
  const w = 820, pl = 56, pr = 18, pt = 22, pb = isDense ? 76 : 42;
  const h = (opts.height || 235) + (isDense ? 32 : 0);
  const plotW = w - pl - pr;
  const prefix = opts.prefix || '';
  const suffix = opts.suffix || '';
  const hiddenKeys = opts._hiddenKeys instanceof Set ? opts._hiddenKeys : new Set();
  const activeBars = bars.filter((b) => !hiddenKeys.has(b.key));
  const visBars = activeBars.length ? activeBars : [bars[0]];
  const mx = Math.max(opts.minMax || 5, ...rows.flatMap((r) => visBars.map((b) => Number(r[b.key] || 0))));
  const y = (v) => pt + (h - pt - pb) * (1 - v / mx);

  const grids = [0, 0.25, 0.5, 0.75, 1].map((f) => {
    const yy = y(mx * f);
    return `<line x1="${pl}" y1="${yy}" x2="${w - pr}" y2="${yy}" stroke="var(--line)" stroke-dasharray="${f === 0 ? '' : '3 4'}"/>
            <text x="${pl - 8}" y="${yy + 3.5}" font-size="10" fill="var(--text-3)" text-anchor="end">${esc(fmtAxisNum(mx * f, prefix))}${esc(suffix)}</text>`;
  }).join('');

  const groupW = plotW / Math.max(1, rows.length);
  const gap = isVeryDense ? 1.5 : (isDense ? 2.5 : 4);
  const usableW = Math.min(64, Math.max(10, groupW * (isDense ? 0.72 : 0.64)));
  const barW = Math.max(4, (usableW - gap * (visBars.length - 1)) / Math.max(1, visBars.length));

  const cols = rows.map((r, i) => {
    const cx = pl + (i + 0.5) * groupW;
    const gx = cx - usableW / 2;
    const isSel = opts.activeKey && r[opts.activeField || 'brand_id'] === opts.activeKey;
    const hoverBand = `<rect class="bc-band" data-band="${i}" x="${(cx - groupW * 0.44).toFixed(1)}" y="${pt}" width="${(groupW * 0.88).toFixed(1)}" height="${h - pt - pb}" rx="${isDense ? '4' : '8'}" fill="var(--accent-soft)" opacity="0"/>`;
    const rects = visBars.map((b, bi) => {
      const val = Number(r[b.key] || 0);
      const yy = val > 0 ? y(val) : (y(0) - (opts.showZeroStub ? 2.5 : 0));
      const bh = val > 0 ? Math.max(3, y(0) - yy) : (opts.showZeroStub ? 2.5 : 0);
      const bx = gx + bi * (barW + gap);
      const stroke = isSel ? 'stroke="var(--text)" stroke-width="1.5"' : '';
      const fillOp = val > 0 ? (isSel ? '1' : '0.88') : '0.18';
      const valLbl = visBars.length === 1 && val > 0 && (!isVeryDense || groupW >= 24)
        ? `<text x="${(bx + barW / 2).toFixed(1)}" y="${(yy - 5).toFixed(1)}" font-size="${isDense ? '9' : '10'}" font-weight="700" fill="var(--text-2)" text-anchor="middle">${esc(fmtAxisNum(val, b.prefix || prefix))}${esc(b.suffix || suffix)}</text>`
        : '';
      return `<rect x="${bx.toFixed(1)}" y="${yy.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="${isVeryDense ? '2' : '4'}" fill="${b.color}" fill-opacity="${fillOp}" ${stroke}/>${valLbl}`;
    }).join('');
    const rawLbl = String(r[opts.labelKey || 'label'] || '');
    const maxChars = isDense ? (isVeryDense ? 9 : 11) : (rows.length <= 5 ? 14 : (rows.length <= 7 ? 10 : 8));
    const shortLbl = rawLbl.length > maxChars ? rawLbl.slice(0, maxChars) + '…' : rawLbl;
    const hit = `<rect class="bc-hit" data-idx="${i}" x="${(cx - groupW / 2).toFixed(1)}" y="${pt}" width="${groupW.toFixed(1)}" height="${h - pt - pb}" fill="transparent" style="cursor:${opts.onBarClick ? 'pointer' : 'default'};"/>`;
    let xLbl;
    if (isDense) {
      const lx = cx + 2;
      const ly = h - pb + 13;
      xLbl = `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" font-size="${isVeryDense ? '9' : '10'}" font-weight="${isSel ? '700' : '500'}" fill="${isSel ? 'var(--accent)' : 'var(--text-2)'}" text-anchor="end" transform="rotate(-35 ${lx.toFixed(1)} ${ly.toFixed(1)})">${esc(shortLbl)}</text>`;
    } else {
      xLbl = `<text x="${cx.toFixed(1)}" y="${h - 14}" font-size="10.5" font-weight="${isSel ? '700' : '500'}" fill="${isSel ? 'var(--accent)' : 'var(--text-2)'}" text-anchor="middle">${esc(shortLbl)}</text>`;
    }
    return `${hoverBand}${rects}${xLbl}${hit}`;
  }).join('');

  const legend = `<div class="chart-legend">${bars.map((b) => `<span class="${bars.length > 1 ? 'leg-item ' : ''}${hiddenKeys.has(b.key) ? 'is-muted' : ''}" data-leg-key="${esc(b.key)}"><i style="background:${b.color};"></i>${esc(b.label)}</span>`).join('')}${opts.onBarClick ? '<span style="margin-left:auto;color:var(--text-3);font-size:11px;">点击任意柱体可钻取筛选</span>' : ''}</div>`;
  containerEl.innerHTML = `<svg class="chart-svg" viewBox="0 0 ${w} ${h}">${grids}${cols}</svg><div class="chart-tip"></div>${legend}`;

  if (bars.length > 1) {
    containerEl.querySelectorAll('.leg-item[data-leg-key]').forEach((item) => {
      item.addEventListener('click', () => {
        const k = item.dataset.legKey;
        const nextHidden = new Set(hiddenKeys);
        if (nextHidden.has(k)) nextHidden.delete(k);
        else if (bars.length - nextHidden.size > 1) nextHidden.add(k);
        renderBarChart(containerEl, rows, bars, { ...opts, _hiddenKeys: nextHidden });
      });
    });
  }

  const tip = containerEl.querySelector('.chart-tip');
  const bands = containerEl.querySelectorAll('.bc-band');
  containerEl.querySelectorAll('.bc-hit').forEach((rect) => {
    const idx = Number(rect.dataset.idx);
    const r = rows[idx];
    rect.addEventListener('mouseenter', (ev) => {
      if (!r) return;
      bands.forEach((b) => b.setAttribute('opacity', Number(b.dataset.band) === idx ? '0.65' : '0'));
      tip.innerHTML = `<div style="font-weight:700;margin-bottom:3px;">${esc(r[opts.labelKey || 'label'])}</div>` +
        visBars.map((b) => `<div><span style="color:${b.color};">●</span> ${esc(b.label)}: <b>${esc(b.prefix || prefix)}${fmtNum(r[b.key] || 0)}${esc(b.suffix || suffix)}</b></div>`).join('') +
        (r._extra ? `<div style="font-size:11px;color:var(--text-3);margin-top:3px;">${esc(r._extra)}</div>` : '');
      tip.style.display = 'block';
      const box = containerEl.getBoundingClientRect();
      const leftPct = Math.min(0.68, Math.max(0.04, (ev.clientX - box.left) / box.width));
      tip.style.left = (leftPct * 100) + '%';
      tip.style.top = '10px';
    });
    if (opts.onBarClick) {
      rect.addEventListener('click', () => opts.onBarClick(r, idx));
    }
  });
  containerEl.addEventListener('mouseleave', () => {
    tip.style.display = 'none';
    bands.forEach((b) => b.setAttribute('opacity', '0'));
  });
}

export function renderFunnelChart(containerEl, stages) {
  if (!containerEl) return;
  if (!stages || !stages.length) {
    containerEl.innerHTML = '<div class="card-sub" style="padding:28px 0;text-align:center;">暂无转化漏斗数据</div>';
    return;
  }
  const palette = ['#0866FF', '#0284C7', '#0891B2', '#059669', '#D97706', '#6D28D9'];
  const maxVal = Math.max(1, ...stages.map((s) => Number(s.value || 0)));
  const html = stages.map((st, idx) => {
    const val = Number(st.value || 0);
    // Log-blended visual width so a 100,000 -> 15 -> 5 funnel still displays readable tapered bars!
    const linPct = val / maxVal;
    const logPct = val > 0 ? Math.log10(val + 1) / Math.log10(maxVal + 1) : 0;
    const widthPct = val > 0 ? Math.max(16, Math.round((linPct * 0.4 + logPct * 0.6) * 100)) : 8;
    const baseIdx = typeof st.rate_base_idx === 'number' ? st.rate_base_idx : (idx - 1);
    const prev = idx > 0 && baseIdx >= 0 && baseIdx < stages.length ? Number(stages[baseIdx].value || 0) : 0;
    const rawPct = idx > 0 && prev > 0 ? (val * 100) / prev : 0;
    const stepRate = idx > 0 && prev > 0 ? `${st.rate_prefix || ''}${Math.min(100, rawPct).toFixed(rawPct < 1 ? 2 : 1)}%` : '';
    const col = st.color || palette[idx % palette.length];
    return `<div style="display:grid;grid-template-columns:120px 1fr 126px;align-items:center;gap:10px;padding:5px 0;">
      <div style="font-size:12px;font-weight:600;color:var(--text);text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${esc(st.label)}">${esc(st.label)}</div>
      <div style="display:flex;justify-content:center;align-items:center;background:var(--surface-2);border-radius:8px;height:28px;padding:0 4px;">
        <div style="width:${widthPct}%;height:20px;border-radius:6px;background:${col};opacity:${val > 0 ? '0.88' : '0.28'};transition:width .25s ease;display:flex;align-items:center;justify-content:center;color:#fff;font-size:11px;font-weight:700;" title="${esc(st.label)}: ${fmtNum(val)}">
          ${widthPct >= 26 ? esc(fmtAxisNum(val, st.prefix || '')) : ''}
        </div>
      </div>
      <div class="mono" style="font-size:12px;display:flex;align-items:center;gap:6px;white-space:nowrap;">
        <strong>${esc(st.prefix || '')}${fmtNum(val)}</strong>
        ${stepRate ? `<span class="badge neutral" style="font-size:10px;padding:1px 5px;">${stepRate}</span>` : ''}
      </div>
    </div>`;
  }).join('');
  containerEl.innerHTML = `<div style="padding:4px 0;">${html}</div>`;
}

export function renderBarList(el, rows, lblKey, valKey, color = '', onClick = null) {
  if (!rows || !rows.length) {
    el.innerHTML = '<div class="card-sub" style="padding:12px 0;">暂无数据</div>';
    return;
  }
  const mx = Math.max(1, ...rows.map((r) => Number(r[valKey] || 0)));
  el.innerHTML = rows.map((r, idx) => {
    const pct = Math.max(3, (Number(r[valKey] || 0) / mx) * 100).toFixed(1);
    return `<div class="bar-item ${onClick ? 'clickable' : ''}" data-idx="${idx}">
      <div class="bar-bg ${color}" style="width:${pct}%;"></div>
      <span class="lbl" title="${esc(r[lblKey])}">${esc(r[lblKey])}</span>
      <span class="val mono">${fmtNum(r[valKey])}</span>
    </div>`;
  }).join('');
  if (onClick) {
    el.querySelectorAll('.bar-item').forEach((item) => {
      item.onclick = () => onClick(rows[Number(item.dataset.idx)]);
    });
  }
}
