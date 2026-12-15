(() => {
  const dashboard = document.getElementById("admin-dashboard");
  if (!dashboard) return;

  const refreshStats = async () => {
    const response = await fetch(dashboard.dataset.statsUrl, {
      headers: { "X-Requested-With": "XMLHttpRequest" },
    });
    if (!response.ok) {
      throw new Error(`Dashboard stats request failed (${response.status}).`);
    }
    const stats = await response.json();
    for (const [name, value] of Object.entries(stats)) {
      const element = dashboard.querySelector(`[data-stat="${name}"]`);
      if (element) element.textContent = value;
    }
  };

  window.setInterval(() => {
    refreshStats().catch((error) => console.error("Could not refresh dashboard stats:", error));
  }, 30000);
})();
