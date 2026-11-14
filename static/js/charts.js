// static/js/charts.js
// Chart.js initialization and styling for Smart Library Management System

document.addEventListener('DOMContentLoaded', function () {
  // Common chart styling presets
  var brandPrimary = '#4f46e5';
  var brandAccent  = '#06b6d4';
  var brandSuccess = '#10b981';
  var brandDanger  = '#ef4444';
  var palette = ['#4f46e5', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#64748b'];

  // 1. Monthly Issues vs Returns Line/Bar Chart
  var issuesCanvas = document.getElementById('chart-monthly-issues');
  if (issuesCanvas) {
    fetch('/dashboard/api/monthly-issues/')
      .then(function (res) { return res.json(); })
      .then(function (data) {
        new Chart(issuesCanvas, {
          type: 'line',
          data: {
            labels: data.labels,
            datasets: [
              {
                label: 'Books Issued',
                data: data.issues,
                borderColor: brandPrimary,
                backgroundColor: 'rgba(79, 70, 229, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.3,
              },
              {
                label: 'Books Returned',
                data: data.returns,
                borderColor: brandSuccess,
                backgroundColor: 'rgba(16, 185, 129, 0.1)',
                borderWidth: 2,
                fill: true,
                tension: 0.3,
              }
            ]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { position: 'top' },
              tooltip: { mode: 'index', intersect: false }
            },
            scales: {
              y: {
                beginAtZero: true,
                ticks: { stepSize: 1 }
              }
            }
          }
        });
      });
  }

  // 2. Category Distribution Doughnut Chart
  var catCanvas = document.getElementById('chart-category-dist');
  if (catCanvas) {
    fetch('/dashboard/api/category-dist/')
      .then(function (res) { return res.json(); })
      .then(function (data) {
        new Chart(catCanvas, {
          type: 'doughnut',
          data: {
            labels: data.labels,
            datasets: [{
              data: data.data,
              backgroundColor: palette.slice(0, data.labels.length),
              borderWidth: 2,
              borderColor: '#ffffff',
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { position: 'bottom' }
            }
          }
        });
      });
  }

  // 3. Most Borrowed Books Horizontal Bar Chart
  var topBooksCanvas = document.getElementById('chart-top-books');
  if (topBooksCanvas) {
    fetch('/dashboard/api/top-books/')
      .then(function (res) { return res.json(); })
      .then(function (data) {
        new Chart(topBooksCanvas, {
          type: 'bar',
          data: {
            labels: data.labels,
            datasets: [{
              label: 'Total Checkouts',
              data: data.data,
              backgroundColor: 'rgba(6, 182, 212, 0.75)',
              borderColor: brandAccent,
              borderWidth: 1,
              borderRadius: 6,
            }]
          },
          options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              x: {
                beginAtZero: true,
                ticks: { stepSize: 1 }
              }
            }
          }
        });
      });
  }

  // 4. Fine Collections Bar Chart
  var finesCanvas = document.getElementById('chart-fines');
  if (finesCanvas) {
    fetch('/dashboard/api/fine-collection/')
      .then(function (res) { return res.json(); })
      .then(function (data) {
        new Chart(finesCanvas, {
          type: 'bar',
          data: {
            labels: data.labels,
            datasets: [{
              label: 'Collections (₹)',
              data: data.data,
              backgroundColor: 'rgba(16, 185, 129, 0.75)',
              borderColor: brandSuccess,
              borderWidth: 1,
              borderRadius: 6,
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              y: {
                beginAtZero: true,
                ticks: {
                  callback: function (val) { return '₹' + val; }
                }
              }
            }
          }
        });
      });
  }
});
