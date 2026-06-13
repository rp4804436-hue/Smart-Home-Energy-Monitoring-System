#!/usr/bin/env python3
"""
Smart Home Energy Monitoring System - Hybrid Processing Engine
Author: Professional IoT Engineer Portfolio
Description: Calculates electrical consumption loops, updates tracking assets,
             and handles mathematical integration over simulated or real nodes.
"""

import os
import sys
import csv
import math
import time
import random
from datetime import datetime

# Dependency validation wrapper
try:
    import matplotlib.pyplot as plt
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
except ImportError:
    print("[Error] Crucial missing dependencies. Execute: pip install -r requirements.txt")
    sys.exit(1)

# --- TELEMETRY AND CONFIGURATION PARAMETERS ---
NOMINAL_VOLTAGE = 230.0      # Main voltage rating (RMS)
SURGE_LIMIT_AMPS = 25.0      # Safety cut-off trigger point
COST_PER_KWH = 0.15          # Currency unit valuation factor ($/kWh)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DASHBOARD_DIR = os.path.join(BASE_DIR, "dashboard")

CSV_DATA_PATH = os.path.join(DATA_DIR, "energy_log.csv")
WEB_VIEW_PATH = os.path.join(DASHBOARD_DIR, "web_view.html")
CHART_IMAGE_PATH = os.path.join(DATA_DIR, "live_trend.png")

# Appliance baseline signatures
POWER_PROFILES = {
    "Vampire_Loads": 55,
    "HVAC_System": 1950,
    "Refrigerator": 220,
    "Induction_Cooker": 1400
}

# --- TRACKING VALUES ---
total_energy_wh = 0.0

def setup_environment():
    """Builds missing directories and guarantees clean file points."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(DASHBOARD_DIR, exist_ok=True)
    
    if not os.path.exists(CSV_DATA_PATH):
        with open(CSV_DATA_PATH, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "Voltage", "Current", "Power", "AccumulatedEnergyWh", "Cost", "Status"])

def simulate_electrical_physics():
    """Generates continuous physical telemetry waveforms."""
    active_power = POWER_PROFILES["Vampire_Loads"] # Constant load draw
    
    # Probabilistic runtime state mutations
    if random.random() < 0.60: active_power += POWER_PROFILES["Refrigerator"]
    if random.random() < 0.35: active_power += POWER_PROFILES["HVAC_System"]
    if random.random() < 0.10: active_power += POWER_PROFILES["Induction_Cooker"]
    
    # Occur critical line fault conditions
    if random.random() < 0.03: 
        active_power += 4800
        
    inst_voltage = NOMINAL_VOLTAGE + random.uniform(-3.5, 3.5)
    inst_current = active_power / inst_voltage
    return inst_voltage, inst_current, active_power

def compile_analytical_chart():
    """Generates a data visualization chart from historical logs."""
    times, power, energy = [], [], []
    if not os.path.exists(CSV_DATA_PATH): return False

    with open(CSV_DATA_PATH, mode='r') as f:
        records = list(csv.DictReader(f))[-25:] # Fetch trailing data rows
        
    for item in records:
        times.append(item["Timestamp"].split()[-1])
        power.append(float(item["Power"]))
        energy.append(float(item["AccumulatedEnergyWh"]))
        
    if not times: return False
    
    fig, ax1 = plt.subplots(figsize=(7, 3.5))
    ax1.plot(times, power, color='#E53E3E', linewidth=2, label="Demand (W)")
    ax1.set_ylabel("Power Demand (Watts)", color='#E53E3E', fontweight='bold')
    ax1.tick_params(axis='y', labelcolor='#E53E3E')
    ax1.set_xticklabels(times, rotation=45, ha='right', fontsize=8)
    
    ax2 = ax1.twinx()
    ax2.plot(times, energy, color='#3182CE', linestyle='--', linewidth=1.5, label="Consumption (Wh)")
    ax2.set_ylabel("Accumulated Energy (Wh)", color='#3182CE', fontweight='bold')
    ax2.tick_params(axis='y', labelcolor='#3182CE')
    
    plt.title("Electrical Metrics History Profile", fontsize=11, fontweight='bold', pad=10)
    fig.tight_layout()
    plt.savefig(CHART_IMAGE_PATH, dpi=130)
    plt.close()
    return True

def export_executive_summary_report(total_wh, accrued_cost):
    """Compiles local calculations into an audit-ready PDF document."""
    pdf_path = os.path.join(DATA_DIR, "executive_audit.pdf")
    doc = SimpleDocTemplate(pdf_path, pagesize=letter)
    story = []
    
    base_styles = getSampleStyleSheet()
    h1_style = ParagraphStyle('DocH1', parent=base_styles['Heading1'], fontSize=20, textColor=colors.HexColor('#2A4365'), spaceAfter=12)
    body_style = ParagraphStyle('DocBody', parent=base_styles['BodyText'], fontSize=10, leading=14)
    
    story.append(Paragraph("Smart Home Energy Optimization Audit", h1_style))
    story.append(Paragraph(f"Telemetry Compiled On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", body_style))
    story.append(Spacer(1, 15))
    
    metrics_matrix = [
        ["Calculated Value Metrics", "Absolute Scale Yield Results"],
        ["Total Integration Output Wh", f"{total_wh:.4f} Wh"],
        ["Converted Grid Footprint kWh", f"{(total_wh / 1000.0):.6f} kWh"],
        ["Accrued Utility Fiscal Deficit", f"${accrued_cost:.5f} USD"]
    ]
    
    summary_table = Table(metrics_matrix, colWidths=[220, 240])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2B6CB0')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E0')),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    
    story.append(summary_table)
    
    if compile_analytical_chart():
        story.append(Spacer(1, 15))
        story.append(Image(CHART_IMAGE_PATH, width=420, height=210))
        
    doc.build(story)
    print(f"[Engine] Automated executive verification audit compiled at: {pdf_path}")

def update_web_dashboard(v, i, p, wh, cost, status):
    """Generates an interactive, responsive local HTML dashboard."""
    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>IoT Energy Dashboard</title>
    <meta http-equiv="refresh" content="2">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #F7FAFC; color: #2D3748; margin: 30px; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 25px; }}
        .card {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); border-left: 5px solid #4299E1; }}
        .card.alert {{ border-left-color: #E53E3E; background: #FFF5F5; }}
        .label {{ font-size: 12px; text-transform: uppercase; color: #718096; font-weight: bold; }}
        .value {{ font-size: 28px; font-weight: bold; margin-top: 5px; }}
        h1 {{ color: #2B6CB0; margin-bottom: 5px; }}
    </style>
</head>
<body>
    <h1>Smart Home Energy Control Panel</h1>
    <p style="color:#718096; margin-bottom: 25px;">Live Telemetry System Refresh Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    
    <div class="grid">
        <div class="card"><div class="label">Grid Voltage</div><div class="value">{v:.2f} V</div></div>
        <div class="card"><div class="label">Circuit Current</div><div class="value">{i:.2f} A</div></div>
        <div class="card"><div class="label">Active Load</div><div class="value">{p:.1f} W</div></div>
        <div class="card"><div class="label">Accumulated Energy</div><div class="value">{wh:.4f} Wh</div></div>
        <div class="card"><div class="label">Financial Cost</div><div class="value">${cost:.4f}</div></div>
        <div class="card {'alert' if status != 'NORMAL' else ''}"><div class="label">System Status</div><div class="value" style="font-size:20px;">{status}</div></div>
    </div>
</body>
</html>
"""
    with open(WEB_VIEW_PATH, 'w') as f:
        f.write(html_content)

def execution_loop(cycles=20):
    """Executes the operational loop for a specified number of cycles."""
    global total_energy_wh
    setup_environment()
    time_slice_hours = 2.0 / 3600.0  # 2-second sampling interval converted to hours
    
    print("[Pipeline Activation] Launching Hybrid Telemetry Engine Execution. Open dashboard/web_view.html to monitor live updates.")
    
    try:
        for tick in range(1, cycles + 1):
            v, i, p = simulate_electrical_physics()
            
            # Continuous numerical energy accumulation
            step_energy_wh = p * time_slice_hours
            total_energy_wh += step_energy_wh
            accrued_cost = (total_energy_wh / 1000.0) * COST_PER_KWH
            
            status = "NORMAL"
            if i > SURGE_LIMIT_AMPS:
                status = "OVERLOAD_FAULT"
                print(f" -> [ALARM TRIGGERED] Overcurrent Event: {i:.2f}A detected. Tripping local safety relays.")
                
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Write telemetry entry to CSV log
            with open(CSV_DATA_PATH, mode='a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, f"{v:.2f}", f"{i:.2f}", f"{p:.2f}", f"{total_energy_wh:.4f}", f"{accrued_cost:.5f}", status])
                
            update_web_dashboard(v, i, p, total_energy_wh, accrued_cost, status)
            print(f"| Log #{tick:02d} | V: {v:.1f}V | I: {i:.2f}A | P: {p:.1f}W | Accumulated Wh: {total_energy_wh:.3f}Wh | {status}")
            
            time.sleep(2)
            
        export_executive_summary_report(total_energy_wh, accrued_cost)
        
    except KeyboardInterrupt:
        print("\n[Engine Halt] Execution suspended by user interface request.")
        export_executive_summary_report(total_energy_wh, (total_energy_wh / 1000.0) * COST_PER_KWH)

if __name__ == "__main__":
    execution_loop(cycles=20)