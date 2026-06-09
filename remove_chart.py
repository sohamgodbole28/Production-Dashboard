import re

with open('templates/analytics.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Remove Projected Chart HTML
content = re.sub(r'                <div class="row mt-4">\s*<div class="col-12">\s*<h6 class="fw-bold text-success mb-3"><i class="bi bi-graph-up text-success me-2"></i>Projected\s*Profit Timeline</h6>\s*<div class="chart-container bg-white p-3 rounded border dark-mode-invert"\s*style="height: 250px;">\s*<canvas id="projectedChart"></canvas>\s*</div>\s*</div>\s*</div>', '', content, flags=re.DOTALL)

# 2. Remove let projectedChartInstance = null;
content = content.replace('        let projectedChartInstance = null;\n', '')

# 3. Remove projectedChart initialization
content = re.sub(r'        // 4\. Projected Chart.*?\}\);', '', content, flags=re.DOTALL)

# 4. Remove updateProjectedLineChart call
content = re.sub(r'            // Update line chart\s*updateProjectedLineChart\(scalePct, rejPct, revPerOk, savedPPE \+ savedDowntime\);', '', content)

# 5. Remove updateProjectedLineChart function
content = re.sub(r'        function updateProjectedLineChart\(scalePct, rejPct, revPerOk, totalSavedCosts\).*?        \}', '', content, flags=re.DOTALL)

with open('templates/analytics.html', 'w', encoding='utf-8') as f:
    f.write(content)
