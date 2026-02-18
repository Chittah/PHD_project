from flask import Flask, jsonify, request, send_from_directory
import numpy as np
from datetime import datetime
import traceback
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Non-GUI backend for server environments
import matplotlib.pyplot as plt
import networkx as nx
import io
import base64
import os

from src.lifetime_model import LifetimeModel, LatticePhysics

app = Flask(__name__, static_folder=".", static_url_path="")
model = LifetimeModel()
lattice_calc = LatticePhysics()

# Ensure plots directory exists
os.makedirs('static/plots', exist_ok=True)

# Global physics configuration - acts as "control gate"
# This stores the applied settings and prevents fitting until configured
current_physics_config = {
    "configured": False,
    "time_scale": 1.0,  # Conversion factor to milliseconds
    "model_type": "LINEAR_UC_MODEL",
    "w_et_upper": 20.0,
    "w_cr_active": False,
    "doping_yb": 10.0,
    "doping_tm": 0.01,
    "anneal_temp": 500.0,
    "lattice_energy": 0.0,
    "time_unit": "ms"
}

def generate_physics_output(emission_wavelength, emission_state, params, time_scale, time_unit, 
                           phonon_energy_cm, doping_yb, doping_tm, w_cr_active, anneal_temp):
    """
    Generate rigorous Ph.D.-level output showing the exact ODE and physicochemical constants.
    This provides full transparency into the mathematical 'DNA' of the fit.
    """
    
    # === 1. ODE EQUATION BASED ON WAVELENGTH ===
    ode_equations = {
        "1800": {
            "name": "³F₄ → ³H₆ (NIR - Metastable State Emission)",
            "equation": "dN₁/dt = W_ET2·Yb_ex·N₃ + A₅₁·N₅ + A₆₁·N₆ - (A₁₀ + W_ET2·Yb_ex)·N₁",
            "latex": r"\frac{dN_1}{dt} = W_{ET2} \cdot [Yb^*] \cdot [N_3] + \sum A_{i1} \cdot [N_i] - (A_{10} + W_{ET2} \cdot [Yb^*]) \cdot [N_1]",
            "population": ["🔄 A₅₁ · [N₅] (Recirculation from ¹G₄)", "🔄 A₆₁ · [N₆] (Recirculation from ¹D₂)", "W_ET2 · [Yb*] · [N₃] (From ³H₄)"],
            "depopulation": ["A₁₀ · [N₁] (Radiative decay to ground)", "W_ET2 · [Yb*] · [N₁] (Up-pumping to ³H₅)"],
            "physics_note": "🔋 METASTABLE STATE: ³F₄ is the storage reservoir for upconversion. All recirculation paths feed here. Your 9.69μs lifetime data anchors this state.",
            "state_number": 1
        },
        "1230": {
            "name": "³H₅ → ³H₆ (NIR - Intermediate State)",
            "equation": "dN₂/dt = W_ET2·Yb_ex·N₁ - (A₂₀ + W_nr)·N₂",
            "latex": r"\frac{dN_2}{dt} = W_{ET2} \cdot [Yb^*] \cdot [N_1] - (A_{20} + W_{nr}) \cdot [N_2]",
            "population": ["W_ET2 · [Yb*] · [N₁] (From ³F₄)"],
            "depopulation": ["A₂₀ · [N₂] (Radiative decay)", "W_nr · [N₂] (Non-radiative)"],
            "physics_note": "Intermediate state between ³F₄ and ³H₄. Important for two-step energy transfer.",
            "state_number": 2
        },
        "775": {
            "name": "³H₄ → ³H₆ (NIR - One-Step Upconversion)",
            "equation": "dN₃/dt = W_ET1·Yb_ex·N₀ - (A₃₀ + W_ET3·Yb_ex)·N₃",
            "latex": r"\frac{dN_3}{dt} = W_{ET1} \cdot [Yb^*] \cdot [N_0] - (A_{30} + W_{ET3} \cdot [Yb^*]) \cdot [N_3]",
            "population": ["W_ET1 · [Yb*] · [N₀] (First energy transfer)", "W_CR · [N₅] · [N₀] (Cross-relaxation if Tm > 2%)"],
            "depopulation": ["A₃₀ · [N₃] (Radiative decay)", "W_nr · [N₃] (Non-radiative quenching)", "W_ET3 · [Yb*] · [N₃] (Up-pumping to Blue)"],
            "physics_note": "State ³H₄ is populated by first Energy Transfer (W_ET1) and depleted by third Energy Transfer (W_ET3) which moves population to the Blue state.",
            "state_number": 3
        },
        "477": {
            "name": "¹G₄ → ³H₆ (Blue - Three-Step Upconversion)",
            "equation": "dN₅/dt = W_ET3·Yb_ex·N₃ - (A₅₀ + A₅₁ + W_ET4·Yb_ex)·N₅",
            "latex": r"\frac{dN_5}{dt} = W_{ET3} \cdot [Yb^*] \cdot [N_3] - (A_{50} + A_{51} + W_{ET4} \cdot [Yb^*]) \cdot [N_5]",
            "population": ["W_ET3 · [Yb*] · [N₃] (From ³H₄ state)", "W_CR · [N₁] (Cross-relaxation up-feed if Tm > 2%)"],
            "depopulation": ["A₅₀ · [N₅] (Radiative to ground)", "A₅₁ · [N₅] (Recirculation to ³F₄)", "W_ET4 · [Yb*] · [N₅] (Up-pump to UV)", "W_nr · [N₅] (Non-radiative)"],
            "physics_note": "Includes Recirculation term (A₅₁) that feeds back into ³F₄ state. Critical for 5% Tm samples.",
            "state_number": 5
        },
        "362": {
            "name": "¹D₂ → ³F₄ (UV - Four-Step Upconversion)",
            "equation": "dN₆/dt = W_ET4·Yb_ex·N₅ - (A₆₁ + W_nr)·N₆",
            "latex": r"\frac{dN_6}{dt} = W_{ET4} \cdot [Yb^*] \cdot [N_5] - (A_{61} + W_{nr}) \cdot [N_6]",
            "population": ["W_ET4 · [Yb*] · [N₅] (From ¹G₄ state)"],
            "depopulation": ["A₆₁ · [N₆] (Radiative decay to ³F₄)", "W_nr · [N₆] (High phonon quenching at 362nm)"],
            "physics_note": "Highest energy state requiring four sequential energy transfers. Decays to ³F₄, feeding the system.",
            "state_number": 6
        },
        "650": {
            "name": "¹G₄ → ³F₄ (Red - Recirculation Path)",
            "equation": "dN₅/dt = W_ET3·Yb_ex·N₃ - A₅₁·N₅",
            "latex": r"\frac{dN_5}{dt} = W_{ET3} \cdot [Yb^*] \cdot [N_3] - A_{51} \cdot [N_5]",
            "population": ["W_ET3 · [Yb*] · [N₃] (From ³H₄)"],
            "depopulation": ["A₅₁ · [N₅] (Major recirculation to ³F₄)", "W_nr · [N₅] (Non-radiative)"],
            "physics_note": "🔄 This is the RED RECIRCULATION path for 5% Tm samples. Population flows back to ³F₄, maintaining system dynamics.",
            "state_number": 5
        },
        "452": {
            "name": "¹D₂ → ³F₄ (Blue/Violet - Recirculation)",
            "equation": "dN₆/dt = W_ET4·Yb_ex·N₅ - A₆₁·N₆",
            "latex": r"\frac{dN_6}{dt} = W_{ET4} \cdot [Yb^*] \cdot [N_5] - A_{61} \cdot [N_6]",
            "population": ["W_ET4 · [Yb*] · [N₅] (Sequential pumping from ¹G₄)"],
            "depopulation": ["A₆₁ · [N₆] (Radiative to ³F₄)", "W_nr · [N₆] (Phonon quenching)", "W_CR · [N₆] (Cross-relaxation if Tm > 2%)"],
            "physics_note": "🔄 High-energy recirculation. Sensitive to phonon energy (350 cm⁻¹) and pulse width. Feeds ³F₄ state.",
            "state_number": 6
        },
        "345": {
            "name": "¹I₆ → ³F₄ (UV - Top Tier State)",
            "equation": "dN₇/dt = W_ET5·Yb_ex·N₆ - (A₇₁ + W_nr)·N₇",
            "latex": r"\frac{dN_7}{dt} = W_{ET5} \cdot [Yb^*] \cdot [N_6] - (A_{71} + W_{nr}) \cdot [N_7]",
            "population": ["W_ET5 · [Yb*] · [N₆] (Requires 5 energy transfers from Yb)"],
            "depopulation": ["A₇₁ · [N₇] (Radiative to ³F₄)", "W_nr · [N₇] (Strong phonon quenching)"],
            "physics_note": "🚀 TOP-TIER STATE: Requires 4-5 sequential Yb→Tm energy transfers. Extremely sensitive to Yb concentration. Feeds ³F₄.",
            "state_number": 7
        }
    }
    
    ode_info = ode_equations.get(str(emission_wavelength), {
        "name": f"State {emission_state}",
        "equation": f"dN{emission_state}/dt = [Complex multi-level dynamics]",
        "physics_note": "Custom emission state selected.",
        "state_number": emission_state
    })
    
    # === 2. CONSTANTS TABLE ===
    constants_table = []
    
    # Excitation wavelength (pump laser)
    constants_table.append({
        "category": "Excitation",
        "constant": "λ_pump",
        "value": "980 nm",
        "description": "Yb³⁺ Absorption (²F₇/₂ → ²F₅/₂)"
    })
    
    # Time scale constant
    scale_display = {
        "ns": "1×10⁻⁶",
        "us": "1×10⁻³",
        "μs": "1×10⁻³",
        "ms": "1.0"
    }
    constants_table.append({
        "category": "Time Scale",
        "constant": f"Scale_{time_unit}",
        "value": scale_display.get(time_unit, str(time_scale)),
        "description": f"Converts {time_unit} to ms"
    })
    
    # Lattice/Phonon energy
    constants_table.append({
        "category": "Lattice",
        "constant": "ℏω",
        "value": f"{phonon_energy_cm} cm⁻¹",
        "description": "Phonon Energy (manual override)"
    })
    
    # Cross-relaxation (if active)
    if w_cr_active or doping_tm > 1.0:
        w_cr_value = params.get("W_CR", 1.25)
        constants_table.append({
            "category": "Doping",
            "constant": "W_CR",
            "value": f"{w_cr_value:.2f} ms⁻¹",
            "description": f"Cross-relaxation (Active for {doping_tm:.1f}% Tm)"
        })
    else:
        constants_table.append({
            "category": "Doping",
            "constant": "W_CR",
            "value": "0.0 ms⁻¹",
            "description": "Cross-relaxation (Inactive)"
        })
    
    # Quenching due to annealing
    a_y_scale = params.get("A_Y", 1.0)
    anneal_factor = 0.85 if anneal_temp >= 450 else 1.0
    constants_table.append({
        "category": "Quenching",
        "constant": "A_Y_scale",
        "value": f"{anneal_factor:.2f}",
        "description": f"Reduction due to {anneal_temp}°C Annealing"
    })
    
    # Branching ratio (for Blue emission)
    if str(emission_wavelength) == "477":
        beta_51 = 0.667  # Typical value for ¹G₄ → ³F₄
        constants_table.append({
            "category": "Branching",
            "constant": "β₅₁",
            "value": f"{beta_51:.3f}",
            "description": "¹G₄ → ³F₄ (Red/Recirculation)"
        })
    
    # Key fitted parameters
    constants_table.append({
        "category": "Fitted",
        "constant": "W_ET1",
        "value": f"{params.get('W_ET1', 0.0):.2f} ms⁻¹",
        "description": "1st Energy Transfer Rate"
    })
    
    if params.get('W_ET3', 0) > 0:
        constants_table.append({
            "category": "Fitted",
            "constant": "W_ET3",
            "value": f"{params.get('W_ET3', 0.0):.2f} ms⁻¹",
            "description": "3rd Energy Transfer Rate"
        })
    
    constants_table.append({
        "category": "Fitted",
        "constant": "R_P",
        "value": f"{params.get('R_P', 0.0):.2f} ms⁻¹",
        "description": "Pump Rate (980 nm)"
    })
    
    return {
        "ode": {
            "name": ode_info["name"],
            "equation": ode_info["equation"],
            "latex": ode_info.get("latex", ode_info["equation"]),
            "population": ode_info.get("population", []),
            "depopulation": ode_info.get("depopulation", []),
            "physics_note": ode_info["physics_note"],
            "state": ode_info["state_number"]
        },
        "constants": constants_table,
        "time_scale": time_scale,
        "time_unit": time_unit
    }


def generate_population_map(fit_results, selected_wavelength, params, phonon_energy_cm, doping_yb, doping_tm):
    """
    Generate directional energy flow map showing population and depopulation dynamics.
    This visualizes the physics being solved - critical for Ph.D. defense presentation.
    
    Args:
        fit_results: dict containing fitted parameters and quality metrics
        selected_wavelength: str (e.g., '775', '477', '452')
        params: dict with W_ET rates, A_rad values, W_nr losses
        phonon_energy_cm: float - phonon energy for non-radiative loss calculation
        doping_yb: float - Yb³⁺ doping percentage
        doping_tm: float - Tm³⁺ doping percentage
    
    Returns:
        str: path to saved diagram (relative to static folder)
    """
    try:
        G = nx.DiGraph()
        
        # Define states (nodes) - Match your ODE system
        states = {
            "N0": "³H₆\n(Ground)",
            "N1": "³F₄\n(1800nm)",
            "N2": "³H₅\n(1230nm)",
            "N3": "³H₄\n(775nm)",
            "N5": "¹G₄\n(477/650nm)",
            "N6": "¹D₂\n(452nm)",
            "N7": "¹I₆\n(345nm)"
        }
        
        # Add all nodes
        for node in states.keys():
            G.add_node(node)
        
        # Extract fitted parameters (all rates in ms⁻¹)
        W_ET1 = params.get("W_ET1", 0.0)  # N0 → N3 (Ground → ³H₄)
        W_ET2 = params.get("W_ET2", 0.0)  # N1 → N3 (³F₄ → ³H₄) or to N2
        W_ET3 = params.get("W_ET3", 0.0)  # N3 → N5 (³H₄ → ¹G₄ Blue)
        W_ET4 = params.get("W_ET4", 0.0)  # N5 → N6 (¹G₄ → ¹D₂)
        W_ET5 = params.get("W_ET5", 0.0)  # N6 → N7 (¹D₂ → ¹I₆)
        W_CR = params.get("W_CR", 0.0)    # Cross-relaxation
        
        # Radiative rates (A_rad in ms⁻¹)
        A_10 = params.get("A_10", 0.0)  # N1 → N0 (1800nm emission)
        A_30 = params.get("A_30", 0.0)  # N3 → N0 (775nm emission)
        A_50 = params.get("A_50", 0.0)  # N5 → N0 (477nm Blue)
        A_51 = params.get("A_51", 0.0)  # N5 → N1 (650nm Red recirculation)
        A_60 = params.get("A_60", 0.0)  # N6 → N0 (452nm)
        A_61 = params.get("A_61", 0.0)  # N6 → N1 (Recirculation)
        
        # Non-radiative loss (estimated from Energy Gap Law)
        W_nr_typical = 1.0e7 * np.exp(-4.0e-3 * phonon_energy_cm)  # Order of magnitude
        
        # Create figure with custom styling
        fig, ax = plt.subplots(figsize=(13, 9), facecolor='#f8f9fa')
        
        # Node positions - vertical energy ladder
        pos = {
            "N0": (5, 0),    # Ground state (center bottom)
            "N1": (2, 1.5),  # ³F₄ metastable (left)
            "N2": (8, 1.8),  # ³H₅ (right)
            "N3": (5, 3.0),  # ³H₄ (center)
            "N5": (5, 5.5),  # ¹G₄ Blue (center)
            "N6": (5, 7.5),  # ¹D₂ (center)
            "N7": (5, 9.5)   # ¹I₆ top (center)
        }
        
        # Determine active emission state (highlight in visualization)
        active_states = {"775": "N3", "477": "N5", "650": "N5", "452": "N6", "362": "N6", "345": "N7", "1800": "N1", "1230": "N2"}
        highlighted_state = active_states.get(selected_wavelength, "N3")
        
        # Draw nodes with energy-based coloring
        node_colors = []
        node_sizes = []
        for node in G.nodes():
            if node == highlighted_state:
                node_colors.append('#ff6b6b')  # Red for active emission state
                node_sizes.append(3500)
            elif node == "N0":
                node_colors.append('#4a5568')  # Dark gray for ground
                node_sizes.append(3000)
            else:
                node_colors.append('#4299e1')  # Blue for excited states
                node_sizes.append(2800)
        
        nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=node_sizes, 
                               alpha=0.9, edgecolors='white', linewidths=3, ax=ax)
        nx.draw_networkx_labels(G, pos, labels=states, font_size=10, 
                                font_weight='bold', font_color='white', ax=ax)
        
        # Define edges with physics labels
        edges_list = []
        
        # POPULATION PATHS (Green arrows - Energy Transfer)
        if W_ET1 > 0.01:
            edges_list.append(("N0", "N3", f"ET1\n{W_ET1:.1f}", "green", 2.5, "-|>"))
        if W_ET2 > 0.01:
            edges_list.append(("N1", "N3", f"ET2\n{W_ET2:.1f}", "green", 2.0, "-|>"))
        if W_ET3 > 0.01:
            edges_list.append(("N3", "N5", f"ET3\n{W_ET3:.1f}", "green", 2.5, "-|>"))
        if W_ET4 > 0.01:
            edges_list.append(("N5", "N6", f"ET4\n{W_ET4:.1f}", "green", 2.0, "-|>"))
        if W_ET5 > 0.01:
            edges_list.append(("N6", "N7", f"ET5\n{W_ET5:.1f}", "green", 2.0, "-|>"))
        
        # RECIRCULATION PATHS (Red arcs - Return population to lower states)
        if A_51 > 0.01:
            edges_list.append(("N5", "N1", f"A₅₁\n{A_51:.2f}", "red", 2.0, "-|>"))
        if A_61 > 0.01:
            edges_list.append(("N6", "N1", f"A₆₁\n{A_61:.2f}", "red", 1.5, "-|>"))
        
        # RADIATIVE EMISSION (Blue arrows - Observable light)
        if A_30 > 0.01:
            edges_list.append(("N3", "N0", f"775nm\n{A_30:.2f}", "blue", 2.0 if highlighted_state == "N3" else 1.0, "-|>"))
        if A_50 > 0.01:
            edges_list.append(("N5", "N0", f"477nm\n{A_50:.2f}", "blue", 2.5 if highlighted_state == "N5" else 1.0, "-|>"))
        if A_60 > 0.01:
            edges_list.append(("N6", "N0", f"452nm\n{A_60:.2f}", "blue", 2.0 if highlighted_state == "N6" else 1.0, "-|>"))
        
        # Draw edges with custom styling
        for u, v, label, color, width, arrowstyle in edges_list:
            G.add_edge(u, v)
            edge_color = color if color != 'green' else '#48bb78'  # Better green
            edge_color = edge_color if color != 'blue' else '#3182ce'  # Better blue
            
            # Use curved connections for recirculation
            rad = 0.3 if color == 'red' else 0.0
            
            nx.draw_networkx_edges(G, pos, edgelist=[(u, v)], edge_color=edge_color,
                                   width=width, alpha=0.8, arrowsize=20,
                                   arrowstyle=arrowstyle, connectionstyle=f"arc3,rad={rad}",
                                   ax=ax)
            
            # Add edge labels
            if rad > 0:
                # Curved edge - place label offset
                label_pos_x = (pos[u][0] + pos[v][0]) / 2 - 1.5
                label_pos_y = (pos[u][1] + pos[v][1]) / 2
            else:
                label_pos_x = (pos[u][0] + pos[v][0]) / 2 + 0.3
                label_pos_y = (pos[u][1] + pos[v][1]) / 2
            
            ax.text(label_pos_x, label_pos_y, label, fontsize=8, 
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=edge_color, alpha=0.9),
                   ha='center', va='center')
        
        # Add legend
        legend_elements = [
            plt.Line2D([0], [0], color='#48bb78', lw=3, label='Population (ET from Yb³⁺)'),
            plt.Line2D([0], [0], color='#3182ce', lw=3, label=f'Radiative Emission ({selected_wavelength} nm)'),
            plt.Line2D([0], [0], color='red', lw=2, label='Recirculation (A₅₁, A₆₁)'),
            plt.Line2D([0], [0], color='orange', lw=1, linestyle='--', label=f'Non-Radiative Loss ({phonon_energy_cm} cm⁻¹)')
        ]
        ax.legend(handles=legend_elements, loc='upper right', fontsize=9, framealpha=0.95)
        
        # Add title with fit quality
        r2_value = fit_results.get('r2', 0.0)
        title = f"Population Dynamics Map: {selected_wavelength} nm Emission\n"
        title += f"Yb: {doping_yb:.1f}%, Tm: {doping_tm:.2f}% | R² = {r2_value:.4f}"
        ax.set_title(title, fontsize=13, fontweight='bold', pad=15)
        
        # Add physics note
        note = f"🔬 Green arrows: Energy Transfer (W_ET) | Blue arrows: Measured light (A_rad)\n"
        note += f"Red arcs: Recirculation feeding ³F₄ metastable | Rates in ms⁻¹"
        ax.text(0.5, -0.05, note, fontsize=9, ha='center', transform=ax.transAxes,
               bbox=dict(boxstyle='round,pad=0.5', facecolor='#fff3cd', alpha=0.9))
        
        ax.set_xlim(-1, 11)
        ax.set_ylim(-1, 11)
        ax.axis('off')
        
        plt.tight_layout()
        
        # Save figure
        output_path = 'static/plots/dynamics_map.png'
        
        # Ensure directory exists
        import os
        os.makedirs('static/plots', exist_ok=True)
        print(f"📁 Saving dynamics map to: {os.path.abspath(output_path)}")
        
        plt.savefig(output_path, dpi=150, facecolor='#f8f9fa', bbox_inches='tight')
        plt.close()
        
        # Verify file was created
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            print(f"✅ Population dynamics map saved successfully!")
            print(f"   Path: {output_path}")
            print(f"   Size: {file_size} bytes")
        else:
            print(f"❌ ERROR: File was not created at {output_path}")
            return None
        
        return output_path
        
    except Exception as e:
        print(f"⚠️ Failed to generate population map: {str(e)}")
        traceback.print_exc()
        return None



from flask import Response

@app.route("/")
def index():
    with open("interactive_fitter.html") as f:
        html = f.read()
    return Response(html, mimetype="text/html")


@app.route("/styles.css")
def styles():
    return send_from_directory(".", "styles.css")


@app.route("/static/plots/<path:filename>")
def serve_plots(filename):
    """Serve generated plot images"""
    return send_from_directory("static/plots", filename)


@app.route("/fit", methods=["POST"])
def fit():
    global current_physics_config
    
    payload = request.get_json(silent=True) or {}
    time = np.array(payload.get("time", []), dtype=float)
    intensity = np.array(payload.get("intensity", []), dtype=float)
    
    # Check if physics has been configured
    if not current_physics_config.get("configured", False):
        print(f"⚠️ WARNING: Physics not configured! Using default settings. Click 'Apply & Configure Solver' first!")
        return jsonify({
            "error": "Physics engine not configured. Please click 'Apply & Configure Solver' before fitting.",
            "status": "not_configured"
        }), 400
    
    # Use configured values or payload values (configured takes precedence)
    doping_yb = current_physics_config.get("doping_yb", float(payload.get("doping_yb", 10.0)))
    doping_tm = current_physics_config.get("doping_tm", float(payload.get("doping_tm", 0.01)))
    anneal_temp = current_physics_config.get("anneal_temp", float(payload.get("anneal_temp", 500.0)))
    
    emission = str(payload.get("emission", "477"))
    host = str(payload.get("host", "YF3"))
    model_choice = str(payload.get("model", "multilevel_ode"))
    pulse_width_us = float(payload.get("pulse_width_us", 0.0))
    delay_ms = float(payload.get("delay_ms", 0.0))
    rep_rate_hz = float(payload.get("rep_rate_hz", 0.0))
    filter_nm = float(payload.get("filter_nm", 0.0))
    excitation_wavelength = float(payload.get("excitation_wavelength", 980.0))
    
    # === EXTRACT NON-RADIATIVE PHYSICS FROM PAYLOAD ===
    # If manual anchor mode is active, override the default configuration
    nr_mode = str(payload.get("nr_mode", "theory"))
    use_anchor = bool(payload.get("use_anchor", False))
    exp_tau_3H4_us = float(payload.get("exp_tau_3H4_us", 0.0))
    tau_feeding_3F4_us = float(payload.get("tau_feeding_3F4_us", 0.0))
    tau_rad_3H4_us = float(payload.get("tau_rad_3H4_us", 0.0))
    phonon_energy_cm = float(payload.get("phonon_energy_cm", current_physics_config.get("phonon_energy_cm", 350.0)))
    coupling_constant = float(payload.get("coupling_constant", 1.0e7))
    alpha_parameter = float(payload.get("alpha_parameter", 4.0e-3))
    time_offset_ns = float(payload.get("time_offset_ns", 0.0))  # NEW: Extract time offset
    
    print(f"\n{'='*60}")
    print(f"=== MANUAL ANCHOR PARAMETERS FROM PAYLOAD ===")
    print(f"{'='*60}")
    print(f"NR Mode: {nr_mode}")
    print(f"Use Anchor: {use_anchor}")
    print(f"Exp τ(³H₄): {exp_tau_3H4_us} μs")
    print(f"τ Feeding (³F₄): {tau_feeding_3F4_us} μs")
    print(f"τ Radiative (³H₄): {tau_rad_3H4_us} μs")
    print(f"Phonon Energy: {phonon_energy_cm} cm⁻¹")
    print(f"Coupling C: {coupling_constant:.2e}")
    print(f"Alpha α: {alpha_parameter:.2e}")
    print(f"Time Offset (t₀): {time_offset_ns} ns")  # NEW: Display time offset
    print(f"{'='*60}\n")
    
    # Update current_physics_config with these values
    if use_anchor and exp_tau_3H4_us > 0:
        print(f"\n{'='*70}")
        print(f"🔒 MANUAL ANCHOR MODE ACTIVE - Locking ³H₄ lifetime to {exp_tau_3H4_us} μs")
        print(f"{'='*70}")
        print(f"   Experimental τ: {exp_tau_3H4_us} μs")
        print(f"   Converted to ms: {exp_tau_3H4_us/1000.0:.6f} ms")
        print(f"   Calculated A_30: {1000.0/exp_tau_3H4_us:.2f} ms⁻¹")
        print(f"   → This decay rate will be FIXED (not fitted)")
        print(f"   → Optimizer will only adjust: R_P, A_Y, W_ET1, W_ET2, W_ET3, A_10")
        print(f"{'='*70}\n")
        current_physics_config["nr_mode"] = "manual"
        current_physics_config["use_anchor"] = True
        current_physics_config["exp_tau_3H4_us"] = exp_tau_3H4_us
        current_physics_config["tau_feeding_3F4_us"] = tau_feeding_3F4_us
        current_physics_config["tau_rad_3H4_us"] = tau_rad_3H4_us
    else:
        print(f"\n{'='*70}")
        print(f"📐 THEORETICAL MODE - Using energy gap law")
        print(f"{'='*70}")
        print(f"   W_nr will be calculated from phonon energy")
        print(f"   All decay rates (including A_30) will be fitted")
        print(f"{'='*70}\n")
        current_physics_config["nr_mode"] = "theory"
        current_physics_config["use_anchor"] = False
    
    current_physics_config["phonon_energy_cm"] = phonon_energy_cm
    current_physics_config["coupling_constant"] = coupling_constant
    current_physics_config["alpha_parameter"] = alpha_parameter
    current_physics_config["time_offset_ns"] = time_offset_ns  # NEW: Store time offset
    
    # === APPLY STORED TIME SCALE FROM CONFIGURATION ===
    # This is the KEY fix - use the scale factor determined by "Apply Settings"
    time_scale = current_physics_config.get("time_scale", 1.0)
    time_unit = current_physics_config.get("time_unit", "ms")
    
    # Map emission wavelength to state index in ODE array
    # State vector: [N_Y0, N_Y1, N_T0, N_T1, N_T2, N_T3, N_T4, N_T5, N_T6]
    # Indices:      [  0,    1,    2,    3,    4,    5,    6,    7,    8]
    # States:       [ Yb₀,  Yb*, ³H₆,  ³F₄,  ³H₅,  ³H₄, ³F₂/₃, ¹G₄,  ¹D₂]
    emission_map = {
        "1800": 3,  # ³F₄ → ³H₆ (N_T1 - Metastable state)
        "1230": 4,  # ³H₅ → ³H₆ (N_T2 - Intermediate NIR)
        "775": 5,   # ³H₄ → ³H₆ (N_T3 - NIR) ← CRITICAL FIX: Was 4, should be 5!
        "650": 7,   # ¹G₄ → ³F₄ (N_T5 - Red recirculation)
        "477": 7,   # ¹G₄ → ³H₆ (N_T5 - Blue)
        "452": 8,   # ¹D₂ → ³F₄ (N_T6 - Blue/Violet recirculation)
        "362": 8,   # ¹D₂ → ³F₄ (N_T6 - UV)
        "345": 8    # ¹I₆ → ³F₄ (N_T6 - UV - Highest tier)
    }
    emission_state = emission_map.get(emission, 5)
    
    print(f"\n📊 DEBUG: /fit endpoint called | Data points: {len(time)} | Intensity range: [{np.min(intensity):.2e}, {np.max(intensity):.2e}]")
    print(f"🎛️ Using configured time scale: {time_scale:.2e} ({time_unit} → ms)")
    print(f"📡 DEBUG: Emission wavelength: {emission} nm → State {emission_state}")
    
    # Apply the scale factor (raw_time * scale = time_in_ms)
    # For ns data: 640,000 ns * 1e-6 = 0.64 ms 
    time_ms = time * time_scale
    
    # === PRINT DETAILED ODE PHYSICS ===
    print(f"\n{'='*60}")
    print(f"=== ODE PHYSICS INITIALIZED ===")
    
    # State-specific ODE details
    ode_details = {
        1: {  # 1800 nm - NIR (³F₄ - METASTABLE STATE)
            "name": "N₁ (³F₄ → ³H₆ | 1800nm) - METASTABLE STORAGE STATE",
            "population": [
                f"  (+) Recirculation: A₅₁ × [N₅] (from ¹G₄)",
                f"  (+) Recirculation: A₆₁ × [N₆] (from ¹D₂)",
                f"  (+) Recirculation: A₇₁ × [N₇] (from ¹I₆)",
                f"  (+) ET2 Transfer: W_ET2 × [Yb_ex] × [N₃]"
            ],
            "depopulation": [
                f"  (-) Rad Decay:    A₁₀ × [N₁]",
                f"  (-) ET2 Up-pump:  W_ET2 × [Yb_ex] × [N₁]"
            ]
        },
        2: {  # 1230 nm - NIR (³H₅)
            "name": "N₂ (³H₅ → ³H₆ | 1230nm)",
            "population": [
                f"  (+) ET2 Transfer: W_ET2 × [Yb_ex] × [N₁] (from ³F₄)"
            ],
            "depopulation": [
                f"  (-) Rad Decay:    A₂₀ × [N₂]",
                f"  (-) Non-Rad:      W_nr({current_physics_config.get('phonon_energy_cm', 350)} cm⁻¹) × [N₂]"
            ]
        },
        4: {  # 775 nm - NIR (³H₄)
            "name": "N₃ (³H₄ → ³H₆ | 775nm)",
            "population": [
                f"  (+) ET1 Transfer: W_ET1 × [Yb_ex] × [N₀]",
                f"  (+) CR Feed:      W_CR × [N₅] × [N₀] (If Tm > 2%)"
            ],
            "depopulation": [
                f"  (-) Rad Decay:    A₃₀ × [N₃]",
                f"  (-) Non-Rad:      W_nr({current_physics_config.get('phonon_energy_cm', 350)} cm⁻¹) × [N₃]",
                f"  (-) ET3 Up-pump:  W_ET3 × [Yb_ex] × [N₃]"
            ]
        },
        6: {  # 477 nm - Blue (¹G₄)
            "name": "N₅ (¹G₄ → ³H₆ | 477nm)",
            "population": [
                f"  (+) ET3 Transfer: W_ET3 × [Yb_ex] × [N₃]",
                f"  (+) CR Up-feed:   W_CR × [N₁] (If Tm > 2%)"
            ],
            "depopulation": [
                f"  (-) Rad Decay:    A₅₀ × [N₅]",
                f"  (-) Recirculation: A₅₁ × [N₅] → N₁ (³F₄)",
                f"  (-) ET4 Up-pump:  W_ET4 × [Yb_ex] × [N₅]",
                f"  (-) Non-Rad:      W_nr({current_physics_config.get('phonon_energy_cm', 350)} cm⁻¹) × [N₅]"
            ]
        },
        7: {  # 362 nm - UV (¹D₂)
            "name": "N₆ (¹D₂ → ³H₆ | 362nm)",
            "population": [
                f"  (+) ET4 Transfer: W_ET4 × [Yb_ex] × [N₅]"
            ],
            "depopulation": [
                f"  (-) Rad Decay:    A₆₀ × [N₆]",
                f"  (-) Non-Rad:      W_nr({current_physics_config.get('phonon_energy_cm', 350)} cm⁻¹) × [N₆]"
            ]
        },
        8: {  # 345 nm - UV (¹I₆ - TOP TIER)
            "name": "N₇ (¹I₆ → ³F₄ | 345nm) - TOP TIER STATE",
            "population": [
                f"  (+) ET5 Transfer: W_ET5 × [Yb_ex] × [N₆] (Requires 5 sequential ET steps)"
            ],
            "depopulation": [
                f"  (-) Recirculation: A₇₁ × [N₇] → N₁ (³F₄)",
                f"  (-) Non-Rad:      W_nr({current_physics_config.get('phonon_energy_cm', 350)} cm⁻¹) × [N₇] (Very strong)"
            ]
        }
    }
    
    ode_info = ode_details.get(emission_state, {
        "name": f"N{emission_state} (Custom State)",
        "population": ["  (+) [Multi-level dynamics]"],
        "depopulation": ["  (-) [Multi-level dynamics]"]
    })
    
    print(f"Target State: {ode_info['name']}")
    print(f"{'-'*60}")
    print(f"EXCITATION:")
    print(f"  λ_pump = 980 nm (Yb³⁺: ²F₇/₂ → ²F₅/₂)")
    print(f"{'-'*60}")
    print(f"POPULATION TERMS:")
    for term in ode_info['population']:
        print(term)
    print(f"\nDEPOPULATION TERMS:")
    for term in ode_info['depopulation']:
        print(term)
    print(f"{'-'*60}")
    print(f"CONSTANTS APPLIED:")
    print(f"  Phonon Energy: {current_physics_config.get('phonon_energy_cm', 350)} cm⁻¹")
    print(f"  Time Scale:    {time_scale:.2e} ({time_unit} → ms)")
    print(f"  Pulse Width:   {pulse_width_us} μs")
    print(f"  Yb Doping:     {doping_yb:.2f}%")
    print(f"  Tm Doping:     {doping_tm:.4f}%")
    print(f"  CR Active:     {current_physics_config.get('w_cr_active', False) or doping_tm > 1.0}")
    print(f"{'='*60}\n")
    
    print(f"🕐 Time converted: Peak = {np.max(time):.2f} {time_unit} → {np.max(time_ms):.4f} ms")
    print(f"🧪 DEBUG: Composition: {doping_yb:.2f}% Yb, {doping_tm:.4f}% Tm | Anneal: {anneal_temp}°C | Emission state: {emission_state}")

    if time_ms.size == 0 or intensity.size == 0:
        return jsonify({"error": "time and intensity are required"}), 400
    if time_ms.size != intensity.size:
        return jsonify({"error": "time and intensity lengths must match"}), 400

    # === DATA PREPROCESSING FOR BETTER FIT QUALITY ===
    # These steps dramatically improve R² by removing noise and background
    intensity_processed = intensity.copy()
    preprocessing_applied = []
    
    # 1. BASELINE CORRECTION: Subtract detector background
    # Critical for avoiding "infinite tail" artifacts
    baseline = np.min(intensity_processed)
    if baseline > 0:
        intensity_processed = intensity_processed - baseline
        preprocessing_applied.append(f"Baseline(-{baseline:.2e})")
        print(f"🔧 Baseline correction applied: Subtracted {baseline:.2e}")
    
    # 2. SMOOTHING: Reduce shot noise (if requested)
    # Helps with noisy detector data
    smoothing_window = int(payload.get("smoothing_window", 0))
    if smoothing_window >= 3:
        # Simple moving average
        kernel = np.ones(smoothing_window) / smoothing_window
        intensity_processed = np.convolve(intensity_processed, kernel, mode='same')
        preprocessing_applied.append(f"Smooth(w={smoothing_window})")
        print(f"🔧 Smoothing applied: Window size = {smoothing_window}")
    
    # 3. NORMALIZATION: Scale peak to 1.0
    # Makes cost function focus on decay shape, not absolute intensity
    max_intensity = np.max(intensity_processed)
    if max_intensity > 0:
        intensity_processed = intensity_processed / max_intensity
        preprocessing_applied.append("Normalized")
        print(f"🔧 Normalization applied: Peak scaled to 1.0 (was {max_intensity:.2e})")
    
    preprocess_str = " → ".join(preprocessing_applied) if preprocessing_applied else "None"
    print(f"📋 Preprocessing pipeline: {preprocess_str}")
    print(f"📊 Processed intensity range: [{np.min(intensity_processed):.4f}, {np.max(intensity_processed):.4f}]")

    try:
        if model_choice == "multilevel_ode":
            # === PASS MANUAL ANCHOR PARAMETERS TO FITTING FUNCTION ===
            fit_result = model.fit_multilevel_ode(
                time_ms,
                intensity_processed,
                doping_yb,
                doping_tm,
                emission_state=emission_state,
                host=host,
                anneal_temp=anneal_temp,
                pulse_width_us=pulse_width_us,
                constrained=True,
                # Manual anchor parameters from UI
                nr_mode=nr_mode,
                use_anchor=use_anchor,
                exp_tau_3H4_us=exp_tau_3H4_us,
                tau_feeding_3F4_us=tau_feeding_3F4_us,
                tau_rad_3H4_us=tau_rad_3H4_us,
                phonon_energy_cm=phonon_energy_cm,
                coupling_constant=coupling_constant,
                alpha_parameter=alpha_parameter,
                time_offset_ns=time_offset_ns  # NEW: Pass time offset to solver
            )
        else:
            fit_result = model.fit_ode_rate_equations(
                time_ms,
                intensity_processed,
                doping_yb,
                doping_tm,
                emission_state=emission_state
            )
    except RuntimeError as e:
        print(f"❌ DEBUG: RuntimeError in fitting | Error: {str(e)}")
        traceback.print_exc()
        return jsonify({
            "error": str(e),
            "status": "failed",
            "suggestion": "Try: 1) Check emission_state matches your wavelength (State 6 for 477nm Blue, State 4 for 775nm NIR, State 7 for 362nm UV), 2) Verify time units (ns→ms conversion), 3) Enable baseline correction & normalization"
        }), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            "error": f"Fitting failed: {str(e)}",
            "status": "failed"
        }), 500
    
    params = fit_result["params"]

    # Map ODE rate constants to lifetimes for display
    if model_choice == "multilevel_ode":
        # Use Effective Lifetime (τ_eff) - Ph.D.-quality metric accounting for rise time
        # τ_eff = ∫[I(t)/I_max]dt represents area under normalized decay curve
        tau_eff_ms = fit_result.get("tau_eff_ms", 1.0)
        avg_lifetime = tau_eff_ms  # Primary lifetime metric
        
        # Extract individual rate-based lifetimes for comparison
        tau_yb = 1.0 / max(params.get("A_Y", 1e-12), 1e-12)  # Yb lifetime
        tau_tm_3f4 = 1.0 / max(params.get("A_10", 1e-12), 1e-12)  # Tm 3F4 lifetime
        tau_tm_3h4 = 1.0 / max(params.get("A_30", 1e-12), 1e-12)  # Tm 3H4 lifetime
        
        # For HTML display: Map ODE parameters to expected bi-exp-like fields
        # tau1 = Effective lifetime (gold standard for upconversion)
        # tau2 = Yb lifetime (donor dynamics)
        # A1 = Normalized peak intensity (from fit scaling)
        # A2 = 0 (ODE model uses population dynamics, not amplitude decomposition)
        tau1_display = tau_eff_ms
        tau2_display = tau_yb
        
    else:
        # Legacy non-ODE models
        if emission_state == 6:
            lifetime_rate = params.get("A_T5", params["A_T4"])
        elif emission_state == 7:
            lifetime_rate = params.get("A_T6", params["A_T4"])
        else:
            lifetime_rate = params["A_T4"]
        avg_lifetime = 1 / max(lifetime_rate, 1e-12)
        tau1_display = avg_lifetime
        tau2_display = avg_lifetime * 0.4

    ref_lifetime = max(time.max() * 0.5, 1e-12)
    efficiency = max(0.0, min(100.0, (1 - (avg_lifetime / ref_lifetime)) * 100))

    # Build comprehensive report with metadata for Ph.D. analysis
    response = {
        # METADATA: Environmental factors that explain fitted parameters
        "metadata": {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "host_material": host,
            "annealing_temp_C": float(anneal_temp),
            "yb_doping_mol_percent": float(doping_yb),
            "tm_doping_mol_percent": float(doping_tm),
            "emission_wavelength_nm": emission,
            "pulse_width_us": float(pulse_width_us),
            "phonon_energy_cm": current_physics_config.get("phonon_energy_cm", 350),  # Use configured value
            "fit_quality_notes": {
                "r2_threshold": 0.90,
                "expected_W_ET_range_ms": "0.1 to 10 for 10% Yb",
                "cross_relaxation_active": doping_tm > 1.0
            }
        },
        
        # FITTING RESULTS: Core physics
        "model": model_choice,
        "emission": emission,
        "host": host,
        "anneal_temp": anneal_temp,
        "pulse_width_us": pulse_width_us,
        "delay_ms": delay_ms,
        "rep_rate_hz": rep_rate_hz,
        "filter_nm": filter_nm,
        "r2": float(fit_result["r2"]),
        "avg_lifetime": float(avg_lifetime),
        "tau1": float(tau1_display),
        "tau2": float(tau2_display),
        "A1": float(fit_result["scale"]),
        "A2": 0.0,
        "efficiency": float(efficiency),
        "params": {k: float(v) for k, v in params.items()},
        "physics_table": fit_result.get("physics_table", []),  # Rate constant table for Ph.D. analysis
        "fitted_intensity": fit_result["fitted_intensity"].tolist(),
        "measured_intensity": fit_result["measured_intensity"].tolist(),
    }
    
    # === GENERATE PH.D.-LEVEL PHYSICS OUTPUT ===
    # Show exact ODE equation and physicochemical constants used in the fit
    physics_output = generate_physics_output(
        emission_wavelength=emission,
        emission_state=emission_state,
        params=params,
        time_scale=time_scale,
        time_unit=time_unit,
        phonon_energy_cm=current_physics_config.get("phonon_energy_cm", 350),
        doping_yb=doping_yb,
        doping_tm=doping_tm,
        w_cr_active=current_physics_config.get("w_cr_active", False),
        anneal_temp=anneal_temp
    )
    response["physics_output"] = physics_output
    
    print(f"🔬 Physics Output Generated: ODE for {physics_output['ode']['name']}")
    print(f"   Equation: {physics_output['ode']['equation']}")
    print(f"   Constants: {len(physics_output['constants'])} parameters documented")
    
    # === GENERATE POPULATION DYNAMICS VISUALIZATION ===
    # Create directional energy flow map for Ph.D. defense
    print(f"\n🎨 Starting population dynamics diagram generation...")
    try:
        diagram_path = generate_population_map(
            fit_results=fit_result,
            selected_wavelength=emission,
            params=params,
            phonon_energy_cm=current_physics_config.get("phonon_energy_cm", 350),
            doping_yb=doping_yb,
            doping_tm=doping_tm
        )
        if diagram_path:
            response["dynamics_map"] = diagram_path
            print(f"✅ Dynamics map added to response: {diagram_path}")
            print(f"   Frontend should request: /{diagram_path}")
        else:
            print(f"⚠️ Population dynamics map generation returned None")
    except Exception as e:
        print(f"❌ ERROR generating dynamics map: {str(e)}")
        traceback.print_exc()
    
    print(f"✅ DEBUG: /fit endpoint completed successfully | Returning {len(response['fitted_intensity'])} data points\n")
    return jsonify(response)


@app.route("/api/configure_physics", methods=["POST"])
def configure_physics():
    """
    Configure physics engine based on experimental parameters.
    This acts as a "control gate" to select the appropriate model
    and bounds before fitting starts.
    """
    print(f"\n🔧 DEBUG: /api/configure_physics called")
    try:
        config = request.get_json(silent=True) or {}
        
        # Extract configuration
        time_unit = config.get("time_unit", "ms")
        doping_yb = float(config.get("doping_yb", 10.0))
        doping_tm = float(config.get("doping_tm", 0.01))
        anneal_temp = float(config.get("anneal_temp", 500.0))
        host = config.get("host", "YF3")
        lattice_energy = float(config.get("lattice_energy", 0.0))
        phonon_energy_cm = float(config.get("phonon_energy_cm", 350.0))  # Manual override
        
        # Extract advanced measurement settings
        integration_time = float(config.get("integration_time", 10.0))
        emission_bandwidth = float(config.get("emission_bandwidth", 4.0))
        steady_count_rate = float(config.get("steady_count_rate", 0.0))
        pulse_count_rate = float(config.get("pulse_count_rate", 0.0))
        laser_power = float(config.get("laser_power", 100.0))
        nd_filter_used = config.get("nd_filter_used", False)
        
        print(f"📥 DEBUG: Received phonon_energy_cm from frontend: {phonon_energy_cm} cm⁻¹")
        print(f"⚙️ DEBUG: Advanced settings - IntTime: {integration_time}ms, BW: {emission_bandwidth}nm, CR: {steady_count_rate}/{pulse_count_rate} kcps, Power: {laser_power}%")
        print(f"📦 DEBUG: Full config received: {config}")
        
        # Convert doping to fractions
        n_yb_fraction = doping_yb / 100.0
        n_tm_fraction = doping_tm / 100.0
        
        # === MODEL SELECTION BASED ON TM CONCENTRATION ===
        # Low Tm (<0.1%): Isolated ions, no cross-relaxation
        # Optimal (0.1-0.2%): Peak efficiency, minimal W_CR
        # High Tm (>0.2%): W_CR active, recirculation critical
        
        if n_tm_fraction < 0.001:  # <0.1% Tm
            model_selected = "LINEAR_UC_MODEL"
            regime = "Isolated Ions (W_CR=0)"
            w_cr_active = False
        elif n_tm_fraction > 0.002:  # >0.2% Tm
            model_selected = "RECIRCULATING_MODEL"
            regime = "High Concentration (W_CR Active)"
            w_cr_active = True
        else:  # 0.1-0.2% Tm
            model_selected = "OPTIMAL_MODEL"
            regime = "Optimal (10%Yb/0.1%Tm)"
            w_cr_active = False
        
        # === ADAPTIVE W_ET BOUNDS BASED ON YB CONCENTRATION ===
        if n_yb_fraction < 0.05:
            w_et_upper = 10.0  # Weak ET
        elif n_yb_fraction > 0.15:
            w_et_upper = 50.0  # Strong ET
        else:
            w_et_upper = 20.0  # Default
        
        # === INFLUENCE OF ADVANCED MEASUREMENT SETTINGS ===
        # Laser power affects pump rate scaling
        pump_scale_factor = laser_power / 100.0  # 0-1 scale
        
        # Count rates affect SNR weighting in optimization
        # Higher count rates = better SNR = tighter bounds
        if pulse_count_rate > 0:
            snr_factor = np.log10(pulse_count_rate + 1) / 3.0  # Normalize to ~0-1
            snr_factor = np.clip(snr_factor, 0.1, 1.0)  # Prevent extreme values
        else:
            snr_factor = 1.0  # Default if not provided
        
        # Emission bandwidth affects spectral purity (narrower = better)
        # Typical: 1-10 nm BW
        spectral_purity = 5.0 / max(emission_bandwidth, 1.0)  # Inverse relationship
        spectral_purity = np.clip(spectral_purity, 0.5, 2.0)
        
        # Integration time affects fit window - longer time = better long-tail resolution
        fit_window_scale = integration_time / 10.0  # Normalized to 10ms baseline
        fit_window_scale = np.clip(fit_window_scale, 0.5, 5.0)
        
        # Adjust W_ET upper bound based on measurement quality
        w_et_upper *= snr_factor  # Better SNR allows tighter bounds
        
        # ND filter presence reduces effective pump power and signal intensity
        # ND2 filter has 1% transmission (OD = 2.0, blocks 99% of light)
        if nd_filter_used:
            pump_scale_factor *= 0.01  # ND2: 1% transmission
            print(f"🔴 ND2 Filter Active: Pump and signal scaled to 1% transmission")
        
        print(f"\n{'='*60}")
        print(f"MEASUREMENT QUALITY FACTORS")
        print(f"{'='*60}")
        print(f"Pump Scale Factor: {pump_scale_factor:.4f} (Laser Power: {laser_power}% | ND Filter: {'ND2 (1%)' if nd_filter_used else 'None'})")
        print(f"SNR Factor: {snr_factor:.2f} (Pulse CR: {pulse_count_rate} kcps)")
        print(f"Spectral Purity: {spectral_purity:.2f} (BW: {emission_bandwidth} nm)")
        print(f"Fit Window Scale: {fit_window_scale:.2f} (Integration: {integration_time} ms)")
        print(f"Adjusted W_ET Upper: {w_et_upper:.1f} ms\u207b\u00b9")
        print(f"{'='*60}\n")
        
        # === NON-RADIATIVE PARAMETERS ===
        nr_config = config.get("nr_config", {})
        if nr_config:
            exp_tau_3H4 = nr_config.get("exp_tau_3H4_us", 0)
            tau_feeding_3F4 = nr_config.get("tau_feeding_3F4_us", 0)
            tau_rad_3H4 = nr_config.get("tau_rad_3H4_us", 0)
            nr_mode = nr_config.get("nr_mode", "theory")
            coupling_c = nr_config.get("coupling_constant", 1.0e7)
            alpha_param = nr_config.get("alpha_parameter", 4.0e-3)
            use_anchor = nr_config.get("use_anchor", False)
            
            print(f"\n{'='*60}")
            print(f"NON-RADIATIVE & TRANSITION PARAMETERS")
            print(f"{'='*60}")
            print(f"Phonon Energy: {phonon_energy_cm} cm⁻¹")
            print(f"Mode: {'MANUAL ANCHOR' if nr_mode == 'manual' else 'THEORETICAL'}")
            print(f"-" * 60)
            
            if tau_feeding_3F4 > 0:
                print(f"Feeding State (³F₄): τ = {tau_feeding_3F4} μs")
            if tau_rad_3H4 > 0:
                print(f"Target Radiative (³H₄): τ_rad = {tau_rad_3H4} μs")
            
            if use_anchor and exp_tau_3H4 > 0:
                print(f"\n🔒 ANCHOR MODE ACTIVE:")
                print(f"   Experimental τ(³H₄) = {exp_tau_3H4} μs")
                print(f"   → W_nr = 1/τ_exp - A_rad")
                if tau_rad_3H4 > 0:
                    w_nr_calculated = (1000.0 / exp_tau_3H4) - (1000.0 / tau_rad_3H4)
                    print(f"   → W_nr = {w_nr_calculated:.3f} ms⁻¹ (locked)")
                print(f"   → Depopulation rate LOCKED for 775nm state")
                print(f"   → Optimizer only adjusts population terms (W_ET)")
            else:
                print(f"\n📐 THEORETICAL MODE:")
                print(f"   W_nr = C · e^(-α·ΔE)")
                print(f"   Coupling Constant (C): {coupling_c:.2e}")
                print(f"   Alpha (α): {alpha_param:.2e}")
            print(f"{'='*60}\n")
        
        # === TIME UNIT SCALING INFO ===
        time_scale_factor = {
            "ns": 1_000_000.0,
            "us": 1_000.0,
            "ms": 1.0
        }.get(time_unit, 1.0)
        
        # === LATTICE ENERGY EFFECT ON PHONON COUPLING ===
        # Low U_L (fluorides): Low phonon energy, longer lifetimes
        # High U_L (oxides): High phonon energy, more non-radiative decay
        phonon_regime = "Unknown"
        if lattice_energy > 0:
            if lattice_energy < 3000:
                phonon_regime = "Low Phonon (Fluoride-like)"
            elif lattice_energy > 5000:
                phonon_regime = "High Phonon (Oxide-like)"
            else:
                phonon_regime = "Moderate Phonon"
        
        print(f"\n{'='*60}")
        print(f"PHYSICS CONFIGURATION APPLIED")
        print(f"{'='*60}")
        print(f"Model Selected: {model_selected}")
        print(f"Concentration Regime: {regime}")
        print(f"Composition: {doping_yb:.2f}% Yb, {doping_tm:.4f}% Tm")
        print(f"Annealing: {anneal_temp:.0f}°C")
        print(f"Host: {host} (U_L = {lattice_energy:.0f} kJ/mol) → {phonon_regime}")
        print(f"Phonon Energy: {phonon_energy_cm:.0f} cm⁻¹ (Manual Override)")
        print(f"Time Unit: {time_unit} (scale factor: {time_scale_factor:.0e})")
        print(f"W_ET Upper Bound: {w_et_upper:.1f} ms⁻¹")
        print(f"Cross-Relaxation: {'Active' if w_cr_active else 'Inactive'}")
        print(f"{'='*60}\n")
        
        # === UPDATE GLOBAL CONFIGURATION STATE ===
        # This is the "control gate" - locks settings for subsequent fits
        global current_physics_config
        current_physics_config.update({
            "configured": True,
            "time_scale": 1.0 / time_scale_factor,  # Convert TO ms (ns: 1/1e6, us: 1/1e3, ms: 1.0)
            "time_unit": time_unit,
            "model_type": model_selected,
            "w_et_upper": w_et_upper,
            "w_cr_active": w_cr_active,
            "doping_yb": doping_yb,
            "doping_tm": doping_tm,
            "anneal_temp": anneal_temp,
            "lattice_energy": lattice_energy,
            "phonon_energy_cm": phonon_energy_cm,  # Store manual override
            "host": host,
            "phonon_regime": phonon_regime,
            "integration_time": integration_time,
            "emission_bandwidth": emission_bandwidth,
            "steady_count_rate": steady_count_rate,
            "pulse_count_rate": pulse_count_rate,
            "laser_power": laser_power,
            "nd_filter_used": nd_filter_used,
            "pump_scale_factor": pump_scale_factor,
            "snr_factor": snr_factor,
            "spectral_purity": spectral_purity,
            "fit_window_scale": fit_window_scale,
            "nr_config": nr_config if nr_config else None  # Store non-radiative config
        })
        
        print(f"🔒 Global config locked | time_scale={current_physics_config['time_scale']:.2e}")
        print(f"💾 DEBUG: Stored phonon_energy_cm in global config: {current_physics_config['phonon_energy_cm']} cm⁻¹")
        
        json_response = jsonify({
            "success": True,
            "model_selected": model_selected,
            "regime": regime,
            "w_et_upper": w_et_upper,
            "w_cr_active": w_cr_active,
            "time_scale_factor": time_scale_factor,
            "phonon_regime": phonon_regime,
            "configuration": {
                "yb": doping_yb,
                "tm": doping_tm,
                "anneal_temp": anneal_temp,
                "host": host,
                "lattice_energy": lattice_energy,
                "phonon_energy_cm": phonon_energy_cm,  # Include in response
                "time_unit": time_unit
            }
        })
        
        print(f"✅ DEBUG: /api/configure_physics completed | Model: {model_selected} | W_CR: {'Active' if w_cr_active else 'Inactive'}\n")
        return json_response
        
    except Exception as e:
        print(f"❌ DEBUG: /api/configure_physics failed | Error: {str(e)}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400


@app.route("/lattice_energy", methods=["POST"])
def calculate_lattice_energy():
    """
    Calculate lattice energy for selected host composition
    
    Expected JSON payload:
    {
        "cation": "Y",
        "anion": "F",
        "n_cation": 1,
        "n_anion": 3
    }
    
    Returns:
    {
        "U_L": 2847.5,
        "formula": "YF3",
        "phonon_regime": "Low Phonon",
        "uc_efficiency": "Excellent"
    }
    """
    print(f"\n⚖️ DEBUG: /lattice_energy endpoint called")
    try:
        payload = request.get_json(silent=True) or {}
        cation = str(payload.get("cation", "Y"))
        anion = str(payload.get("anion", "F"))
        n_cation = int(payload.get("n_cation", 1))
        n_anion = int(payload.get("n_anion", 3))
        
        result = lattice_calc.compute_lattice_energy(cation, anion, n_cation, n_anion)
        
        if result.get("success", False):
            print(f"✅ DEBUG: Lattice energy calculated | Formula: {result.get('formula', 'N/A')} | U_L: {result.get('U_L', 0):.0f} kJ/mol\n")
            return jsonify(result)
        else:
            print(f"⚠️ DEBUG: Lattice energy calculation returned failure\n")
            return jsonify(result), 400
            
    except Exception as e:
        print(f"❌ DEBUG: /lattice_energy failed | Error: {str(e)}")
        traceback.print_exc()
        return jsonify({"error": str(e), "success": False}), 500


@app.route("/api/batch_fit", methods=["POST"])
def batch_fit():
    """
    Batch process multiple lifetime decay files
    
    Expected JSON payload:
    {
        "path": "/path/to/folder",
        "emission": "477",
        "host": "YF3"
    }
    
    File naming convention: YbXX_TmYY_ZZZZC.csv
    Example: Yb10_Tm0.5_500C.csv
    """
    print(f"\n📦 DEBUG: /api/batch_fit called")
    try:
        payload = request.get_json(silent=True) or {}
        folder_path = payload.get("path", "")
        emission = payload.get("emission", "477")
        host = payload.get("host", "YF3")
        
        print(f"📂 DEBUG: Batch processing folder: {folder_path} | Emission: {emission} nm")
        
        if not os.path.exists(folder_path):
            return jsonify({"success": False, "error": f"Folder not found: {folder_path}"}), 400
        
        # Find all CSV files
        files = [f for f in os.listdir(folder_path) if f.endswith('.csv')]
        
        if not files:
            return jsonify({"success": False, "error": "No CSV files found in folder"}), 400
        
        print(f"📋 Found {len(files)} CSV files: {', '.join(files[:5])}{'...' if len(files) > 5 else ''}")
        
        results_list = []
        # State mapping: [0:Yb₀, 1:Yb*, 2:³H₆, 3:³F₄, 4:³H₅, 5:³H₄, 6:³F₂/₃, 7:¹G₄, 8:¹D₂]
        emission_map = {"477": 7, "775": 5, "362": 8}  # 775nm = ³H₄ at index 5 (N_T3)
        emission_state = emission_map.get(emission, 7)
        print(f"📡 Batch mode: Emission {emission} nm → State {emission_state}")
        
        for i, filename in enumerate(files):
            try:
                # Parse metadata from filename (e.g., Yb10_Tm0.5_500C.csv)
                parts = filename.replace('.csv', '').split('_')
                yb = float(parts[0].replace('Yb', '')) if len(parts) > 0 else 10.0
                tm = float(parts[1].replace('Tm', '')) if len(parts) > 1 else 0.1
                temp = float(parts[2].replace('C', '')) if len(parts) > 2 else 500.0
                
                # Load data
                df = pd.read_csv(os.path.join(folder_path, filename))
                time = df.iloc[:, 0].values
                intensity = df.iloc[:, 1].values
                
                # Run fit with adaptive physics
                fit_data = model.fit_multilevel_ode(
                    time, intensity,
                    doping_yb=yb,
                    doping_tm=tm,
                    emission_state=emission_state,
                    host=host,
                    anneal_temp=temp,
                    pulse_width_us=400.0,
                    constrained=True
                )
                
                # Collect results
                results_list.append({
                    "File": filename,
                    "Yb_%": yb,
                    "Tm_%": tm,
                    "Temp_C": temp,
                    "R2": fit_data['r2'],
                    "Tau_Yb_ms": fit_data.get('tau_yb_ms', 1.0),
                    "Tau_Eff_ms": fit_data.get('tau_eff_ms', 1.0),
                    "W_ET1": fit_data['params']['W_ET1'],
                    "W_ET2": fit_data['params']['W_ET2'],
                    "W_ET3": fit_data['params']['W_ET3'],
                    "W_CR": fit_data['params'].get('W_CR', 0.0),
                    "A_Y": fit_data['params']['A_Y']
                })
                
                print(f"Processed {i+1}/{len(files)}: {filename} (R²={fit_data['r2']:.4f})")
                
            except Exception as e:
                print(f"Failed to process {filename}: {str(e)}")
                traceback.print_exc()
                results_list.append({
                    "File": filename,
                    "Yb_%": yb if 'yb' in locals() else 0,
                    "Tm_%": tm if 'tm' in locals() else 0,
                    "Temp_C": temp if 'temp' in locals() else 0,
                    "R2": 0.0,
                    "Tau_Yb_ms": 0.0,
                    "Tau_Eff_ms": 0.0,
                    "W_ET1": 0.0,
                    "W_ET2": 0.0,
                    "W_ET3": 0.0,
                    "W_CR": 0.0,
                    "A_Y": 0.0,
                    "Error": str(e)
                })
                continue
        
        # Save summary CSV
        summary_df = pd.DataFrame(results_list)
        summary_path = os.path.join(folder_path, "batch_summary_report.csv")
        summary_df.to_csv(summary_path, index=False)
        
        successful_fits = sum(1 for r in results_list if r.get('R2', 0) > 0.5)
        print(f"✅ DEBUG: Batch processing completed | Total: {len(files)} | Successful (R²>0.5): {successful_fits} | Summary saved to: {summary_path}\n")
        
        return jsonify({
            "success": True,
            "message": f"Processed {len(files)} files.",
            "summary_path": summary_path,
            "summary": results_list,
            "files_processed": files,
            "successful_fits": successful_fits
        })
        
    except Exception as e:
        print(f"❌ DEBUG: /api/batch_fit failed | Error: {str(e)}")
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/generate_plot", methods=["POST"])
def generate_plot():
    """
    Generate Energy Transfer Efficiency vs Tm Concentration plot
    
    Expected JSON payload:
    {
        "path": "/path/to/folder"
    }
    
    Requires batch_summary_report.csv from batch_fit endpoint
    """
    print(f"\n📊 DEBUG: /api/generate_plot called")
    try:
        payload = request.get_json(silent=True) or {}
        folder_path = payload.get("path", "")
        summary_file_path = os.path.join(folder_path, "batch_summary_report.csv")
        
        if not os.path.exists(summary_file_path):
            return jsonify({
                "success": False,
                "error": "Batch summary report not found. Run batch fit first."
            }), 400
        
        df = pd.read_csv(summary_file_path)
        
        # Calculate Energy Transfer Efficiency (η_ET)
        # η_ET = 1 - (τ_with_acceptor / τ_without_acceptor)
        # Reference: Yb-only samples (Tm=0)
        yb_ref_df = df[df['Tm_%'] == 0.0]
        
        if yb_ref_df.empty:
            return jsonify({
                "success": False,
                "error": "No Yb-only (Tm=0) reference sample found for η_ET calculation."
            }), 400
        
        # Add η_ET column
        df['eta_ET'] = np.nan
        
        for index, row in df.iterrows():
            current_yb = row['Yb_%']
            current_temp = row['Temp_C']
            
            # Get reference lifetime for current Yb concentration and temperature
            ref_tau_row = yb_ref_df[
                (yb_ref_df['Yb_%'] == current_yb) &
                (yb_ref_df['Temp_C'] == current_temp)
            ]
            
            if not ref_tau_row.empty:
                tau_without_acceptor = ref_tau_row['Tau_Yb_ms'].iloc[0]
                tau_with_acceptor = row['Tau_Yb_ms']
                
                if tau_without_acceptor > 0:
                    eta_et = 1 - (tau_with_acceptor / tau_without_acceptor)
                    df.at[index, 'eta_ET'] = np.clip(eta_et, 0, 1)
                else:
                    df.at[index, 'eta_ET'] = 0.0
            else:
                df.at[index, 'eta_ET'] = 0.0
        
        # Generate plot
        unique_yb_concs = sorted(df['Yb_%'].unique())
        
        plt.figure(figsize=(10, 6))
        for yb_conc in unique_yb_concs:
            subset = df[df['Yb_%'] == yb_conc].sort_values(by='Tm_%')
            if not subset.empty and subset['Tm_%'].max() > 0:
                plot_data = subset[subset['Tm_%'] > 0]  # Exclude Tm=0 reference
                if not plot_data.empty:
                    plt.plot(
                        plot_data['Tm_%'],
                        plot_data['eta_ET'] * 100,
                        marker='o',
                        linestyle='-',
                        linewidth=2,
                        markersize=8,
                        label=f'{yb_conc}% Yb'
                    )
        
        plt.title('Energy Transfer Efficiency vs. Tm Concentration', fontsize=14, fontweight='bold')
        plt.xlabel('Tm Concentration (mol%)', fontsize=12)
        plt.ylabel('Energy Transfer Efficiency (%)', fontsize=12)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.legend(title='Yb Concentration', fontsize=10)
        plt.tight_layout()
        
        # Save plot to BytesIO
        img = io.BytesIO()
        plt.savefig(img, format='png', dpi=150)
        img.seek(0)
        plot_url = base64.b64encode(img.getvalue()).decode()
        plt.close()
        
        print(f"✅ DEBUG: Plot generated successfully | Data points plotted: {len(df)} | Image size: {len(plot_url)} chars\n")
        return jsonify({"success": True, "plot_image": plot_url})
        
    except Exception as e:
        print(f"❌ DEBUG: /api/generate_plot failed | Error: {str(e)}")
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == "__main__":
    print("\n" + "="*60)
    print("TM LIFETIME ANALYZER - FLASK SERVER")
    print("="*60)
    print("Server starting on http://localhost:5050")
    print("Press Ctrl+C to stop")
    print("="*60 + "\n")
    app.run(host="0.0.0.0", port=5050, debug=True)
