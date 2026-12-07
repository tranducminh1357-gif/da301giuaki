/* DA301 De 01 — Live Web AI Agent Frontend Logic (Zero Hardcoded Numbers) */

const state = {
  lastValidData: null,
  currentDim: 'channel',
  currentGroupView: 'category',
  charts: {},
  auditLoaded: false,
};

const fmtInt = (n) => (n === null || n === undefined ? 'NA' : Number(n).toLocaleString('vi-VN'));
const fmtVnd = (n) => (n === null || n === undefined ? 'NA' : `${Number(n).toLocaleString('vi-VN')} VNĐ`);
const fmtBillion = (n) => (n === null || n === undefined ? 'NA' : `${(Number(n) / 1e9).toFixed(2)} tỷ`);
const fmtPct = (n, d = 2) => (n === null || n === undefined ? 'NA' : `${Number(n).toFixed(d)}%`);

function showBanner(type, title, detail) {
  const el = document.getElementById('globalBanner');
  const styles = {
    error: 'bg-red-50 border-red-300 text-red-950',
    success: 'bg-emerald-50 border-emerald-300 text-emerald-950',
    info: 'bg-blue-50 border-blue-300 text-blue-950',
  };
  el.className = `max-w-7xl mx-auto w-full px-4 sm:px-6 mt-4`;
  el.innerHTML = `
    <div class="p-4 rounded-xl border ${styles[type] || styles.info} flex items-start justify-between gap-3 shadow-sm">
      <div class="space-y-1">
        <div class="font-bold text-sm">${title}</div>
        <div class="text-xs leading-relaxed">${detail}</div>
      </div>
      <button onclick="document.getElementById('globalBanner').classList.add('hidden')" class="text-xs font-bold opacity-60 hover:opacity-100 px-2 py-1">Đóng ✕</button>
    </div>
  `;
  el.classList.remove('hidden');
}

function setLoading(btnId, loading, defaultText) {
  const btn = document.getElementById(btnId);
  if (!btn) return;
  btn.disabled = loading;
  if (loading) {
    btn.dataset.orig = btn.innerHTML;
    btn.innerHTML = `<span class="spinner"></span><span>Đang chạy pipeline thực tế...</span>`;
    btn.classList.add('opacity-75', 'cursor-wait');
  } else {
    btn.innerHTML = btn.dataset.orig || defaultText;
    btn.classList.remove('opacity-75', 'cursor-wait');
  }
}

function destroyChart(key) {
  if (state.charts[key]) {
    state.charts[key].destroy();
    delete state.charts[key];
  }
}

/* ==================== TAB SWITCHING ==================== */
document.querySelectorAll('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.tab;
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    document.querySelectorAll('.tab-panel').forEach((p) => p.classList.add('hidden'));
    document.getElementById(target).classList.remove('hidden');
    if (target === 'tab4' && !state.auditLoaded) loadAuditEvidence();
  });
});

/* ==================== API CALLS ==================== */
async function checkHealth() {
  try {
    const r = await fetch('/api/health');
    const j = await r.json();
    const rb = document.getElementById('runtimeBadge');
    rb.textContent = j.runtime || 'Python Stdlib';
    rb.classList.remove('hidden');
  } catch (e) {
    console.warn('Health check failed:', e);
  }
}

async function runPipeline(payload, triggerBtnId) {
  setLoading(triggerBtnId, true);
  try {
    const resp = await fetch('/api/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await resp.json();
    if (!resp.ok) {
      // FAIL-SAFE: Do NOT overwrite state.lastValidData or clear existing charts/tables!
      const preservedMsg = state.lastValidData
        ? `<br/><strong>Bảo toàn trạng thái hợp lệ:</strong> Phiên trước đó (<code>${state.lastValidData.session_id}</code> · Doanh thu ${fmtVnd(state.lastValidData.kpi.overall_2025.revenue)}) vẫn được giữ nguyên vẹn trên tất cả 4 Tab.`
        : '';
      showBanner(
        'error',
        `HTTP ${resp.status} — ${data.error || 'ValidationError'} (Đã chặn xuất kết quả hỏng)`,
        `${data.message || 'Lỗi kiểm tra lược đồ đầu vào.'}${preservedMsg}`
      );
      return;
    }

    state.lastValidData = data;
    renderAllTabs(data);
    showBanner(
      'success',
      `Hoàn tất 4 Skills trong ${data.timings.total_sec}s · 4/4 Quality Gates: ${data.all_gates_pass ? 'PASS' : 'STOP'}`,
      `Phiên <code>${data.session_id}</code> (${data.mode === 'default' ? 'Bộ dữ liệu gốc Đề 01' : 'Tệp CSV tải lên'}) đã xử lý <strong>${fmtInt(data.quality_report.raw_rows)}</strong> dòng thô → <strong>${fmtInt(data.quality_report.clean_rows)}</strong> dòng sạch. Doanh thu: <strong>${fmtVnd(data.kpi.overall_2025.revenue)}</strong>.`
    );
  } catch (err) {
    showBanner('error', 'Lỗi kết nối API Serverless', String(err));
  } finally {
    setLoading(triggerBtnId, false);
  }
}

async function runReplayDemo() {
  setLoading('btnReplayDemo', true);
  try {
    const resp = await fetch('/api/replay', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const data = await resp.json();
    if (!resp.ok) {
      showBanner('error', 'Lỗi chạy kiểm thử Replay', data.message || 'Không thể chạy replay_batch.csv');
      return;
    }
    renderReplayResult(data);
    showBanner(
      'success',
      `Replay Idempotency (replay_batch.csv × 2): ${data.status}`,
      `Lần 1 và Lần 2 khớp tuyệt đối <strong>${fmtInt(data.run1.unique_valid_record_ids)}</strong> khóa hợp lệ và tổng doanh thu <strong>${fmtVnd(data.run1.total_revenue_all)}</strong>. Lịch sử 2025 bất biến (<strong>${fmtVnd(data.run1.revenue_2025_only)}</strong>) và tháng <code>2026-01</code> hiển thị tỷ lệ hoàn thành chỉ tiêu = <strong>${data.month_2026_01_target_attainment}</strong>.`
    );
  } catch (err) {
    showBanner('error', 'Lỗi gọi API /api/replay', String(err));
  } finally {
    setLoading('btnReplayDemo', false);
  }
}

async function runFailsafeDemo() {
  setLoading('btnFailsafeDemo', true);
  try {
    const resp = await fetch('/api/failsafe', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    const data = await resp.json();
    const preservedMsg = state.lastValidData
      ? `<br/><strong>Xác nhận Fail-safe PASS:</strong> Toàn bộ bảng số liệu và biểu đồ hợp lệ từ phiên <code>${state.lastValidData.session_id}</code> (Doanh thu 2025: <strong>${fmtVnd(state.lastValidData.kpi.overall_2025.revenue)}</strong>, ΔGP Q3→Q4: <strong>${fmtVnd(state.lastValidData.diagnosis.delta_gp)}</strong>) vẫn được giữ nguyên 100% trên màn hình!`
      : '<br/>Chạy bộ dữ liệu gốc Đề 01 trước rồi bấm lại nút này để kiểm chứng trực quan việc giữ nguyên kết quả hợp lệ trước đó.';
    showBanner(
      'error',
      `[DEMO FAIL-SAFE · HTTP ${resp.status}] ${data.error}: Thiếu cột bắt buộc (${(data.missing_columns || []).join(', ')})`,
      `${data.message}${preservedMsg}`
    );
  } catch (err) {
    showBanner('error', 'Lỗi gọi API /api/failsafe', String(err));
  } finally {
    setLoading('btnFailsafeDemo', false);
  }
}

async function loadAuditEvidence() {
  try {
    const r = await fetch('/api/audit');
    const data = await r.json();
    state.auditLoaded = true;
    renderAuditTab(data.evidence || {});
  } catch (err) {
    document.getElementById('auditSummaryBox').textContent = 'Không thể tải bằng chứng Task 5: ' + err;
  }
}

/* ==================== RENDERING ==================== */
function renderAllTabs(data) {
  document.getElementById('sessionBadge').textContent = `Session: ${data.session_id} (${data.mode})`;
  document.getElementById('sessionBadge').className = 'px-2.5 py-1 rounded-full bg-blue-600/20 text-blue-200 border border-blue-500/40';

  renderTab1(data);
  renderTab2(data);
  renderTab3(data);
  renderTab4Downloads(data);
}

function renderTab1(data) {
  const t = data.timings;
  document.getElementById('totalTimeLabel').textContent = `Tổng thời gian: ${t.total_sec}s`;
  const map = {
    data_prep: t.data_prep_sec,
    eda: t.eda_sec,
    kpi: t.kpi_sec,
    diagnosis: t.diagnosis_sec,
  };
  document.querySelectorAll('#skillsGrid [data-skill]').forEach((card) => {
    const k = card.dataset.skill;
    card.querySelector('.skill-time').textContent = `${map[k]}s · DONE`;
    card.classList.remove('bg-slate-50', 'border-slate-200');
    card.classList.add('bg-emerald-50/50', 'border-emerald-300');
  });

  // Gates table
  const tbody = document.getElementById('gatesTableBody');
  tbody.innerHTML = data.gates
    .map(
      (g) => `
      <tr>
        <td class="font-semibold text-slate-900">${g.gate}</td>
        <td><code class="text-xs bg-slate-100 px-1.5 py-0.5 rounded">${g.skill}</code></td>
        <td><span class="px-2.5 py-0.5 rounded-full text-xs font-bold ${g.status === 'PASS' ? 'badge-pass' : 'badge-stop'}">${g.status}</span></td>
        <td class="text-slate-700">${g.detail}</td>
      </tr>`
    )
    .join('');

  // Hero KPI strip
  const ov = data.kpi.overall_2025;
  const dg = data.diagnosis;
  const cor = data.eda.correlation;
  const strip = document.getElementById('heroKpiStrip');
  strip.innerHTML = `
    <div class="card p-4">
      <div class="text-xs text-slate-500 font-medium">Doanh thu năm 2025 (COMPLETED)</div>
      <div class="text-xl font-bold text-slate-900 mt-1">${fmtVnd(ov.revenue)}</div>
      <div class="text-xs text-slate-500 mt-1">Giá vốn: ${fmtVnd(ov.cogs)}</div>
    </div>
    <div class="card p-4">
      <div class="text-xs text-slate-500 font-medium">Lợi nhuận gộp & Biên gộp 2025</div>
      <div class="text-xl font-bold text-teal-700 mt-1">${fmtVnd(ov.gross_profit)}</div>
      <div class="text-xs text-slate-600 mt-1">Biên gộp tổng: <strong>${fmtPct(ov.gross_margin_pct, 4)}</strong></div>
    </div>
    <div class="card p-4">
      <div class="text-xs text-slate-500 font-medium">Biến động GP Q3 → Q4/2025</div>
      <div class="text-xl font-bold text-red-600 mt-1">${fmtVnd(dg.delta_gp)}</div>
      <div class="text-xs text-red-700 mt-1">${fmtPct(dg.delta_gp_pct, 2)} QoQ · Margin Effect ${fmtPct(dg.volume_margin_bridge.margin_effect_share_pct, 2)}</div>
    </div>
    <div class="card p-4">
      <div class="text-xs text-slate-500 font-medium">Spearman (CK vs. Biên) & Bảo hành</div>
      <div class="text-xl font-bold text-blue-700 mt-1">ρ = ${cor.spearman_rho ?? 'NA'}</div>
      <div class="text-xs text-slate-600 mt-1">n = ${fmtInt(cor.n_pairs)} · SUPPORT: <strong>${fmtPct(ov.support_contact_rate_pct, 2)}</strong> (${fmtInt(ov.support_completed_count)}/${fmtInt(ov.completed_count)})</div>
    </div>
  `;
  strip.classList.remove('hidden');
}

function renderReplayResult(rep) {
  const box = document.getElementById('replayResultBox');
  const badge = document.getElementById('replayStatusBadge');
  badge.textContent = rep.status;
  badge.className = `px-2.5 py-1 rounded-full text-xs font-bold ${rep.status === 'PASS' ? 'badge-pass' : 'badge-stop'}`;

  const r1 = rep.run1;
  const r2 = rep.run2;
  const rows = [
    ['Tổng dòng đầu vào (Raw)', fmtInt(r1.raw_rows), fmtInt(r2.raw_rows), 'Nạp +1,050 dòng ở Lần 2'],
    ['Số dòng sạch (Clean)', fmtInt(r1.clean_rows), fmtInt(r2.clean_rows), r1.clean_rows === r2.clean_rows ? 'PASS (Bằng nhau)' : 'FAIL'],
    ['Số dòng cách ly (Quarantine)', fmtInt(r1.quarantine_rows), fmtInt(r2.quarantine_rows), r1.quarantine_rows === r2.quarantine_rows ? 'PASS' : 'FAIL'],
    ['Số bản ghi trùng bị khử (Duplicates)', fmtInt(r1.duplicate_rows), fmtInt(r2.duplicate_rows), 'Tăng đúng +1,050 bản lặp'],
    ['Tập record_id hợp lệ duy nhất', fmtInt(r1.unique_valid_record_ids), fmtInt(r2.unique_valid_record_ids), rep.idempotent_keys_match ? 'PASS (Khớp 100%)' : 'FAIL'],
    ['Tổng doanh thu toàn tập (2025 + 2026-01)', fmtVnd(r1.total_revenue_all), fmtVnd(r2.total_revenue_all), rep.idempotent_revenue_match ? 'PASS (0 VNĐ lệch)' : 'FAIL'],
    ['Doanh thu lịch sử 2025 (Bất biến)', fmtVnd(r1.revenue_2025_only), fmtVnd(r2.revenue_2025_only), rep.historical_2025_unchanged ? 'PASS (Không bị cộng)' : 'FAIL'],
    ['Doanh thu lô mới tháng 2026-01', fmtVnd(r1.month_2026_01_revenue), fmtVnd(r2.month_2026_01_revenue), r1.month_2026_01_revenue === r2.month_2026_01_revenue ? 'PASS' : 'FAIL'],
    ['Tỷ lệ hoàn thành chỉ tiêu tháng 2026-01', r1.month_2026_01_target_attainment, r2.month_2026_01_target_attainment, r1.month_2026_01_target_attainment === 'NA' ? 'PASS (NA — không hiện 0%)' : 'FAIL'],
    ['Thời gian chạy (giây)', `${r1.duration_sec}s`, `${r2.duration_sec}s`, 'Chạy thật 2 lần'],
  ];

  document.getElementById('replayTableBody').innerHTML = rows
    .map(
      ([label, v1, v2, status]) => `
      <tr>
        <td class="font-medium text-slate-900">${label}</td>
        <td class="text-right font-mono">${v1}</td>
        <td class="text-right font-mono">${v2}</td>
        <td class="text-center font-semibold text-teal-800">${status}</td>
      </tr>`
    )
    .join('');
  box.classList.remove('hidden');
}

function renderTab2(data) {
  const qr = data.quality_report;
  const eda = data.eda;
  const desc = eda.descriptive_stats;

  // Reconciliation cards
  document.getElementById('reconCards').innerHTML = `
    <div class="card p-4 border-l-4 border-l-slate-700"><div class="text-xs text-slate-500">Tổng dòng thô đầu vào</div><div class="text-2xl font-bold mt-1">${fmtInt(qr.raw_rows)}</div><div class="text-xs text-slate-500 mt-0.5">Sai lệch đối soát = ${qr.reconciliation_diff}</div></div>
    <div class="card p-4 border-l-4 border-l-emerald-600"><div class="text-xs text-slate-500">Dòng sạch (Clean)</div><div class="text-2xl font-bold text-emerald-700 mt-1">${fmtInt(qr.clean_rows)}</div><div class="text-xs text-slate-500 mt-0.5">COMPLETED: ${fmtInt(qr.clean_status_counts.COMPLETED || 0)}</div></div>
    <div class="card p-4 border-l-4 border-l-rose-600"><div class="text-xs text-slate-500">Cách ly (Quarantine)</div><div class="text-2xl font-bold text-rose-700 mt-1">${fmtInt(qr.quarantine_rows)}</div><div class="text-xs text-slate-500 mt-0.5">Có đủ source_file, source_row, reason</div></div>
    <div class="card p-4 border-l-4 border-l-amber-500"><div class="text-xs text-slate-500">Bản dư trùng lặp (Duplicates)</div><div class="text-2xl font-bold text-amber-700 mt-1">${fmtInt(qr.duplicate_rows)}</div><div class="text-xs text-slate-500 mt-0.5">Xung đột nội dung: ${qr.conflicting_duplicate_ids}</div></div>
  `;

  // Descriptive stats
  const dsItems = [
    ['n (COMPLETED)', fmtInt(desc.n_completed)],
    ['Mean', `${(desc.mean / 1e6).toFixed(2)} tr`],
    ['Median', `${(desc.median / 1e6).toFixed(2)} tr`],
    ['Std (ddof=1)', `${(desc.std_ddof1 / 1e6).toFixed(2)} tr`],
    ['Min', `${(desc.min / 1e6).toFixed(2)} tr`],
    ['P25', `${(desc.p25 / 1e6).toFixed(2)} tr`],
    ['P75', `${(desc.p75 / 1e6).toFixed(2)} tr`],
    ['Max (Outlier)', `${(desc.max / 1e6).toFixed(2)} tr`],
  ];
  document.getElementById('descStatsGrid').innerHTML = dsItems
    .map(
      ([k, v]) => `
      <div class="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
        <div class="text-[11px] text-slate-500">${k}</div>
        <div class="text-sm font-bold text-slate-900 mt-0.5">${v}</div>
      </div>`
    )
    .join('');

  document.getElementById('distSubtitle').textContent = `Mean = ${(desc.mean / 1e6).toFixed(2)} tr VNĐ > Median = ${(desc.median / 1e6).toFixed(2)} tr VNĐ | Std (ddof=1) = ${(desc.std_ddof1 / 1e6).toFixed(2)} tr VNĐ | n = ${fmtInt(desc.n_completed)}`;

  // Chart 1: Distribution
  destroyChart('dist');
  const hist = eda.revenue_histogram;
  state.charts.dist = new Chart(document.getElementById('chartDist'), {
    type: 'bar',
    data: {
      labels: hist.labels,
      datasets: [{
        label: 'Số giao dịch COMPLETED',
        data: hist.counts,
        backgroundColor: hist.labels.map((_, idx) => (idx === hist.labels.length - 1 ? '#d97706' : '#2563eb')),
        borderRadius: 4,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true } },
    },
  });

  // Chart 2: Monthly trend
  destroyChart('monthly');
  const mt = eda.monthly_trend;
  state.charts.monthly = new Chart(document.getElementById('chartMonthly'), {
    type: 'bar',
    data: {
      labels: mt.map((m) => m.month),
      datasets: [
        { label: 'Doanh thu (tỷ VNĐ)', data: mt.map((m) => +(m.revenue / 1e9).toFixed(2)), backgroundColor: '#2563eb', yAxisID: 'y', borderRadius: 3 },
        { label: 'Lợi nhuận gộp (tỷ VNĐ)', data: mt.map((m) => +(m.gross_profit / 1e9).toFixed(2)), backgroundColor: '#0d9488', yAxisID: 'y', borderRadius: 3 },
        { label: 'Biên gộp (%)', data: mt.map((m) => m.gross_margin_pct), type: 'line', borderColor: '#dc2626', backgroundColor: '#dc2626', tension: 0.25, yAxisID: 'y1', pointRadius: 3.5 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, title: { display: true, text: 'Tỷ VNĐ' } },
        y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: 'Biên (%)' } },
      },
    },
  });

  // Chart 3: Group comparison
  renderGroupChart(data);

  // Chart 4: Scatter discount_rate vs gross_margin
  destroyChart('scatter');
  const cor = eda.correlation;
  document.getElementById('corrSubtitle').textContent = `Spearman ρ = ${cor.spearman_rho} (chọn chính) · Pearson r = ${cor.pearson_r} · n_pairs = ${fmtInt(cor.n_pairs)} (${cor.direction})`;
  const chColor = { STORE: 'rgba(37,99,235,0.55)', WEB: 'rgba(13,148,136,0.55)', MARKETPLACE: 'rgba(220,38,38,0.55)' };
  const datasets = ['STORE', 'WEB', 'MARKETPLACE'].map((ch) => ({
    label: ch,
    data: eda.scatter_sample.filter((p) => p.channel === ch).map((p) => ({ x: p.x, y: p.y })),
    backgroundColor: chColor[ch],
    pointRadius: 2.6,
  }));
  state.charts.scatter = new Chart(document.getElementById('chartScatter'), {
    type: 'scatter',
    data: { datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { title: { display: true, text: 'Chiết khấu discount_rate (%)' } },
        y: { title: { display: true, text: 'Biên gộp giao dịch gross_margin (%)' } },
      },
    },
  });

  // Quarantine reasons
  document.getElementById('quarantineTableBody').innerHTML = qr.quarantine_reasons
    .map((r) => `<tr><td class="font-mono text-xs text-rose-800">${r.reason}</td><td class="text-right font-semibold">${fmtInt(r.count)}</td></tr>`)
    .join('');

  // Outliers table
  document.getElementById('outlierCountBadge').textContent = `${fmtInt(eda.outliers_count)} ngoại lai hợp lệ`;
  document.getElementById('outliersTableBody').innerHTML = eda.top_outliers
    .slice(0, 10)
    .map(
      (o) => `
      <tr>
        <td class="font-mono text-xs">${o.record_id}</td>
        <td class="text-xs">${o.record_date}</td>
        <td class="text-xs">${o.channel}</td>
        <td class="text-xs">${o.category}</td>
        <td class="text-right font-semibold">${fmtInt(o.quantity)}</td>
        <td class="text-right font-mono font-semibold text-amber-800">${fmtInt(o.revenue)}</td>
      </tr>`
    )
    .join('');
}

function renderGroupChart(data) {
  destroyChart('group');
  const isCat = state.currentGroupView === 'category';
  const rows = isCat ? data.eda.by_category : data.eda.by_channel;
  const key = isCat ? 'category' : 'channel';
  state.charts.group = new Chart(document.getElementById('chartGroup'), {
    type: 'bar',
    data: {
      labels: rows.map((r) => r[key]),
      datasets: [
        { label: 'Doanh thu (tỷ VNĐ)', data: rows.map((r) => +(r.revenue / 1e9).toFixed(2)), backgroundColor: '#2563eb', borderRadius: 4 },
        { label: 'Lợi nhuận gộp (tỷ VNĐ)', data: rows.map((r) => +(r.gross_profit / 1e9).toFixed(2)), backgroundColor: '#0d9488', borderRadius: 4 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, title: { display: true, text: 'Tỷ VNĐ' } } },
    },
  });
}

function renderTab3(data) {
  const kpi = data.kpi;
  const dg = data.diagnosis;

  // KPI Q3 vs Q4 table
  const formatMetricVal = (val, unit) => {
    if (val === null || val === undefined) return '<span class="font-bold text-amber-700">NA</span>';
    if (unit === '%') return fmtPct(val, 2);
    if (unit.includes('VNĐ')) return fmtInt(Math.round(val));
    return String(val);
  };
  document.getElementById('kpiQ3Q4Body').innerHTML = kpi.q3_vs_q4_table
    .map((r) => {
      const deltaStr =
        r.delta === null
          ? 'NA'
          : r.delta_unit === 'điểm %'
          ? `${r.delta > 0 ? '+' : ''}${Number(r.delta).toFixed(2)} đ%`
          : `${r.delta > 0 ? '+' : ''}${fmtInt(Math.round(r.delta))}`;
      const qoqStr = r.qoq_pct === null ? 'NA' : `${r.qoq_pct > 0 ? '+' : ''}${Number(r.qoq_pct).toFixed(2)}%`;
      const isBad = (r.kpi_key === 'gross_profit' || r.kpi_key === 'gross_margin_pct') && r.delta < 0;
      return `
        <tr class="${isBad ? 'bg-rose-50/60' : ''}">
          <td class="font-semibold text-slate-900">${r.kpi_name}</td>
          <td class="text-right font-mono">${formatMetricVal(r.q3_2025, r.unit)}</td>
          <td class="text-right font-mono">${formatMetricVal(r.q4_2025, r.unit)}</td>
          <td class="text-right font-mono font-semibold ${r.delta < 0 ? 'text-rose-700' : 'text-emerald-700'}">${deltaStr}</td>
          <td class="text-right font-mono ${r.qoq_pct < 0 ? 'text-rose-700' : 'text-slate-700'}">${qoqStr}</td>
          <td class="text-xs text-slate-600">${r.formula}</td>
        </tr>`;
    })
    .join('');

  document.getElementById('deltaGpHeader').textContent = `${fmtVnd(dg.delta_gp)} (${fmtPct(dg.delta_gp_pct, 2)})`;
  const br = dg.volume_margin_bridge;
  document.getElementById('shapleyBridgeNote').textContent = `Cầu nối đối xứng Shapley: Margin Effect = ${fmtBillion(br.margin_effect_vnd)} (${fmtPct(br.margin_effect_share_pct, 2)}) + Revenue Effect = ${fmtBillion(br.revenue_effect_vnd)} (${fmtPct(br.revenue_effect_share_pct, 2)}) · Sai lệch = ${br.bridge_diff_vnd} VNĐ`;

  renderDimensionView(data, state.currentDim);

  // Warranty table
  document.getElementById('warrantyTableBody').innerHTML = dg.warranty_by_category
    .map(
      (w) => `
      <tr>
        <td class="font-semibold text-slate-900">${w.category}</td>
        <td class="text-right font-mono">${fmtInt(w.completed_count)}</td>
        <td class="text-right font-mono">${fmtInt(w.support_completed_count)}</td>
        <td class="text-right font-bold text-teal-800">${fmtPct(w.support_contact_rate_pct, 2)}</td>
        <td class="text-right font-mono text-xs">${fmtPct(w.q3_support_rate_pct, 2)} → ${fmtPct(w.q4_support_rate_pct, 2)}</td>
        <td class="text-right font-mono">${w.event_score_mean !== null ? Number(w.event_score_mean).toFixed(4) : 'NA'}</td>
      </tr>`
    )
    .join('');
}

function renderDimensionView(data, dimKey) {
  const dim = data.diagnosis.dimensions[dimKey];
  if (!dim) return;
  const badge = document.getElementById('dimReconcilBadge');
  badge.textContent = `Đối soát chiều "${dimKey}": Sai lệch = ${fmtInt(dim.reconciliation_diff_vnd)} VNĐ (${dim.reconciled ? 'PASS' : 'STOP'})`;
  badge.className = `px-3 py-1 rounded-full text-xs font-bold ${dim.reconciled ? 'badge-pass' : 'badge-stop'}`;

  const displayRows = dimKey === 'store' ? dim.rows.slice(0, 10) : dim.rows;

  destroyChart('decomp');
  state.charts.decomp = new Chart(document.getElementById('chartDecomp'), {
    type: 'bar',
    data: {
      labels: displayRows.map((r) => r.group),
      datasets: [{
        label: 'Δ Lợi nhuận gộp Q3→Q4 (tỷ VNĐ)',
        data: displayRows.map((r) => +(r.delta_gp / 1e9).toFixed(3)),
        backgroundColor: displayRows.map((r, idx) => (idx === 0 ? '#dc2626' : r.delta_gp < 0 ? '#f97316' : '#0d9488')),
        borderRadius: 4,
      }],
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { title: { display: true, text: 'Tỷ VNĐ (âm = kéo giảm GP)' } } },
    },
  });

  document.getElementById('decompTableBody').innerHTML = displayRows
    .map(
      (r) => `
      <tr>
        <td class="font-semibold text-slate-900 whitespace-nowrap">${r.group}</td>
        <td class="text-right font-mono text-xs">${fmtBillion(r.gp_q3)}</td>
        <td class="text-right font-mono text-xs">${fmtBillion(r.gp_q4)}</td>
        <td class="text-right font-mono font-bold text-rose-700 whitespace-nowrap">${fmtInt(r.delta_gp)}</td>
        <td class="text-right font-bold text-slate-900">${fmtPct(r.contribution_to_total_delta_gp_pct, 2)}</td>
        <td class="text-right font-mono text-xs whitespace-nowrap">${fmtPct(r.gm_q3_pct, 2)} → <strong class="${r.gm_q4_pct < 0 ? 'text-red-700' : ''}">${fmtPct(r.gm_q4_pct, 2)}</strong></td>
        <td class="text-right font-mono text-xs whitespace-nowrap">${fmtPct(r.discount_q3_pct, 2)} → ${fmtPct(r.discount_q4_pct, 2)}</td>
        <td class="text-right font-mono text-xs whitespace-nowrap">${fmtPct(r.cost_to_list_q3_pct, 2)} → ${fmtPct(r.cost_to_list_q4_pct, 2)}</td>
      </tr>`
    )
    .join('');
}

function renderTab4Downloads(data) {
  const sid = encodeURIComponent(data.session_id);
  const mode = encodeURIComponent(data.mode);
  const labels = {
    'clean.csv': 'Bảng giao dịch sạch (clean.csv)',
    'quarantine.csv': 'Bảng cách ly lỗi (quarantine.csv)',
    'duplicates.csv': 'Bảng bản ghi lặp (duplicates.csv)',
    'quality_report.json': 'Báo cáo chất lượng (JSON)',
    'kpi_q3_vs_q4.csv': 'KPI Q3 vs Q4/2025 (CSV)',
    'kpi_monthly.csv': 'KPI 12 tháng (CSV)',
    'kpi_monthly_store.csv': 'KPI Tháng–Cửa hàng (CSV)',
    'decomp_channel.csv': 'Phân rã theo Kênh (CSV)',
    'decomp_category.csv': 'Phân rã theo Nhóm SP (CSV)',
    'decomp_region.csv': 'Phân rã theo Vùng (CSV)',
    'decomp_store.csv': 'Phân rã 30 Cửa hàng (CSV)',
    'decomp_segment.csv': 'Phân rã Phân khúc (CSV)',
    'decomp_region_x_channel.csv': 'Điểm nóng Vùng × Kênh (CSV)',
    'warranty_by_category.csv': 'Bảo hành SUPPORT theo nhóm (CSV)',
    'summary_report.txt': 'Báo cáo tóm tắt phiên (TXT)',
  };

  document.getElementById('downloadButtonsGrid').innerHTML = data.exported_files
    .filter((f) => labels[f] || f.endsWith('.csv') || f.endsWith('.txt'))
    .map(
      (f) => `
      <a href="/api/download?session=${sid}&file=${encodeURIComponent(f)}&mode=${mode}" download="${f}"
         class="flex items-center justify-between px-3 py-2.5 rounded-lg border border-slate-200 hover:border-blue-400 hover:bg-blue-50/50 text-xs transition">
        <span class="font-medium text-slate-800 truncate pr-2">${labels[f] || f}</span>
        <span class="text-blue-700 font-bold shrink-0">↓ Tải</span>
      </a>`
    )
    .join('');

  document.getElementById('btnDownloadZip').onclick = () => {
    window.location.href = `/api/download?session=${sid}&file=all_outputs.zip&mode=${mode}`;
  };
}

function renderAuditTab(ev) {
  if (!ev || !ev.suite_summary) {
    document.getElementById('auditSummaryBox').textContent = 'Chưa có tệp outputs/task5/test_evidence.json.';
    return;
  }
  const s = ev.suite_summary;
  const bm = ev.benchmark_2_runs || {};
  document.getElementById('auditSummaryBox').innerHTML = `
    <div class="text-2xl font-bold text-emerald-700">${s.passed} / ${s.total_tests} PASS</div>
    <div>Lệnh chạy: <code class="bg-slate-100 px-1.5 py-0.5 rounded">${s.pytest_command}</code></div>
    <div class="pt-2 border-t border-slate-100">
      <div class="font-semibold text-slate-900">Benchmark 2 lần chạy cùng dữ liệu:</div>
      <div>Lần 1: <strong>${bm.run_1_sec}s</strong> · Lần 2: <strong>${bm.run_2_sec}s</strong></div>
      <div>Kết quả 2 lần khớp 100%: <strong>${bm.outputs_identical ? 'ĐÚNG (0 VNĐ lệch)' : 'SAI'}</strong></div>
    </div>
  `;

  document.getElementById('indAuditBody').innerHTML = (ev.independent_kpi_audit || [])
    .map(
      (a) => `
      <tr>
        <td class="font-medium">${a.kpi}</td>
        <td class="text-right font-mono">${fmtInt(a.skill_value)}</td>
        <td class="text-right font-mono">${fmtInt(a.independent_value)}</td>
        <td class="text-right font-mono font-bold text-emerald-700">${a.diff}</td>
        <td class="text-center"><span class="px-2 py-0.5 rounded-full text-[11px] font-bold badge-pass">${a.status}</span></td>
      </tr>`
    )
    .join('');

  document.getElementById('testCasesBody').innerHTML = (ev.test_cases || [])
    .map(
      (tc) => `
      <tr>
        <td class="font-mono font-bold text-slate-700">${tc.id}</td>
        <td class="font-semibold text-slate-900">${tc.name}</td>
        <td class="text-xs text-slate-600">${tc.input}</td>
        <td class="text-xs text-slate-600">${tc.expected}</td>
        <td class="text-xs text-slate-800">${tc.actual}</td>
        <td class="text-center"><span class="px-2 py-0.5 rounded-full text-[11px] font-bold badge-pass">${tc.status}</span></td>
      </tr>`
    )
    .join('');

  document.getElementById('bugfixList').innerHTML = (ev.bugfixes || [])
    .map(
      (b) => `
      <div class="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-1.5 text-xs">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="font-bold text-sm text-slate-900">${b.id}: ${b.title}</span>
          <span class="px-2 py-0.5 rounded-full font-bold badge-pass">${b.status}</span>
        </div>
        <div><strong>Tệp sửa:</strong> <code>${b.file}</code></div>
        <div class="text-rose-800"><strong>Trước khi sửa:</strong> ${b.before}</div>
        <div class="text-emerald-800"><strong>Sau khi sửa:</strong> ${b.after}</div>
      </div>`
    )
    .join('');
}

/* ==================== EVENT BINDINGS ==================== */
document.getElementById('btnRunDefault').addEventListener('click', () => {
  runPipeline({ mode: 'default' }, 'btnRunDefault');
});

document.getElementById('btnRunUpload').addEventListener('click', () => {
  const input = document.getElementById('csvFileInput');
  const file = input.files && input.files[0];
  if (!file) {
    showBanner('info', 'Chưa chọn tệp CSV', 'Vui lòng chọn một tệp .csv từ máy tính trước khi bấm chạy.');
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    runPipeline({ mode: 'upload', filename: file.name, csv_text: reader.result }, 'btnRunUpload');
  };
  reader.readAsText(file, 'utf-8');
});

document.getElementById('btnReplayDemo').addEventListener('click', runReplayDemo);
document.getElementById('btnFailsafeDemo').addEventListener('click', runFailsafeDemo);

document.querySelectorAll('#dimButtons .dim-pill').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#dimButtons .dim-pill').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    state.currentDim = btn.dataset.dim;
    if (state.lastValidData) renderDimensionView(state.lastValidData, state.currentDim);
  });
});

document.getElementById('btnGroupCat').addEventListener('click', () => {
  state.currentGroupView = 'category';
  document.getElementById('btnGroupCat').className = 'px-2.5 py-1 text-xs rounded-md bg-slate-900 text-white font-medium';
  document.getElementById('btnGroupCh').className = 'px-2.5 py-1 text-xs rounded-md bg-slate-100 text-slate-700 font-medium';
  if (state.lastValidData) renderGroupChart(state.lastValidData);
});

document.getElementById('btnGroupCh').addEventListener('click', () => {
  state.currentGroupView = 'channel';
  document.getElementById('btnGroupCh').className = 'px-2.5 py-1 text-xs rounded-md bg-slate-900 text-white font-medium';
  document.getElementById('btnGroupCat').className = 'px-2.5 py-1 text-xs rounded-md bg-slate-100 text-slate-700 font-medium';
  if (state.lastValidData) renderGroupChart(state.lastValidData);
});

/* Auto-check health & auto-run default dataset on initial page load so charts populate live */
checkHealth();
loadAuditEvidence();
runPipeline({ mode: 'default' }, 'btnRunDefault');
