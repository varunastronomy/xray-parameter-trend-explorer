#!/usr/bin/env python3
"""Interactive parameter plotter with automated trend grouping."""

import glob
import math
import re
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import pearsonr

try:
    import readline
except ImportError:
    readline = None

DEFAULT_CSV = str(Path(__file__).with_name("Final.csv"))
FIGURES_DIR = "Figures"

LABELS = {
    "mjd": ("MJD", "MJD"),
    "nh": (r"$N_{\rm H}\ (10^{22}\ \mathrm{cm^{-2}})$", "NH"),
    "edgee": (r"$E_{\rm edge}\ (\mathrm{keV})$", "Eedge"),
    "maxtau": (r"$\tau_{\rm max}$", "Tau"),
    "kt": (r"$kT_{\rm BB}\ (\mathrm{keV})$", "kTBB"),
    "bbodyradnorm": (r"$N_{\rm BB}$", "NBB"),
    "normbbodyrad": (r"$N_{\rm BB}$", "NBB"),
    "tin": (r"$kT_{\rm in}\ (\mathrm{keV})$", "kTin"),
    "diskbbnorm": (r"$N_{\rm diskbb}$", "Ndisk"),
    "normdiskbb": (r"$N_{\rm diskbb}$", "Ndisk"),
    "bbodyradfluxe10": (r"$F_{\rm BB}\ (10^{-10}\ \mathrm{erg\,cm^{-2}\,s^{-1}})$", "FBB"),
    "diskbbfluxe10": (r"$F_{\rm disc}\ (10^{-10}\ \mathrm{erg\,cm^{-2}\,s^{-1}})$", "Fdisc"),
    "totalfluxe10": (r"$F_{\rm total}\ (10^{-10}\ \mathrm{erg\,cm^{-2}\,s^{-1}})$", "Ftotal"),
    "bolometricfluxe10": (r"$F_{\rm bol}\ (10^{-10}\ \mathrm{erg\,cm^{-2}\,s^{-1}})$", "Fbol"),
    "bbodyradfluxe10overtotalfluxe10": (r"$F_{\rm BB}/F_{\rm total}$", "FBBfrac"),
    "diskbbfluxe10overtotalfluxe10": (r"$F_{\rm disc}/F_{\rm total}$", "Fdiscfrac"),
    "luminosityergs": (r"$L_{\rm bol}\ (\mathrm{erg\,s^{-1}})$", "Lbol"),
    "mdotgs": (r"$\dot{M}\ (\mathrm{g\,s^{-1}})$", "Mdot_gs"),
    "mdotmsunyr": (r"$\dot{M}\ (M_{\odot}\,\mathrm{yr^{-1}})$", "Mdot_Msunyr"),
    "mdotlocalgcm2s": (r"$\dot{m}\ (\mathrm{g\,cm^{-2}\,s^{-1}})$", "mdot_local"),
    "loverledd": (r"$L_{\rm bol}/L_{\rm Edd}$", "L_LEdd"),
    "mdotovermdotedd": (r"$\dot{M}/\dot{M}_{\rm Edd}$", "Mdot_MdotEdd"),
}

plt.rcParams.update({
    "font.family": "Times New Roman",
    "font.size": 20,
    "axes.labelsize": 20,
    "xtick.labelsize": 20,
    "ytick.labelsize": 20,
    "mathtext.fontset": "stix",
    "axes.linewidth": 1.3,
})

def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())

def axis_label(name):
    return LABELS.get(key(name), (name.replace("_", " "), ""))[0]

def short_name(name):
    known = LABELS.get(key(name))
    if known:
        return known[1]
    return re.sub(r"[^A-Za-z0-9]+", "", name) or "parameter"

def path_completer(text, state):
    matches = sorted(glob.glob(str(Path(text).expanduser()) + "*"))
    matches = [match + ("/" if Path(match).is_dir() else "") for match in matches]
    return matches[state] if state < len(matches) else None

def option_completer(options):
    def complete(text, state):
        matches = [item for item in options if item.lower().startswith(text.lower())]
        return matches[state] if state < len(matches) else None
    return complete

def ask(message, default="", options=None, paths=False):
    if readline:
        readline.parse_and_bind("tab: complete")
        readline.set_completer_delims(" \t\n,;")
        readline.set_completer(path_completer if paths else option_completer(options or []))
    shown = f"{message} [{default}]: " if default else f"{message}: "
    try:
        answer = input(shown).strip()
    finally:
        if readline:
            readline.set_completer(None)
    return answer or default

def yes_no(message):
    return ask(message, "y").lower() in {"y", "yes"}

def read_table(path):
    data = pd.read_csv(path, sep=None, engine="python")
    data = data.rename(columns={data.columns[0]: "parameter"})
    data["parameter"] = data["parameter"].astype(str).str.strip()
    return data[data["parameter"] != ""].set_index("parameter")

def parse_cell(cell):
    if pd.isna(cell):
        return math.nan, math.nan, math.nan

    text = str(cell).strip()
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1]
    text = text.replace("\u2212", "-")
    parts = [part.strip().strip("'\"") for part in text.split(",")]

    try:
        value = float(parts[0])
    except (ValueError, IndexError):
        return math.nan, math.nan, math.nan

    errors = []
    for index in (1, 2):
        try:
            errors.append(abs(float(parts[index])))
        except (ValueError, IndexError):
            errors.append(math.nan)
    return value, errors[0], errors[1]

def row_values(data, parameter):
    return [parse_cell(data.loc[parameter, obsid]) for obsid in data.columns]

def resolve(choice, parameters):
    if choice.isdigit() and 1 <= int(choice) <= len(parameters):
        return parameters[int(choice) - 1]
    exact = {name.lower(): name for name in parameters}
    if choice.lower() in exact:
        return exact[choice.lower()]
    matches = [name for name in parameters if choice.lower() in name.lower()]
    if len(matches) == 1:
        return matches[0]
    raise ValueError(f"Parameter not found or not unique: {choice}")

def selected_parameters(text, parameters):
    choices = [item.strip() for item in re.split(r"[,;]", text) if item.strip()]
    return [resolve(choice, parameters) for choice in choices]

def command(text):
    text = re.sub(r"[\s_-]+", " ", text.lower().strip())
    if text in {"all", "all values", "all possible values"}:
        return "all"
    if text in {"all combinations", "all possible combinations", "all pairs"}:
        return "pairs"
    return ""

def error_array(lower, upper):
    if not any(math.isfinite(value) for value in lower + upper):
        return None
    return [
        [value if math.isfinite(value) else 0.0 for value in lower],
        [value if math.isfinite(value) else 0.0 for value in upper],
    ]

def available_path(folder, stem):
    path = folder / f"{stem}.png"
    number = 2
    while path.exists():
        path = folder / f"{stem}_{number}.png"
        number += 1
    return path

def make_plot(data, x_name, y_name, folder):
    x_rows = row_values(data, x_name)
    y_rows = row_values(data, y_name)
    rows = [
        (x, xlo, xhi, y, ylo, yhi)
        for (x, xlo, xhi), (y, ylo, yhi) in zip(x_rows, y_rows)
        if math.isfinite(x) and math.isfinite(y)
    ]
    if not rows:
        raise ValueError(f"No finite values for {y_name} versus {x_name}")

    x, xlo, xhi, y, ylo, yhi = map(list, zip(*rows))
    fig, ax = plt.subplots(figsize=(9, 6), constrained_layout=True)
    ax.errorbar(
        x, y,
        xerr=error_array(xlo, xhi), yerr=error_array(ylo, yhi),
        fmt=".", color="black", ecolor="black", elinewidth=1.0, capsize=3, markersize=9
    )
    ax.set_xlabel(axis_label(x_name), fontsize=20)
    ax.set_ylabel(axis_label(y_name), fontsize=20)
    ax.minorticks_on()
    ax.tick_params(axis="both", which="both", direction="in", top=True, right=True, labelsize=20)

    folder.mkdir(parents=True, exist_ok=True)
    output = available_path(folder, f"{short_name(y_name)}_vs_{short_name(x_name)}")
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output

def make_common_x_plot(data, x_name, y_names, folder):
    x_rows = row_values(data, x_name)
    panels = []

    for y_name in y_names:
        y_rows = row_values(data, y_name)
        rows = [
            (x, xlo, xhi, y, ylo, yhi)
            for (x, xlo, xhi), (y, ylo, yhi) in zip(x_rows, y_rows)
            if math.isfinite(x) and math.isfinite(y)
        ]
        if rows:
            panels.append((y_name, rows))

    if not panels:
        raise ValueError(f"No finite values for any parameter versus {x_name}")

    height = max(3.0 * len(panels), 6.0)
    fig, axes = plt.subplots(
        len(panels),
        1,
        figsize=(11, height),
        sharex=True,
        constrained_layout=True,
    )
    if len(panels) == 1:
        axes = [axes]

    for ax, (y_name, rows) in zip(axes, panels):
        x, xlo, xhi, y, ylo, yhi = map(list, zip(*rows))
        ax.errorbar(
            x, y,
            xerr=error_array(xlo, xhi), yerr=error_array(ylo, yhi),
            fmt=".", color="black", ecolor="black", elinewidth=1.0, capsize=3, markersize=7
        )
        ax.set_ylabel(axis_label(y_name), fontsize=16)
        ax.minorticks_on()
        ax.tick_params(axis="both", which="both", direction="in", top=True, right=True, labelsize=14)

    axes[-1].set_xlabel(axis_label(x_name), fontsize=18)

    folder.mkdir(parents=True, exist_ok=True)
    output = available_path(folder, f"all_parameters_vs_{short_name(x_name)}")
    fig.savefig(output, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return output, [name for name, _ in panels]

def calculate_trend(data, x_name, y_name):
    """Calculates Pearson correlation to determine trend."""
    x_rows = row_values(data, x_name)
    y_rows = row_values(data, y_name)
    points = [
        (x[0], y[0])
        for x, y in zip(x_rows, y_rows)
        if math.isfinite(x[0]) and math.isfinite(y[0])
    ]

    if len(points) < 2:
        return "flat", 0.0, 1.0, len(points)

    x = np.asarray([point[0] for point in points], dtype=float)
    y = np.asarray([point[1] for point in points], dtype=float)

    # Handle perfectly constant arrays to prevent Pearson warnings
    if np.std(x) == 0 or np.std(y) == 0:
        return "flat", 0.0, 1.0, len(points)

    result = pearsonr(x, y)
    r_value = float(result.statistic)
    p_value = float(result.pvalue)

    if r_value >= 0.30 and p_value < 0.05:
        trend = "increase"
    elif r_value <= -0.30 and p_value < 0.05:
        trend = "decrease"
    else:
        trend = "flat"

    return trend, r_value, p_value, len(points)

def print_parameters(parameters):
    print("\nAvailable parameters:")
    for number, name in enumerate(parameters, 1):
        print(f"{number:2d}. {name}")

def main():
    csv_path = Path(ask("CSV file", DEFAULT_CSV, paths=True)).expanduser().resolve()
    data = read_table(csv_path)
    parameters = list(data.index)
    options = parameters + [str(number) for number in range(1, len(parameters) + 1)]
    base_folder = csv_path.parent / FIGURES_DIR

    while True:
        print_parameters(parameters)

        common_x = yes_no("Plot all parameters with respect to one common X-axis in a single figure?")

        if common_x:
            x_text = ask(
                "X parameter name/number",
                "MJD" if "MJD" in parameters else parameters[0],
                options,
            )
            x_name = resolve(x_text, parameters)
            y_names = [y for y in parameters if y != x_name]
            try:
                plot_path, plotted = make_common_x_plot(data, x_name, y_names, base_folder)
                print(f"Saved combined plot: {plot_path}")
                print(f"Plotted {len(plotted)} parameters against {x_name}.")
            except ValueError as error:
                print(error)
            if not yes_no("Make another plot?"):
                break
            continue
        else:
            x_text = ask(
                "X parameter name/number, or 'all combinations'",
                "MJD" if "MJD" in parameters else parameters[0],
                options + ["all combinations"],
            )
            if command(x_text) == "pairs":
                jobs = [(x, y) for x in parameters for y in parameters if x != y]
            else:
                x_name = resolve(x_text, parameters)
                y_text = ask("Y parameter name/number, comma list, or 'all'", options=options + ["all"])
                if command(y_text) == "all":
                    jobs = [(x_name, y) for y in parameters if y != x_name]
                else:
                    jobs = [(x_name, y) for y in selected_parameters(y_text, parameters) if y != x_name]

        # Determine the name for the X-axis in the summary based on jobs list
        # (Using the first job's X parameter as the primary name if applicable)
        primary_x_name = jobs[0][0] if jobs else "Unknown"

        group_trends = yes_no(f"Group outputs by trend (increase/decrease/flat) relative to the X-axis?")

        rows = []
        if group_trends:
            output_folder = csv_path.parent / f"{short_name(primary_x_name)}_xaxis_trend_groups"
        else:
            output_folder = base_folder

        for x_n, y_n in jobs:
            try:
                if group_trends:
                    trend, r_value, p_value, n_points = calculate_trend(data, x_n, y_n)
                    dest_folder = output_folder / trend
                    plot_path = make_plot(data, x_n, y_n, dest_folder)

                    rows.append({
                        "x_parameter": x_n,
                        "y_parameter": y_n,
                        "n_points": n_points,
                        "pearson_r": r_value,
                        "pearson_p": p_value,
                        "trend": trend,
                        "image_path": str(plot_path.relative_to(csv_path.parent)),
                    })
                    print(f"Saved [{trend}]: {plot_path}")
                else:
                    plot_path = make_plot(data, x_n, y_n, base_folder)
                    print(f"Saved: {plot_path}")
            except ValueError as error:
                print(error)

        # Output the classification summary if grouping was used
        if group_trends and rows:
            table = pd.DataFrame(rows).sort_values(["trend", "pearson_r"])
            table.to_csv(output_folder / f"{short_name(primary_x_name)}_trend_classification.csv", index=False)
            counts = table["trend"].value_counts()
            summary = (
                f"\n{short_name(primary_x_name)} x-axis plots: {len(table)}\n"
                f"Increase: {int(counts.get('increase', 0))}\n"
                f"Decrease: {int(counts.get('decrease', 0))}\n"
                f"Flat or unclear: {int(counts.get('flat', 0))}\n"
                "Rule: increase for r >= 0.30 and p < 0.05; decrease for r <= -0.30 and p < 0.05; flat otherwise.\n"
            )
            (output_folder / f"{short_name(primary_x_name)}_classification_summary.txt").write_text(summary)
            print(summary)

        if not yes_no("Make another plot?"):
            break

if __name__ == "__main__":
    main()
