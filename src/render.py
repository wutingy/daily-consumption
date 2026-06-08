"""
Generate a self-contained HTML report from parsed statement data.
"""

import json
import os


_HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>HSBC 消費分析</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.min.js"></script>
<style>
  :root {
    --red: #db0011;
    --dark: #1a1a2e;
    --card-bg: #ffffff;
    --bg: #f4f5f7;
    --text: #333;
    --muted: #888;
    --border: #e0e0e0;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, 'Segoe UI', sans-serif; background: var(--bg); color: var(--text); }

  /* ── Header ── */
  header {
    background: var(--dark);
    color: #fff;
    padding: 16px 24px;
    display: flex;
    align-items: center;
    gap: 12px;
  }
  header h1 { font-size: 1.1rem; font-weight: 600; }
  .hsbc-logo {
    background: var(--red);
    color: #fff;
    font-weight: 800;
    font-size: 0.85rem;
    padding: 4px 8px;
    border-radius: 3px;
  }

  /* ── Month tabs ── */
  .tabs {
    background: #fff;
    border-bottom: 1px solid var(--border);
    padding: 0 24px;
    display: flex;
    gap: 4px;
    overflow-x: auto;
  }
  .tab-btn {
    padding: 12px 20px;
    border: none;
    background: none;
    cursor: pointer;
    font-size: 0.9rem;
    color: var(--muted);
    border-bottom: 3px solid transparent;
    white-space: nowrap;
  }
  .tab-btn.active {
    color: var(--red);
    border-bottom-color: var(--red);
    font-weight: 600;
  }

  /* ── Layout ── */
  main { max-width: 1100px; margin: 0 auto; padding: 24px 16px; }

  /* ── Summary cards ── */
  .cards {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
    gap: 12px;
    margin-bottom: 24px;
  }
  .cards-multi {
    display: grid;
    grid-template-columns: 88px repeat(4, 1fr);
    gap: 10px 12px;
    margin-bottom: 24px;
    align-items: stretch;
  }
  .cards-multi .bank-row-label {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    font-size: 0.75rem;
    font-weight: 700;
    padding-right: 6px;
    text-align: right;
    line-height: 1.3;
  }
  .card {
    background: var(--card-bg);
    border-radius: 8px;
    padding: 16px;
    box-shadow: 0 1px 4px rgba(0,0,0,.06);
  }
  .card-label { font-size: 0.75rem; color: var(--muted); margin-bottom: 6px; }
  .card-value { font-size: 1.5rem; font-weight: 700; }
  .card-value.red { color: var(--red); }
  .card-value.green { color: #28a745; }

  /* ── Charts row ── */
  .charts { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; margin-bottom: 24px; }
  @media (max-width: 800px) { .charts { grid-template-columns: 1fr 1fr; } }
  @media (max-width: 500px) { .charts { grid-template-columns: 1fr; } }
  .chart-card {
    background: var(--card-bg);
    border-radius: 8px;
    padding: 16px;
    box-shadow: 0 1px 4px rgba(0,0,0,.06);
  }
  .chart-card h3 { font-size: 0.85rem; color: var(--muted); margin-bottom: 12px; }

  /* ── Transaction table ── */
  .table-card {
    background: var(--card-bg);
    border-radius: 8px;
    padding: 16px;
    box-shadow: 0 1px 4px rgba(0,0,0,.06);
    overflow-x: auto;
  }
  .table-card h3 { font-size: 0.85rem; color: var(--muted); margin-bottom: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
  th { text-align: left; padding: 8px 10px; border-bottom: 2px solid var(--border); color: var(--muted); font-weight: 600; }
  td { padding: 8px 10px; border-bottom: 1px solid var(--border); }
  tr:last-child td { border-bottom: none; }
  tr:hover td { background: #fafafa; }
  .amt-neg { color: #28a745; font-weight: 600; }
  .amt-pos { color: var(--text); }
  .badge {
    font-size: 0.7rem;
    padding: 2px 6px;
    border-radius: 99px;
    font-weight: 600;
  }
  .badge-foreign { background: #fff3cd; color: #856404; }
  .badge-payment { background: #d4edda; color: #155724; }
  .badge-refund  { background: #fce7f3; color: #9d174d; }
  .badge-charge  { background: #e8f0fe; color: #1a56db; }
  .fraud-warning { color: #991b1b; font-size: 0.78rem; font-weight: 600; margin-left: 4px; }
  .merchant-unknown { color: var(--muted); font-style: italic; }

  /* ── Alert banner ── */
  .alert-banner {
    background: #fff3cd;
    border: 1px solid #ffc107;
    border-left: 4px solid #f59e0b;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 20px;
    display: none;
  }
  .alert-banner h4 { font-size: 0.85rem; color: #92400e; margin-bottom: 8px; }
  .alert-item {
    display: flex;
    justify-content: space-between;
    font-size: 0.85rem;
    padding: 3px 0;
    color: #78350f;
  }
  .alert-item span { font-weight: 700; }
  tr.alert-row td { background: #fffbeb !important; }
  tr.alert-row td:first-child { border-left: 3px solid #f59e0b; }

  /* ── Bank sections ── */
  .bank-section { margin-bottom: 28px; }
  .bank-section-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 16px;
    border-radius: 8px 8px 0 0;
    color: #fff;
  }
  .bank-section-header .bank-label { font-size: 0.9rem; font-weight: 700; }
  .bank-section-header .bank-total { margin-left: auto; font-size: 0.9rem; font-weight: 600; opacity: 0.9; }

  /* ── Card sections ── */
  .card-section { margin-bottom: 20px; }
  .card-section-header {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 16px;
    background: #f8f9fa;
    border-radius: 8px 8px 0 0;
    border: 1px solid var(--border);
    border-bottom: none;
  }
  .card-section-header h3 { font-size: 0.9rem; font-weight: 700; color: var(--text); }
  .card-section-header .section-total { margin-left: auto; font-size: 0.9rem; font-weight: 700; color: var(--red); }
  .card-section .table-card { border-radius: 0 0 8px 8px; margin-bottom: 0; }
  .sub-card-header { background: #eff6ff; border-color: #bfdbfe; }
  .sub-card-header h3 { color: #1d4ed8; }
  .cat-tag {
    font-size: 0.72rem;
    padding: 2px 7px;
    border-radius: 99px;
    font-weight: 600;
    white-space: nowrap;
  }

  /* ── Water bill monitor ── */
  .water-monitor {
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-left: 4px solid #3b82f6;
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 20px;
  }
  .water-monitor h4 { font-size: 0.88rem; font-weight: 700; color: #1e40af; margin-bottom: 10px; }
  .water-rows { display: flex; flex-wrap: wrap; gap: 8px; }
  .water-item {
    background: #fff;
    border: 1px solid #bfdbfe;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 0.82rem;
    display: flex;
    flex-direction: column;
    align-items: center;
    min-width: 100px;
  }
  .water-item .w-month { color: #64748b; font-size: 0.75rem; }
  .water-item .w-amount { font-weight: 700; color: #1e40af; }
  .water-item.w-high { border-color: #f59e0b; background: #fffbeb; }
  .water-item.w-high .w-amount { color: #b45309; }
  .water-warn {
    margin-top: 8px;
    font-size: 0.82rem;
    color: #92400e;
    background: #fef3c7;
    border-radius: 4px;
    padding: 4px 8px;
    display: none;
  }
</style>
</head>
<body>

<header>
  <h1>家用信用卡分析</h1>
</header>

<div class="tabs" id="tabs"></div>

<main>
  <div class="cards" id="cards"></div>
  <div class="alert-banner" id="alertBanner">
    <h4>⚠️ 異常訂閱警示 — 以下項目非預期訂閱，請確認</h4>
    <div id="alertList"></div>
  </div>
  <div class="water-monitor" id="waterMonitor" style="display:none">
    <h4>💧 水費監測（跨月比較）</h4>
    <div class="water-rows" id="waterRows"></div>
    <div class="water-warn" id="waterWarn"></div>
  </div>
  <div class="charts">
    <div class="chart-card">
      <h3>各月消費趨勢</h3>
      <canvas id="trendChart" height="200"></canvas>
    </div>
    <div class="chart-card">
      <h3>本月分類佔比</h3>
      <canvas id="pieChart" height="200"></canvas>
    </div>
    <div class="chart-card">
      <h3>本月每日消費分布</h3>
      <canvas id="dailyChart" height="200"></canvas>
    </div>
  </div>
  <div id="txSections"></div>
</main>

<script>
const DATA = __DATA__;

// Group entries by year_month (multiple banks can share same month)
const MONTHS = [...new Set(DATA.map(d => d.year_month))].sort();
const MONTH_DATA = MONTHS.map(m => DATA.filter(d => d.year_month === m));

const BANK_NAMES  = { hsbc: 'HSBC 御璽卡', cathay: '國泰世華' };
const BANK_COLORS = { hsbc: '#db0011',     cathay: '#006b3c'  };

function allTx(entries) {
  return entries.flatMap(e => e.transactions);
}

let currentIdx = MONTH_DATA.length - 1;
let trendChart = null;
let pieChart = null;
let dailyChart = null;

const CAT_COLORS = {
  '交通':    '#3b82f6',
  '電信':    '#8b5cf6',
  '訂閱服務':'#ec4899',
  '網購':    '#f97316',
  '外食':    '#ef4444',
  '旅遊':    '#06b6d4',
  '水電':    '#64748b',
  '醫療':    '#10b981',
  '保險':    '#6366f1',
  '稅費':    '#a16207',
  '超市/食材':'#84cc16',
  '運動用品':'#14b8a6',
  '手續費':  '#94a3b8',
  '其他':    '#d1d5db',
  '退款':    '#f9a8d4',
};

function catTag(cat) {
  const color = CAT_COLORS[cat] || '#d1d5db';
  return `<span class="cat-tag" style="background:${color}22;color:${color}">${cat}</span>`;
}

function fmt(n) {
  return Math.abs(n).toLocaleString('zh-TW');
}

function renderTabs() {
  const tabs = document.getElementById('tabs');
  tabs.innerHTML = MONTHS.map((m, i) => `
    <button class="tab-btn ${i === currentIdx ? 'active' : ''}"
            onclick="switchMonth(${i})">${m}</button>
  `).join('');
}

function renderAlerts(entries) {
  const alerts = allTx(entries).filter(t => t.alert);

  // HSBC-specific checks
  const hsbc = entries.find(e => (e.bank || 'hsbc') === 'hsbc');
  let overPay = false, paymentMismatch = false, cashbackMismatch = false;
  let autoDebit, prevBal, cashbackTotal, prevCashback, paymentCount;
  if (hsbc) {
    prevBal = hsbc.summary.previous_balance || 0;
    autoDebit = hsbc.transactions.find(t => t.merchant && t.merchant.startsWith('自動扣繳'));
    overPay = autoDebit && Math.abs(autoDebit.amount) > prevBal;

    paymentCount = hsbc.transactions.filter(t => t.category === '繳款/折抵').length;
    paymentMismatch = paymentCount !== 2;

    const monthIdx = MONTHS.indexOf(hsbc.year_month);
    const prevHsbc = monthIdx > 0 ? MONTH_DATA[monthIdx - 1].find(e => (e.bank || 'hsbc') === 'hsbc') : null;
    prevCashback = prevHsbc ? (prevHsbc.summary.cashback_balance || 0) : null;
    const cashbackTxs = hsbc.transactions.filter(t => t.merchant === '回饋金自動折抵');
    cashbackTotal = cashbackTxs.reduce((s, t) => s + Math.abs(t.amount), 0);
    cashbackMismatch = prevCashback !== null && cashbackTotal > 0 && cashbackTotal !== prevCashback;
  }

  const banner = document.getElementById('alertBanner');
  const list = document.getElementById('alertList');
  if (!alerts.length && !overPay && !cashbackMismatch && !paymentMismatch) {
    banner.style.display = 'none';
    return;
  }
  banner.style.display = 'block';
  let html = alerts.map(t =>
    `<div class="alert-item">
      <span>⚠ ${t.tx_date}</span>&nbsp;${t.merchant || '—'}
      <span>$${fmt(t.amount)}</span>
    </div>`
  ).join('');
  if (overPay) {
    html += `<div class="alert-item" style="color:#dc2626">
      <span>⚠ 自動扣款異常</span>&nbsp;${autoDebit.merchant} 扣款 $${fmt(Math.abs(autoDebit.amount))}，超過上月應繳 $${fmt(prevBal)}
    </div>`;
  }
  if (cashbackMismatch) {
    html += `<div class="alert-item" style="color:#dc2626">
      <span>⚠ 回饋金折抵異常</span>&nbsp;折抵 $${fmt(cashbackTotal)}，與上月回饋金 $${fmt(prevCashback)} 不符
    </div>`;
  }
  if (paymentMismatch) {
    html += `<div class="alert-item" style="color:#dc2626">
      <span>⚠ 繳款筆數異常</span>&nbsp;本期「繳款/折抵」共 ${paymentCount} 筆（預期 2 筆），請確認資料
    </div>`;
  }
  list.innerHTML = html;
}

function renderCards(entries) {
  const el = document.getElementById('cards');

  if (entries.length === 1) {
    el.className = 'cards';
    const e = entries[0];
    const s = e.summary;
    const txCount = e.transactions.filter(t => t.amount > 0 && !t.exclude_from_stats).length;
    el.innerHTML = `
      <div class="card"><div class="card-label">本期應繳總額</div><div class="card-value red">$${fmt(s.current_balance || 0)}</div></div>
      <div class="card"><div class="card-label">繳款截止日</div><div class="card-value" style="font-size:1.1rem">${s.due_date || '—'}</div></div>
      <div class="card"><div class="card-label">消費筆數</div><div class="card-value">${txCount}</div></div>
      <div class="card"><div class="card-label">本期回饋金</div><div class="card-value green">$${fmt(s.cashback_balance || 0)}</div></div>
    `;
    return;
  }

  // Multi-bank: 5-col grid (label + 4 cards), rows aligned
  el.className = 'cards-multi';
  let html = '';
  for (const e of entries) {
    const bank = e.bank || 'hsbc';
    const name = BANK_NAMES[bank] || bank;
    const color = BANK_COLORS[bank] || '#1a1a2e';
    const s = e.summary;
    const txCount = e.transactions.filter(t => t.amount > 0 && !t.exclude_from_stats).length;
    html += `<div class="bank-row-label" style="color:${color}">${name}</div>`;
    html += `<div class="card"><div class="card-label">本期應繳</div><div class="card-value red">$${fmt(s.current_balance || 0)}</div></div>`;
    html += `<div class="card"><div class="card-label">截止日</div><div class="card-value" style="font-size:1.1rem">${s.due_date || '—'}</div></div>`;
    html += `<div class="card"><div class="card-label">消費筆數</div><div class="card-value">${txCount}</div></div>`;
    if (bank === 'hsbc') {
      html += `<div class="card"><div class="card-label">本期回饋金</div><div class="card-value green">$${fmt(s.cashback_balance || 0)}</div></div>`;
    } else if (bank === 'cathay') {
      const pxTotal = e.transactions.filter(t => /全聯/.test(t.merchant) && t.amount > 0).reduce((s, t) => s + t.amount, 0);
      html += `<div class="card"><div class="card-label">全聯門市</div><div class="card-value">$${fmt(pxTotal)}</div></div>`;
    } else {
      html += `<div></div>`;
    }
  }
  el.innerHTML = html;
}

function renderPie(entries) {
  const bycat = {};
  allTx(entries)
    .filter(t => t.amount > 0 && !t.exclude_from_stats)
    .forEach(t => {
      const c = t.category || '其他';
      bycat[c] = (bycat[c] || 0) + t.amount;
    });

  const labels = Object.keys(bycat).sort((a,b) => bycat[b] - bycat[a]);
  const values = labels.map(l => bycat[l]);
  const colors = labels.map(l => CAT_COLORS[l] || '#d1d5db');

  if (pieChart) pieChart.destroy();
  pieChart = new Chart(document.getElementById('pieChart'), {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{ data: values, backgroundColor: colors, borderWidth: 1 }]
    },
    options: {
      plugins: {
        legend: { position: 'right', labels: { font: { size: 11 }, boxWidth: 12 } },
        tooltip: {
          callbacks: {
            label: ctx => ` $${ctx.parsed.toLocaleString()} (${(ctx.parsed / values.reduce((a,b)=>a+b,0)*100).toFixed(1)}%)`
          }
        }
      }
    }
  });
}

function renderTrend() {
  const labels = MONTHS;
  const totals = MONTH_DATA.map(entries =>
    allTx(entries).filter(t => t.amount > 0 && !t.exclude_from_stats).reduce((a, t) => a + t.amount, 0)
  );

  if (trendChart) trendChart.destroy();
  trendChart = new Chart(document.getElementById('trendChart'), {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: '消費總額',
        data: totals,
        backgroundColor: labels.map((_, i) =>
          i === currentIdx ? '#db0011' : '#f5a0a8'),
        borderRadius: 4,
      }]
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        y: { ticks: { callback: v => '$' + v.toLocaleString() } }
      }
    }
  });
}

function renderDaily(entries) {
  // Group charges by transaction day
  const byDay = {};
  allTx(entries)
    .filter(t => t.amount > 0 && !t.exclude_from_stats)
    .forEach(t => {
      const day = t.tx_date.split('/')[2];  // "2026/01/21" → "21"
      byDay[day] = (byDay[day] || 0) + t.amount;
    });

  const days = Object.keys(byDay).sort((a, b) => +a - +b);
  if (dailyChart) dailyChart.destroy();
  dailyChart = new Chart(document.getElementById('dailyChart'), {
    type: 'bar',
    data: {
      labels: days.map(d => d + '日'),
      datasets: [{
        label: '消費金額',
        data: days.map(d => byDay[d]),
        backgroundColor: '#1a56db',
        borderRadius: 4,
      }]
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        y: { ticks: { callback: v => '$' + v.toLocaleString() } }
      }
    }
  });
}

function renderRow(t) {
  const isPayment = t.amount < 0;
  const isRefund = (t.amount < 0 && t.category !== '繳款/折抵') || (t.merchant && t.merchant.includes('退款'));
  const isForeign = !!t.foreign_currency;
  const badgeClass = isRefund ? 'badge-refund' : (isPayment ? 'badge-payment' : 'badge-charge');
  const badgeText = isRefund ? '退款' : (isPayment ? '繳款/折抵' : '消費');
  const amtClass = isPayment ? 'amt-neg' : 'amt-pos';
  const sign = isPayment ? '-' : '';
  const foreignNote = (isForeign && !isPayment) ? ` <span style="font-size:0.75rem;color:#64748b">(${t.foreign_currency} ${t.foreign_amount})</span>` : '';
  const fraudNote = t.exclude_from_stats ? ' <span class="fraud-warning">⚠ 詐騙</span>' : '';
  const merchant = (t.merchant || '<span class="merchant-unknown">—</span>') + foreignNote + fraudNote;
  const cat = (!isPayment && t.category) ? catTag(t.category) : '';
  const alertClass = t.alert ? ' alert-row' : '';
  return `<tr class="${alertClass}">
    <td>${t.tx_date}</td>
    <td>${t.posting_date}</td>
    <td>${merchant}</td>
    <td>${cat}</td>
    <td style="text-align:right" class="${amtClass}">${sign}$${fmt(t.amount)}</td>
    <td><span class="badge ${badgeClass}">${badgeText}</span></td>
  </tr>`;
}

function makeTable(rows) {
  return `<div class="table-card">
    <table>
      <thead><tr>
        <th>簽帳日期</th><th>入帳日期</th><th>交易說明</th>
        <th>分類</th><th style="text-align:right">金額 (TWD)</th><th>類型</th>
      </tr></thead>
      <tbody>${rows.map(renderRow).join('')}</tbody>
    </table>
  </div>`;
}

function renderTable(entries) {
  const CARD_NUMBERS = { '副卡1': '****7593', '副卡2': '****9746' };

  const bankSections = entries.map(e => {
    const bank = e.bank || 'hsbc';
    const bankName = BANK_NAMES[bank] || bank;
    const color = BANK_COLORS[bank] || '#1a1a2e';
    const txs = [...e.transactions].sort((a, b) => a.tx_date.localeCompare(b.tx_date));
    const bankTotal = txs.filter(t => t.amount > 0 && !t.exclude_from_stats).reduce((s, t) => s + t.amount, 0);

    let inner;
    if (bank === 'hsbc') {
      // Group by card
      const cardGroups = {};
      txs.forEach(t => {
        const key = t.card || '正卡';
        if (!cardGroups[key]) cardGroups[key] = [];
        cardGroups[key].push(t);
      });
      const cardOrder = ['正卡', ...Object.keys(cardGroups).filter(k => k !== '正卡').sort()];
      inner = cardOrder.filter(card => cardGroups[card]).map(card => {
        const rows = cardGroups[card];
        const total = rows.filter(t => t.amount > 0).reduce((s, t) => s + t.amount, 0);
        const isSubCard = card !== '正卡';
        const headerClass = isSubCard ? 'card-section-header sub-card-header' : 'card-section-header';
        const cardNumNote = CARD_NUMBERS[card] ? ` <span style="font-size:0.78rem;font-weight:400;opacity:0.7">${CARD_NUMBERS[card]}</span>` : '';
        return `<div class="card-section">
          <div class="${headerClass}">
            <h3>${isSubCard ? '💳 ' + card + cardNumNote : '💳 正卡'}</h3>
            <span class="section-total">消費小計 $${fmt(total)}</span>
          </div>
          ${makeTable(rows)}
        </div>`;
      }).join('');
    } else {
      inner = `<div class="card-section">${makeTable(txs)}</div>`;
    }

    return `<div class="bank-section">
      <div class="bank-section-header" style="background:${color}">
        <span class="bank-label">💳 ${bankName}</span>
        <span class="bank-total">本期消費 $${fmt(bankTotal)}</span>
      </div>
      ${inner}
    </div>`;
  }).join('');

  document.getElementById('txSections').innerHTML = bankSections;
}

function renderWater() {
  // Collect water bills from ALL months (all banks)
  const entries = [];
  MONTH_DATA.forEach(monthEntries => {
    const bills = allTx(monthEntries).filter(t => t.category === '水電' && t.merchant && t.merchant.includes('水費'));
    if (bills.length) {
      const total = bills.reduce((s, t) => s + t.amount, 0);
      entries.push({ month: monthEntries[0].year_month, total, bills });
    }
  });

  const monitor = document.getElementById('waterMonitor');
  const rowsEl  = document.getElementById('waterRows');
  const warnEl  = document.getElementById('waterWarn');

  if (!entries.length) { monitor.style.display = 'none'; return; }
  monitor.style.display = 'block';

  const amounts = entries.map(e => e.total);
  const avg = amounts.reduce((a, b) => a + b, 0) / amounts.length;
  const threshold = avg * 1.3;  // 30% above average = high

  rowsEl.innerHTML = entries.map(e => {
    const isHigh = e.total > threshold && amounts.length > 1;
    return `<div class="water-item${isHigh ? ' w-high' : ''}">
      <span class="w-month">${e.month}</span>
      <span class="w-amount">$${fmt(e.total)}</span>
      ${isHigh ? '<span style="font-size:0.72rem;color:#b45309">偏高 ⚠</span>' : ''}
    </div>`;
  }).join('');

  const highMonths = entries.filter((e, i) => amounts[i] > threshold && amounts.length > 1);
  if (highMonths.length) {
    warnEl.style.display = 'block';
    warnEl.textContent = `⚠ ${highMonths.map(e => e.month).join('、')} 水費偏高（超出均值 30%，均值 $${fmt(Math.round(avg))}）`;
  } else {
    warnEl.style.display = 'none';
  }
}

function switchMonth(idx) {
  currentIdx = idx;
  renderTabs();
  renderCards(MONTH_DATA[currentIdx]);
  renderAlerts(MONTH_DATA[currentIdx]);
  renderWater();
  renderTrend();
  renderPie(MONTH_DATA[currentIdx]);
  renderDaily(MONTH_DATA[currentIdx]);
  renderTable(MONTH_DATA[currentIdx]);
}

// Init
renderTabs();
switchMonth(currentIdx);
</script>
</body>
</html>
'''


def render_html(statements: list, output_path: str):
    """Embed parsed data into the HTML template and write output file."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    data_json = json.dumps(statements, ensure_ascii=False, indent=2)
    html = _HTML_TEMPLATE.replace('__DATA__', data_json)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"Report written → {output_path}")
