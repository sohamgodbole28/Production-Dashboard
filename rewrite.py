import re

with open('templates/analytics.html', 'r', encoding='utf-8') as f:
    content = f.read()

new_ui = """<!-- What-If Simulator -->
<div class="row mb-5">
    <div class="col-12">
        <div class="card shadow-sm border-success" style="border-width: 2px;">
            <div class="card-header bg-success text-white py-3 d-flex align-items-center">
                <i class="bi bi-magic fs-4 me-2"></i>
                <div>
                    <h5 class="mb-0 fw-bold">Profit Maximizer 2.0 (Hybrid Analytics)</h5>
                    <small>Adjust the parameters below to see how optimizing production and minimizing overhead costs impacts your estimated net profit.</small>
                </div>
            </div>
            <div class="card-body slider-container">
                <div class="row">
                    <div class="col-md-6 mb-4">
                        <label for="slider-scale" class="form-label fw-bold d-flex justify-content-between">
                            <span>Target Production Scale Increase</span>
                            <span id="val-scale" class="badge bg-primary">+0%</span>
                        </label>
                        <input type="range" class="form-range" id="slider-scale" min="0" max="100" value="0" step="1">
                        <div class="form-text small">Simulate scaling up your base production volume and efficiency.</div>
                    </div>
                    <div class="col-md-6 mb-4">
                        <label for="slider-rej" class="form-label fw-bold d-flex justify-content-between">
                            <span>Target Rejection Rate Reduction</span>
                            <span id="val-rej" class="badge bg-danger">0%</span>
                        </label>
                        <input type="range" class="form-range" id="slider-rej" min="0" max="100" value="0" step="1">
                        <div class="form-text small">Simulate reducing your current rejection quantity by a percentage.</div>
                    </div>
                    <div class="col-md-6 mb-4">
                        <label for="slider-cost" class="form-label fw-bold d-flex justify-content-between">
                            <span>Misc Cost Minimization (PPE)</span>
                            <span id="val-cost" class="badge bg-warning text-dark">0%</span>
                        </label>
                        <input type="range" class="form-range" id="slider-cost" min="0" max="100" value="0" step="1">
                        <div class="form-text small">Simulate reducing overhead PPE costs tracked in your DPR records.</div>
                    </div>
                    <div class="col-md-6 mb-4">
                        <label for="slider-downtime" class="form-label fw-bold d-flex justify-content-between">
                            <span>Downtime Minimization (Power Cuts/Other)</span>
                            <span id="val-downtime" class="badge bg-secondary">0%</span>
                        </label>
                        <input type="range" class="form-range" id="slider-downtime" min="0" max="100" value="0" step="1">
                        <div class="form-text small">Simulate reducing lost revenue from power cuts and other miscellaneous downtime.</div>
                    </div>
                </div>
                <div class="row mt-3">
                    <div class="col-12 text-center p-3 bg-light rounded border dark-mode-invert">
                        <h4 class="mb-1 text-success fw-bold">Projected Net Profit Gain: <span id="projected-gain">+$0.00</span></h4>
                        <p class="text-muted mb-0 small">This is the estimated additional net profit generated over the recorded period based on your slider optimizations.</p>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>"""

content = re.sub(r'<!-- What-If Simulator -->.*?</div>\s*</div>\s*</div>\s*</div>\s*</div>', new_ui, content, flags=re.DOTALL)

new_setup = """function setupSliders() {
            document.getElementById('slider-scale').addEventListener('input', updateProjections);
            document.getElementById('slider-rej').addEventListener('input', updateProjections);
            document.getElementById('slider-cost').addEventListener('input', updateProjections);
            document.getElementById('slider-downtime').addEventListener('input', updateProjections);
        }"""
content = re.sub(r'function setupSliders\(\) \{.*?(?=function updateProjections)', new_setup + '\n\n        ', content, flags=re.DOTALL)

new_update = """function updateProjections() {
            if (!rawData) return;

            const scalePct = parseInt(document.getElementById('slider-scale').value) / 100.0;
            const rejPct = parseInt(document.getElementById('slider-rej').value) / 100.0;
            const costPct = parseInt(document.getElementById('slider-cost').value) / 100.0;
            const downPct = parseInt(document.getElementById('slider-downtime').value) / 100.0;

            document.getElementById('val-scale').innerText = '+' + (scalePct * 100).toFixed(0) + '%';
            document.getElementById('val-rej').innerText = (rejPct * 100).toFixed(0) + '%';
            document.getElementById('val-cost').innerText = (costPct * 100).toFixed(0) + '%';
            document.getElementById('val-downtime').innerText = (downPct * 100).toFixed(0) + '%';

            // Base KPIs
            const baseProduce = rawData.kpis.total_produce || 0;
            const baseRej = rawData.kpis.total_rej || 0;
            const baseRevenue = rawData.kpis.total_revenue || 0;
            const basePPE = rawData.kpis.total_ppe_cost || 0;
            const baseDowntime = rawData.kpis.total_downtime || 0;
            const baseOk = rawData.kpis.total_ok || 0;

            // 1. Scale up production
            const newProduce = baseProduce * (1 + scalePct);
            
            // 2. Adjust Rejections
            const scaledBaseRej = baseProduce > 0 ? newProduce * (baseRej / baseProduce) : 0;
            const savedRej = scaledBaseRej * rejPct;
            const finalRej = scaledBaseRej - savedRej;
            const finalOk = newProduce - finalRej;

            // 3. Calculate New Revenue
            const revPerOk = baseOk > 0 ? baseRevenue / baseOk : 0;
            const newRevenue = finalOk * revPerOk;

            // 4. Calculate Net Cost Reductions
            const scaledPPE = basePPE * (1 + scalePct);
            const savedPPE = scaledPPE * costPct;
            
            const scaledDowntime = baseDowntime * (1 + scalePct);
            const savedDowntime = scaledDowntime * downPct;

            // Profit Gain = (New Rev - Base Rev) + Saved PPE + Saved Downtime
            const revGain = newRevenue - baseRevenue;
            const totalNetGain = revGain + savedPPE + savedDowntime;

            const newRejRate = newProduce > 0 ? (finalRej / newProduce * 100) : 0;

            // Update UI
            showProjected('proj-produce', formatNum(newProduce), scalePct > 0);
            showProjected('proj-ok', formatNum(finalOk), (scalePct > 0 || rejPct > 0));
            showProjected('proj-rej-rate', newRejRate.toFixed(1) + '%', rejPct > 0);
            showProjected('proj-revenue', formatCurrency(newRevenue), (scalePct > 0 || rejPct > 0));

            document.getElementById('projected-gain').innerText = '+' + formatCurrency(totalNetGain);

            // Update line chart
            updateProjectedLineChart(scalePct, rejPct, revPerOk, savedPPE + savedDowntime);
        }"""
content = re.sub(r'function updateProjections\(\) \{.*?(?=function showProjected)', new_update + '\n\n        ', content, flags=re.DOTALL)

new_chart_update = """function updateProjectedLineChart(scalePct, rejPct, revPerOk, totalSavedCosts) {
            // Distribute saved costs evenly across months for the visual chart projection
            const monthlyCostSavings = rawData.time_series.produce_qty.length > 0 ? totalSavedCosts / rawData.time_series.produce_qty.length : 0;

            const projectedData = rawData.time_series.produce_qty.map((prod, idx) => {
                const rej = rawData.time_series.rej_qty[idx];
                
                const newProd = prod * (1 + scalePct);
                const newBaseRej = prod > 0 ? newProd * (rej / prod) : 0;
                const finalRej = newBaseRej * (1 - rejPct);
                const finalOk = newProd - finalRej;

                return (finalOk * revPerOk) + monthlyCostSavings;
            });

            const isActive = scalePct > 0 || rejPct > 0 || totalSavedCosts > 0;

            if (lineChartInstance.data.datasets.length === 1 && isActive) {
                lineChartInstance.data.datasets.push({
                    label: 'Projected Net Equivalent',
                    data: projectedData,
                    borderColor: '#ffc107',
                    backgroundColor: 'transparent',
                    borderWidth: 3, borderDash: [5, 5], tension: 0.3, pointBackgroundColor: '#ffc107'
                });
            } else if (lineChartInstance.data.datasets.length === 2) {
                if (!isActive) {
                    lineChartInstance.data.datasets.pop();
                } else {
                    lineChartInstance.data.datasets[1].data = projectedData;
                }
            }
            lineChartInstance.update();
        }"""
content = re.sub(r'function updateProjectedLineChart.*?\}\n        \}\n', new_chart_update + '\n', content, flags=re.DOTALL)

with open('templates/analytics.html', 'w', encoding='utf-8') as f:
    f.write(content)
