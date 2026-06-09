import re

with open('templates/analytics.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update the UI block to include a new projectedChart canvas
new_ui = """                <div class="row mt-3">
                    <div class="col-12 text-center p-3 bg-light rounded border dark-mode-invert">
                        <h4 class="mb-1 text-success fw-bold">Projected Net Profit Gain: <span id="projected-gain">+$0.00</span></h4>
                        <p class="text-muted mb-0 small form-text">This is the estimated additional net profit generated over the recorded period based on your slider optimizations.</p>
                    </div>
                </div>
                <div class="row mt-4">
                    <div class="col-12">
                        <h6 class="fw-bold text-success mb-3"><i class="bi bi-graph-up text-success me-2"></i>Projected Profit Timeline</h6>
                        <div class="chart-container bg-white p-3 rounded border dark-mode-invert" style="height: 250px;">
                            <canvas id="projectedChart"></canvas>
                        </div>
                    </div>
                </div>
            </div>
        </div>"""
content = re.sub(r'                <div class="row mt-3">.*?</div>\s*</div>\s*</div>\s*</div>', new_ui + '\n    </div>\n</div>', content, flags=re.DOTALL)

# 2. Add projectedChartInstance declaration
content = content.replace("let pieChartInstance = null;", "let pieChartInstance = null;\n        let projectedChartInstance = null;")

# 3. Add projected chart initialization inside renderCharts
new_projected_init = """            // 4. Projected Chart
            const ctxProj = document.getElementById('projectedChart').getContext('2d');
            projectedChartInstance = new Chart(ctxProj, {
                type: 'line',
                data: {
                    labels: data.time_series.labels,
                    datasets: [{
                        label: 'Projected Net Profit',
                        data: data.time_series.revenue, // Starts as baseline
                        borderColor: '#ffc107',
                        backgroundColor: 'rgba(255, 193, 7, 0.1)',
                        borderWidth: 3, tension: 0.3, fill: true, pointBackgroundColor: '#ffc107'
                    }]
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    scales: {
                        y: { beginAtZero: true, grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { callback: function(val) { return '₹' + (val/1000).toFixed(0) + 'k'; } } },
                        x: { grid: { display: false } }
                    },
                    plugins: { tooltip: { callbacks: { label: function(ctx) { return formatCurrency(ctx.raw); } } } }
                }
            });"""
content = content.replace("        function setupSliders() {", new_projected_init + "\n\n        function setupSliders() {")

# 4. Rewrite updateProjectedLineChart to only update the new projectedChart
new_chart_update = """        function updateProjectedLineChart(scalePct, rejPct, revPerOk, totalSavedCosts) {
            const monthlyCostSavings = rawData.time_series.produce_qty.length > 0 ? totalSavedCosts / rawData.time_series.produce_qty.length : 0;

            const projectedData = rawData.time_series.produce_qty.map((prod, idx) => {
                const rej = rawData.time_series.rej_qty[idx];
                
                const newProd = prod * (1 + scalePct);
                const newBaseRej = prod > 0 ? newProd * (rej / prod) : 0;
                const finalRej = newBaseRej * (1 - rejPct);
                const finalOk = newProd - finalRej;

                return (finalOk * revPerOk) + monthlyCostSavings;
            });

            projectedChartInstance.data.datasets[0].data = projectedData;
            projectedChartInstance.update();
        }"""
content = re.sub(r'function updateProjectedLineChart.*?\}\n        \}\n', new_chart_update + '\n', content, flags=re.DOTALL)

# 5. Fix dark mode css for form-text
new_css = """    .dark-mode-invert {
        background-color: #212529 !important;
        border-color: #495057 !important;
    }
    .dark-mode .form-text.small {
        color: #adb5bd !important;
    }"""
content = content.replace(".dark-mode-invert {\n        background-color: #212529 !important;", new_css[new_css.find('.dark-mode-invert'):new_css.find('.dark-mode .form-text')+1] + "    .dark-mode-invert {\n        background-color: #212529 !important;") # A bit messy, let's just append to the end.

content = content.replace("</style>\n{% endblock %}", "    .dark-mode .form-text { color: #adb5bd !important; }\n    .dark-mode .form-text.small { color: #adb5bd !important; }\n</style>\n{% endblock %}")

with open('templates/analytics.html', 'w', encoding='utf-8') as f:
    f.write(content)
