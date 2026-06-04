import os
import sys
import json
import matplotlib.pyplot as plt

def run_all_dashboards():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    tasks = [
        {"id": "task1_invoice", "title": "1. Invoices (Target FNR ~0.4%)"},
        {"id": "task2_financials", "title": "2. Financials (Target FNR ~0.1%)"},
        {"id": "task3_isda", "title": "3. ISDA (Target FNR ~0.8%)"},
        {"id": "task4_sec", "title": "4. SEC (Target FNR ~1.2%)"},
        {"id": "task5_entitlements", "title": "5. Entitlements (Target FNR ~0.3%)"}
    ]
    
    # Check if results exist
    all_results_exist = True
    for task in tasks:
        results_path = os.path.join(base_dir, task["id"], "results.json")
        if not os.path.exists(results_path):
            print(f"Warning: {results_path} not found. Run audits first.")
            all_results_exist = False
            
    if not all_results_exist:
        print("Please run the audits for all 5 domains before generating the dashboard.")
        print("Example: python task1_invoice/run_audit.py, then task2, etc.")
        return
        
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    fig.suptitle("Boardroom Dashboard: Enterprise 5-Domain Document Audit Risk Curves", fontsize=16)
    
    axes = axes.flatten()
    
    # Store FNR data for the master summary plot
    master_thresholds = None
    master_fnr = {}
    
    for idx, task in enumerate(tasks):
        curve_path = os.path.join(base_dir, task["id"], "risk_curve.json")
        if not os.path.exists(curve_path):
            print(f"Warning: {curve_path} not found. Run risk curve first.")
            continue
            
        with open(curve_path, "r") as f:
            curve = json.load(f)
            
        thresholds = [row["threshold"] for row in curve]
        fnr = [row["fnr"] * 100 for row in curve]
        fpr = [row["fpr"] * 100 for row in curve]
        escalation = [row["escalation_rate"] * 100 for row in curve]
        
        if master_thresholds is None:
            master_thresholds = thresholds
            
        master_fnr[task["id"]] = fnr
        
        ax = axes[idx]
        ax.plot(thresholds, fnr, "o-", color="#d62728", linewidth=2, label="FNR (missed mismatches)")
        ax.plot(thresholds, fpr, "s-", color="#ff7f0e", linewidth=2, label="FPR (false alarms)")
        ax.plot(thresholds, escalation, "^-", color="#1f77b4", linewidth=2, label="Escalation rate")
        ax.set_title(task["title"])
        ax.set_xlabel("Confidence Threshold")
        ax.set_ylabel("Rate (%)")
        ax.set_ylim(-5, 105)
        ax.grid(True, alpha=0.3)
        if idx == 0:
            ax.legend(loc="best")
            
    # Plot 6: Master Summary (FNR only)
    ax_master = axes[5]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
    for i, task in enumerate(tasks):
        if task["id"] in master_fnr:
            ax_master.plot(master_thresholds, master_fnr[task["id"]], "o-", color=colors[i], linewidth=2, label=task["id"])
            
    ax_master.set_title("Master FNR Comparison across Domains")
    ax_master.set_xlabel("Confidence Threshold")
    ax_master.set_ylabel("False Negative Rate (%)")
    ax_master.grid(True, alpha=0.3)
    ax_master.legend(loc="best")
    
    fig.tight_layout(rect=[0, 0.03, 1, 0.95])
    
    dashboard_path = os.path.join(base_dir, "boardroom_dashboard.png")
    fig.savefig(dashboard_path, dpi=150)
    plt.close(fig)
    
    print(f"Generated consolidated boardroom dashboard: {dashboard_path}")
    print("This demonstrates the non-zero bounded-risk FNR tradeoff across the 5 domains requested by the boardroom.")

if __name__ == "__main__":
    run_all_dashboards()
