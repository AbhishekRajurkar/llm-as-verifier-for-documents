import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.evaluator import run_risk_curve

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    results_path = os.path.join(base_dir, "results.json")
    curve_path = os.path.join(base_dir, "risk_curve.json")
    plot_path = os.path.join(base_dir, "risk_curve.png")
    
    run_risk_curve(
        results_path=results_path,
        curve_path=curve_path,
        plot_path=plot_path,
        title="Financial Cross-Footing (Task 2): Confidence Threshold vs Risk Tradeoff"
    )

if __name__ == "__main__":
    main()
