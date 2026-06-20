/* =====================================================================
   InsightHub — charts.js
   Renders the admin analytics charts (posts per category, user growth,
   engagement metrics) using Chart.js, loaded via CDN in admin/dashboard.html.
   Reads data from the JSON endpoints exposed by routes/admin.py.
   ===================================================================== */

document.addEventListener('DOMContentLoaded', () => {
  if (typeof Chart === 'undefined') return;

  Chart.defaults.font.family = "'DM Sans', 'Inter', sans-serif";
  Chart.defaults.color = '#5A6478';

  renderCategoryChart();
  renderGrowthChart();
  renderEngagementChart();
});

async function renderCategoryChart() {
  const el = document.getElementById('chart-posts-category');
  if (!el) return;
  const res = await fetch('/admin/api/analytics/posts-per-category');
  const data = await res.json();

  new Chart(el, {
    type: 'doughnut',
    data: {
      labels: data.labels,
      datasets: [{
        data: data.values,
        backgroundColor: ['#1E3A5F', '#4F709C', '#C9A769', '#8993A4', '#2D3748', '#A9C0DA', '#E8D9B5'],
        borderColor: '#FFFFFF',
        borderWidth: 3,
        hoverOffset: 6,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '64%',
      plugins: { legend: { position: 'bottom', labels: { padding: 16, boxWidth: 10, boxHeight: 10 } } },
    },
  });
}

async function renderGrowthChart() {
  const el = document.getElementById('chart-user-growth');
  if (!el) return;
  const res = await fetch('/admin/api/analytics/user-growth');
  const data = await res.json();

  const ctx = el.getContext('2d');
  const gradient = ctx.createLinearGradient(0, 0, 0, 260);
  gradient.addColorStop(0, 'rgba(30, 58, 95, 0.28)');
  gradient.addColorStop(1, 'rgba(30, 58, 95, 0.02)');

  new Chart(el, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [{
        label: 'New users',
        data: data.values,
        borderColor: '#1E3A5F',
        backgroundColor: gradient,
        borderWidth: 2.5,
        pointBackgroundColor: '#C9A769',
        pointBorderColor: '#FFFFFF',
        pointBorderWidth: 2,
        pointRadius: 5,
        pointHoverRadius: 7,
        tension: 0.4,
        fill: true,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, grid: { color: '#E7E0D4' }, ticks: { precision: 0 } },
        x: { grid: { display: false } },
      },
    },
  });
}

async function renderEngagementChart() {
  const el = document.getElementById('chart-engagement');
  if (!el) return;
  const res = await fetch('/admin/api/analytics/engagement');
  const data = await res.json();

  new Chart(el, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{
        label: 'Total',
        data: data.values,
        backgroundColor: ['#4F709C', '#C9A769', '#1E3A5F'],
        borderRadius: 10,
        maxBarThickness: 56,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, grid: { color: '#E7E0D4' } },
        x: { grid: { display: false } },
      },
    },
  });
}
