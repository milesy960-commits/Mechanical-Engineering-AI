"""Human-readable Markdown reports for transmission-chain calculations."""
from .powertrain import TransmissionChainResult


def render_transmission_report(
    result: TransmissionChainResult,
    title: str = "Transmission Calculation Report",
) -> str:
    """Render shaft states and per-stage losses; does not claim design approval."""
    lines = [
        f"# {title}",
        "",
        "> Preliminary calculation output. Verify inputs, efficiency sources and applicable design standards before engineering use.",
        "",
        "## Overall results",
        "",
        f"- Total transmission ratio: {result.total_ratio:.6g}",
        f"- Total efficiency: {result.total_efficiency:.6g}",
        f"- Input power: {result.initial_state.power_kw:.6g} kW",
        f"- Output power: {result.shaft_states[-1].power_kw:.6g} kW",
        f"- Total power loss: {result.total_power_loss_kw:.6g} kW",
        "",
        "## Shaft states",
        "",
        "| Shaft | Power (kW) | Speed (r/min) | Torque (N·m) |",
        "|---|---:|---:|---:|",
    ]
    for index, state in enumerate(result.shaft_states):
        label = "Input" if index == 0 else f"After stage {index}"
        lines.append(
            f"| {label} | {state.power_kw:.6g} | {state.speed_rpm:.6g} | {state.torque_nm:.6g} |"
        )
    lines.extend([
        "",
        "## Stage loss breakdown",
        "",
        "| Stage | Ratio | Efficiency | Input power (kW) | Output power (kW) | Power loss (kW) |",
        "|---:|---:|---:|---:|---:|---:|",
    ])
    for index, stage in enumerate(result.stage_results, start=1):
        lines.append(
            f"| {index} | {stage.ratio:.6g} | {stage.efficiency:.6g} | "
            f"{stage.input_state.power_kw:.6g} | {stage.output_state.power_kw:.6g} | "
            f"{stage.power_loss_kw:.6g} |"
        )
    lines.extend([
        "",
        "## Assumptions and review items",
        "",
        "- Stage efficiencies are applied once per stage.",
        "- Input ratio is defined as input speed divided by output speed.",
        "- Confirm each efficiency value against the actual transmission type, duty and lubrication.",
        "- Confirm that bearing and coupling losses are neither omitted nor counted twice.",
        "- This report is not a strength, fatigue, thermal or safety verification.",
        "",
    ])
    return "\n".join(lines)
