"""
╔══════════════════════════════════════════════════════════════════════════════╗
║       BEAM INDUSTRY SUITE  v7.0  —  COMPLETE UI OVERHAUL EDITION            ║
║──────────────────────────────────────────────────────────────────────────────║
║  Single-file combining Login/SQLite, Hardened PDFReporter, and all 30+      ║
║  advanced feature modules:                                                   ║
║   1.  Universal Solver  (Macaulay — Point / UDL / UVL + Superposition)      ║
║   2.  Multi-Load Case   (Superposition of unlimited loads)                  ║
║   3.  Continuous Beam   (Three-Moment / flexibility matrix, 3+ supports)     ║
║   4.  Material & Section Library  (SQLite-backed, auto-fetch E & f_y)       ║
║   5.  Design Check      (sigma=My/I vs f_y/FoS — SAFE / FAIL badge)        ║
║   6.  Optimization Engine  (section h_opt + alternative material list)       ║
║   7.  Cost Estimation   (volume x density x price/kg + wastage factor)      ║
║   8.  Professional PDF Report  (FPDF2, Unicode-safe via clean_text)         ║
║   9.  CAD Export (.DXF)  (ezdxf, layered beam geometry + loads)             ║
║  10.  Interactive Live Dashboard  (embedded Matplotlib SFD/BMD/deflection)  ║
║  11.  Dynamic Unit Converter  (Metric mm/kN <-> SI m/N <-> Imperial)       ║
║  12.  IS-Code Section Library  (IS 808 — ISMB/ISLB/ISLC/ISMC/ISWB/ISA     ║
║        searchable dropdown; auto-fills I, A, d fields)                      ║
║  13.  Multi-Physics Solver  (Thermal Stress, Euler Buckling, Nat. Freq.)    ║
║  14.  Safety Validation Badge  (SAFE/FAIL with colour, util %)              ║
║  15.  Bill of Materials & Costing  (Volume x Density x Price/kg)            ║
║  16.  3D Interactive Visualization  (Plotly 3D elastic curve window)        ║
║  17.  Animated Deflection Curve  (Matplotlib FuncAnimation in Dashboard)    ║
║  18.  CAD DXF Export  (layered: profile + supports + deflection curve)      ║
║  19.  Integrated Unit Converter  (Metric/SI/Imperial sidebar utility)       ║
║  20.  Material Library Expansion  (High-Speed Steel, Cartridge Brass +      ║
║        alpha thermal expansion for all materials)                           ║
║  21.  Advanced IS-Code Optimization  (FAIL -> suggest deeper IS section)    ║
║  22.  Color-Coded Stress Map  (Jet/Viridis colorscale on 3D beam surface)   ║
║  23.  Dynamic Color Bar Legend  (stress in MPa beside the 3D plot)          ║
║  24.  Hover Tooltips  (Stress, Deflection, x-coord on mouse-over)           ║
║  25.  FoS Heatmap Toggle  (flashing red for FoS < 1.5 threshold)            ║
║  26.  AI IS-Code Optimizer  (lightest+cheapest section, carbon footprint)    ║
║  27.  Dynamic Loading  (multiple Point Loads & External Moments at any x)   ║
║  28.  Inclined Supports  (angle input -> Rx, Ry components in Supports)      ║
║  29.  Project Comparison  (History tab: select 2 designs, popup table)      ║
║                                                                              ║
║  -- v7.0 FINAL UPGRADES --                                                   ║
║  30.  Premium Login UI  (gradient bg, logo.png, rounded inputs, hover FX)   ║
║  31.  AI Section Optimizer v2  (FoS >= 1.5 filter, carbon footprint badge)  ║
║  32.  Dynamic Multi-Load  (staged list with individual X / remove buttons)  ║
║  33.  Project Comparison v2  (enhanced popup with colored winner badges)     ║
║  34.  Plotly ColorBar Fix  (all colorbars use title dict format — no crash)  ║
║                                                                              ║
║  Safety / Compatibility:                                                     ║
║   • get_resource_path()  — PyInstaller EXE asset compatibility              ║
║   • clean_text() + _SYMBOL_MAP — Unicode / emoji crash prevention           ║
║   • Logo-safe PDF header — blue banner fallback if logo.png is missing      ║
║   • Full OOP structure; no global mutable state                             ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

# ── Standard library ─────────────────────────────────────────────────────────
import os
import sys
import io
import math
import datetime
import tempfile
import threading
import sqlite3

# ── Numeric / plotting ────────────────────────────────────────────────────────
import numpy as np
import matplotlib
matplotlib.use("Agg")                       # non-interactive backend for embedding
import matplotlib.pyplot as plt
import matplotlib.animation as mpl_animation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import plotly.graph_objects as go

# ── GUI ───────────────────────────────────────────────────────────────────────
import customtkinter as ctk
from tkinter import messagebox

# ── PDF generation ────────────────────────────────────────────────────────────
from fpdf import FPDF

# ── CAD export ────────────────────────────────────────────────────────────────
import ezdxf
from ezdxf.enums import TextEntityAlignment   # noqa: F401 (available for future use)

# ── Theme ─────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ═════════════════════════════════════════════════════════════════════════════
#  UTILITY — PyInstaller-safe asset paths
# ═════════════════════════════════════════════════════════════════════════════

def get_resource_path(relative_path: str) -> str:
    """
    Return absolute path to a bundled resource.
    Works for both:
      • Development run   (sys._MEIPASS not set)
      • PyInstaller EXE   (sys._MEIPASS is the temp extraction folder)
    """
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)


# ═════════════════════════════════════════════════════════════════════════════
#  UNICODE-SAFE TEXT HELPERS  (hardened from pdf_reporter_fixed.py)
# ═════════════════════════════════════════════════════════════════════════════

# Explicit symbol → ASCII replacement table
_SYMBOL_MAP: dict[str, str] = {
    "✔": "YES",       "✓": "YES",
    "✘": "NO",        "✗": "NO",
    "⚙": "[cfg]",     "⚙️": "[cfg]",
    "💡": "[tip]",
    "⚠": "[!]",       "⚠️": "[!]",
    "→": "->",        "←": "<-",
    "↑": "^",         "↓": "v",
    "·": ".",                          # middle dot (kN·m)
    "\u00b2": "2",                     # superscript 2
    "\u00b3": "3",                     # superscript 3
    "\u00b4": "'",
    "\u2074": "4",                     # superscript 4
    "\u207f": "n",
    "\u2082": "2",                     # subscript 2
    "\u2081": "1",
    "\u00d7": "x",                     # multiplication sign
    "\u00f7": "/",
    "\u2248": "~",
    "\u2260": "!=",
    "\u2264": "<=",
    "\u2265": ">=",
    "\u03c3": "sigma",                 # Greek lowercase sigma
    "\u03b4": "delta",                 # Greek lowercase delta
    "\u03b1": "alpha",
    "\u03b2": "beta",
    "\u03b3": "gamma",
    # Subscript / superscript digits
    "\u2070": "0", "\u00b9": "1",
    "\u2075": "5", "\u2076": "6", "\u2077": "7",
    "\u2078": "8", "\u2079": "9",
    "\u207b": "-",                     # superscript minus
    # En / em dashes
    "\u2013": "-",
    "\u2014": "--",
    # Ellipsis
    "\u2026": "...",
    # Registered / copyright / TM
    "\u00ae": "(R)",
    "\u00a9": "(C)",
    "\u2122": "(TM)",
}


def clean_text(text) -> str:
    """
    Return a Latin-1-safe string suitable for FPDF's built-in fonts.

    Steps
    ─────
    1. Coerce input to str.
    2. Apply explicit symbol-replacement table (_SYMBOL_MAP).
    3. Replace any remaining non-Latin-1 character with '?'.
    """
    if text is None:
        return ""
    text = str(text)
    for symbol, replacement in _SYMBOL_MAP.items():
        text = text.replace(symbol, replacement)
    # Final pass: drop anything outside Latin-1 (0x00–0xFF)
    return text.encode("latin-1", errors="replace").decode("latin-1")


# ═════════════════════════════════════════════════════════════════════════════
#  IS-CODE SECTION LIBRARY  (v4.5 Feature A — Indian Standard Sections)
# ═════════════════════════════════════════════════════════════════════════════
#
#  Each entry:  "SECTION_NAME": (I_cm4, A_cm2, d_mm)
#    I   — Second moment of area  (cm^4)
#    A   — Cross-sectional area   (cm^2)
#    d   — Overall depth          (mm)
#
#  Sources: IS 808:1989 (ISMB / ISLC / ISMC / ISMB-HW / ISLB / ISA)
# ─────────────────────────────────────────────────────────────────────────────

IS_SECTIONS: dict[str, tuple] = {
    # ── ISMB (Indian Standard Medium Weight Beams) ───────────────────────────
    "ISMB 100":  (  257.5,  14.60,  100),
    "ISMB 125":  (  449.8,  16.60,  125),
    "ISMB 150":  (  726.4,  19.00,  150),
    "ISMB 175":  ( 1262.4,  24.62,  175),
    "ISMB 200":  ( 2234.6,  32.33,  200),
    "ISMB 225":  ( 3441.8,  38.67,  225),
    "ISMB 250":  ( 5131.6,  47.55,  250),
    "ISMB 300":  ( 8603.6,  58.25,  300),
    "ISMB 350":  (13158.3,  66.71,  350),
    "ISMB 400":  (20458.4,  78.46,  400),
    "ISMB 450":  (30390.8,  89.46,  450),
    "ISMB 500":  (45218.3, 110.74,  500),
    "ISMB 550":  (64893.6, 132.11,  550),
    "ISMB 600":  (91813.0, 156.21,  600),
    # ── ISLB (Indian Standard Light Beams) ───────────────────────────────────
    "ISLB 100":  (  168.9,  11.74,  100),
    "ISLB 125":  (  380.1,  15.12,  125),
    "ISLB 150":  (  688.2,  18.08,  150),
    "ISLB 175":  ( 1096.2,  23.03,  175),
    "ISLB 200":  ( 1696.6,  27.27,  200),
    "ISLB 225":  ( 2800.9,  33.54,  225),
    "ISLB 250":  ( 3717.8,  36.66,  250),
    "ISLB 300":  ( 7332.9,  58.60,  300),
    "ISLB 350":  (12011.2,  71.22,  350),
    "ISLB 400":  (18576.8,  84.97,  400),
    "ISLB 450":  (27536.6,  99.47,  450),
    "ISLB 500":  (38548.8, 116.31,  500),
    "ISLB 550":  (55688.8, 136.16,  550),
    "ISLB 600":  (75753.0, 156.89,  600),
    # ── ISLC (Indian Standard Light Channels) ────────────────────────────────
    "ISLC 75":   (   43.2,   6.84,   75),
    "ISLC 100":  (  113.4,   9.41,  100),
    "ISLC 125":  (  268.9,  13.67,  125),
    "ISLC 150":  (  447.8,  16.40,  150),
    "ISLC 175":  (  720.3,  19.33,  175),
    "ISLC 200":  ( 1153.4,  23.56,  200),
    "ISLC 225":  ( 1693.9,  27.44,  225),
    "ISLC 250":  ( 2565.1,  33.79,  250),
    "ISLC 300":  ( 4564.6,  42.11,  300),
    "ISLC 350":  ( 7218.9,  54.32,  350),
    "ISLC 400":  (11115.0,  63.84,  400),
    # ── ISMC (Indian Standard Medium Weight Channels) ─────────────────────────
    "ISMC 75":   (   43.4,   8.67,   75),
    "ISMC 100":  (  154.4,  11.70,  100),
    "ISMC 125":  (  344.3,  16.19,  125),
    "ISMC 150":  (  779.7,  20.88,  150),
    "ISMC 175":  ( 1226.5,  24.38,  175),
    "ISMC 200":  ( 1819.3,  28.21,  200),
    "ISMC 225":  ( 2694.9,  34.47,  225),
    "ISMC 250":  ( 3871.5,  40.48,  250),
    "ISMC 300":  ( 6048.0,  49.50,  300),
    "ISMC 350":  (10008.2,  64.66,  350),
    "ISMC 400":  (15082.8,  77.85,  400),
    # ── ISWB (Indian Standard Wide Flange Beams) ─────────────────────────────
    "ISWB 150":  (  787.2,  27.43,  150),
    "ISWB 175":  ( 1381.0,  34.68,  175),
    "ISWB 200":  ( 2142.6,  41.76,  200),
    "ISWB 225":  ( 3515.4,  50.84,  225),
    "ISWB 250":  ( 5131.6,  58.40,  250),
    "ISWB 300":  ( 9821.5,  80.27,  300),
    "ISWB 350":  (18218.1, 100.27,  350),
    "ISWB 400":  (28697.8, 118.69,  400),
    "ISWB 450":  (42338.3, 140.25,  450),
    "ISWB 500":  (59712.6, 164.72,  500),
    "ISWB 550":  (83457.0, 186.62,  550),
    "ISWB 600":  (115626.0,212.22,  600),
    # ── ISHB (Indian Standard H-Beams) ───────────────────────────────────────
    "ISHB 150":  ( 1417.9,  47.09,  150),
    "ISHB 200":  ( 3608.0,  64.96,  200),
    "ISHB 225":  ( 5440.9,  75.27,  225),
    "ISHB 250":  ( 7983.9,  86.64,  250),
    "ISHB 300":  (12950.0, 110.84,  300),
    "ISHB 350":  (19243.5, 134.71,  350),
    "ISHB 400":  (28083.4, 158.64,  400),
    "ISHB 450":  (40349.8, 183.00,  450),
    # ── ISA (Indian Standard Equal Angles — strong axis) ─────────────────────
    "ISA 45x45x5":  (  12.1,   4.30,  45),
    "ISA 50x50x6":  (  21.6,   5.69,  50),
    "ISA 60x60x6":  (  41.5,   6.91,  60),
    "ISA 65x65x8":  (  69.0,  10.04,  65),
    "ISA 75x75x8":  ( 111.9,  11.64,  75),
    "ISA 90x90x8":  ( 193.7,  14.00,  90),
    "ISA 100x100x8":(  279.1,  15.60, 100),
    "ISA 100x100x10":( 343.6,  19.30, 100),
    "ISA 110x110x10":( 459.0,  21.30, 110),
    "ISA 130x130x10":( 762.6,  25.30, 130),
    "ISA 150x150x12":(1409.5,  35.40, 150),
    "ISA 200x200x16":(4366.0,  62.20, 200),
}

# All IS section names in sorted order (for the dropdown)
IS_SECTION_NAMES: list[str] = ["(None — manual entry)"] + sorted(IS_SECTIONS.keys())


# ═════════════════════════════════════════════════════════════════════════════
#  MULTI-PHYSICS SOLVER ENGINE  (v4.5 Feature B)
# ═════════════════════════════════════════════════════════════════════════════

class MultiPhysicsSolver:
    """
    Additional physics analyses beyond standard beam bending.

    Methods
    ───────
    thermal_stress(E_GPa, alpha, delta_T)
        sigma = E * alpha * delta_T                  [MPa]

    euler_buckling(E_GPa, I_cm4, Le_m, end_cond)
        P_cr = pi^2 * E * I / Le^2                  [kN]
        end_cond: 'pinned-pinned' | 'fixed-free' |
                  'fixed-pinned' | 'fixed-fixed'

    natural_frequency(E_GPa, I_cm4, rho_kg_m3, A_cm2, L_m, bc)
        fn = (beta*L)^2 / (2*pi*L^2) * sqrt(E*I / (rho*A))  [Hz]
        bc: 'simply-supported' | 'cantilever' | 'fixed-fixed'
    """

    # Effective length factor Ke  (Le = Ke * L)
    _EFF_LEN: dict[str, float] = {
        "pinned-pinned": 1.00,
        "fixed-free":    2.00,
        "fixed-pinned":  0.70,
        "fixed-fixed":   0.50,
    }

    # First modal constant (beta*L)^2 for common BCs
    _BETA_L_SQ: dict[str, float] = {
        "simply-supported": math.pi ** 2,          # (pi)^2
        "cantilever":       (1.875104) ** 2,        # first zero of Bessel
        "fixed-fixed":      (4.730041) ** 2,
    }

    # ── Thermal Stress ────────────────────────────────────────────────────────

    @staticmethod
    def thermal_stress(E_GPa: float,
                       alpha_per_C: float,
                       delta_T_C: float) -> dict:
        """
        sigma = E * alpha * delta_T

        Parameters
        ──────────
        E_GPa        : Young's modulus (GPa)
        alpha_per_C  : coefficient of thermal expansion (1/°C)
                       e.g. 12e-6 for mild steel
        delta_T_C    : temperature change (°C); positive = heating

        Returns dict with sigma_MPa, E_GPa, alpha, delta_T.
        """
        E_Pa  = E_GPa * 1e9
        sigma = E_Pa * alpha_per_C * delta_T_C   # Pa
        return {
            "sigma_MPa" : sigma / 1e6,
            "E_GPa"     : E_GPa,
            "alpha"     : alpha_per_C,
            "delta_T"   : delta_T_C,
        }

    # ── Euler Buckling Load ───────────────────────────────────────────────────

    @classmethod
    def euler_buckling(cls,
                       E_GPa: float,
                       I_cm4: float,
                       L_m: float,
                       end_cond: str = "pinned-pinned") -> dict:
        """
        P_cr = pi^2 * E * I / Le^2

        Parameters
        ──────────
        E_GPa    : Young's modulus (GPa)
        I_cm4    : second moment of area (cm^4)
        L_m      : column / beam length (m)
        end_cond : boundary condition string (see _EFF_LEN)

        Returns dict with P_cr_kN, Le_m, Ke, slenderness_ratio.
        """
        Ke   = cls._EFF_LEN.get(end_cond, 1.0)
        Le   = Ke * L_m                             # effective length (m)
        E_Pa = E_GPa * 1e9
        I_m4 = I_cm4 * 1e-8                         # cm^4 -> m^4
        if Le <= 0:
            raise ValueError("Effective length Le must be > 0.")
        P_cr_N = (math.pi ** 2) * E_Pa * I_m4 / (Le ** 2)
        # Slenderness ratio uses radius of gyration
        # r = sqrt(I/A) but A not supplied here; give Le/r later if needed.
        return {
            "P_cr_kN"  : P_cr_N / 1e3,
            "P_cr_N"   : P_cr_N,
            "Le_m"     : Le,
            "Ke"       : Ke,
            "end_cond" : end_cond,
            "E_GPa"    : E_GPa,
            "I_cm4"    : I_cm4,
            "L_m"      : L_m,
        }

    # ── Natural Frequency ─────────────────────────────────────────────────────

    @classmethod
    def natural_frequency(cls,
                          E_GPa: float,
                          I_cm4: float,
                          rho_kg_m3: float,
                          A_cm2: float,
                          L_m: float,
                          bc: str = "simply-supported") -> dict:
        """
        fn = (betaL)^2 / (2*pi*L^2) * sqrt(E*I / (rho*A))  [Hz]

        Parameters
        ──────────
        E_GPa     : Young's modulus (GPa)
        I_cm4     : second moment of area (cm^4)
        rho_kg_m3 : material density (kg/m^3)
        A_cm2     : cross-sectional area (cm^2)
        L_m       : beam span (m)
        bc        : boundary condition ('simply-supported' | 'cantilever' | 'fixed-fixed')

        Returns dict with fn_Hz, omega_rads, beta_L_sq, period_s.
        """
        betaL_sq = cls._BETA_L_SQ.get(bc, math.pi ** 2)
        E_Pa  = E_GPa * 1e9
        I_m4  = I_cm4 * 1e-8
        A_m2  = A_cm2 * 1e-4
        if rho_kg_m3 <= 0 or A_m2 <= 0 or L_m <= 0:
            raise ValueError("rho, A, L must all be positive.")
        EI     = E_Pa * I_m4
        rhoA   = rho_kg_m3 * A_m2
        omega  = (betaL_sq / (L_m ** 2)) * math.sqrt(EI / rhoA)  # rad/s
        fn     = omega / (2.0 * math.pi)
        return {
            "fn_Hz"     : fn,
            "omega_rads": omega,
            "period_s"  : 1.0 / fn if fn > 0 else float("inf"),
            "bc"        : bc,
            "beta_L_sq" : betaL_sq,
            "E_GPa"     : E_GPa,
            "I_cm4"     : I_cm4,
            "rho"       : rho_kg_m3,
            "A_cm2"     : A_cm2,
            "L_m"       : L_m,
        }


# ═════════════════════════════════════════════════════════════════════════════
#  DATABASE LAYER  (Feature 11 — Login & Project History)
# ═════════════════════════════════════════════════════════════════════════════

class Database:
    """
    Manages all SQLite interactions:
      • users table           — login / register
      • project_history table — per-user analysis log
      • materials table       — E, yield strength, density, price/kg
    """

    DB_FILE = get_resource_path("beam_industry_v4.db")

    def __init__(self):
        self.conn   = sqlite3.connect(self.DB_FILE, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._create_schema()

    def _create_schema(self):
        self.cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS project_history (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            username       TEXT,
            timestamp      DATETIME DEFAULT CURRENT_TIMESTAMP,
            beam_len       REAL,
            unit_system    TEXT,
            load_summary   TEXT,
            material       TEXT,
            section_bxh    TEXT,
            R1             REAL,
            R2             REAL,
            max_moment     REAL,
            max_shear      REAL,
            max_defl_mm    REAL,
            bending_stress REAL,
            design_status  TEXT,
            utilisation    REAL,
            cost_estimate  REAL
        );

        CREATE TABLE IF NOT EXISTS materials (
            name         TEXT PRIMARY KEY,
            E_GPa        REAL,
            yield_MPa    REAL,
            density_kgm3 REAL,
            price_per_kg REAL,
            alpha_per_C  REAL
        );

        INSERT OR IGNORE INTO materials VALUES ('Mild Steel',              200.0, 250.0, 7850.0,  0.80, 12.0e-6);
        INSERT OR IGNORE INTO materials VALUES ('High-Strength Steel',     210.0, 690.0, 7850.0,  1.20, 11.7e-6);
        INSERT OR IGNORE INTO materials VALUES ('Stainless Steel 316',     193.0, 215.0, 8000.0,  3.50, 16.0e-6);
        INSERT OR IGNORE INTO materials VALUES ('Aluminium 6061-T6',        69.0, 276.0, 2700.0,  2.10, 23.6e-6);
        INSERT OR IGNORE INTO materials VALUES ('Aluminium 7075-T6',        72.0, 503.0, 2810.0,  4.00, 23.4e-6);
        INSERT OR IGNORE INTO materials VALUES ('Titanium Ti-6Al-4V',      114.0, 880.0, 4430.0, 35.00,  8.6e-6);
        INSERT OR IGNORE INTO materials VALUES ('Carbon Fibre (UD)',        70.0, 600.0, 1600.0, 90.00,  0.5e-6);
        INSERT OR IGNORE INTO materials VALUES ('Structural Timber',        12.0,  40.0,  600.0,  0.40,  5.0e-6);
        INSERT OR IGNORE INTO materials VALUES ('High-Speed Steel (HSS)',   220.0, 900.0, 8100.0,  8.50, 11.0e-6);
        INSERT OR IGNORE INTO materials VALUES ('Cartridge Brass (C26000)', 110.0, 310.0, 8525.0,  6.20, 19.9e-6);
        """)
        # Migrate existing DB: add alpha_per_C column if it doesn't exist
        try:
            self.cursor.execute(
                "ALTER TABLE materials ADD COLUMN alpha_per_C REAL DEFAULT 12e-6")
        except Exception:
            pass   # column already exists — ignore
        self.conn.commit()

    # ── User auth ─────────────────────────────────────────────────────────────
    def register_user(self, username: str, password: str) -> bool:
        try:
            self.cursor.execute(
                "INSERT INTO users VALUES (?, ?)", (username, password))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def login_user(self, username: str, password: str) -> bool:
        self.cursor.execute(
            "SELECT 1 FROM users WHERE username=? AND password=?",
            (username, password))
        return self.cursor.fetchone() is not None

    # ── Material helpers ──────────────────────────────────────────────────────
    def get_material_names(self) -> list:
        self.cursor.execute("SELECT name FROM materials ORDER BY name")
        return [r[0] for r in self.cursor.fetchall()]

    def get_material(self, name: str) -> dict:
        self.cursor.execute(
            "SELECT E_GPa, yield_MPa, density_kgm3, price_per_kg, alpha_per_C "
            "FROM materials WHERE name=?", (name,))
        row = self.cursor.fetchone()
        if row:
            return {"E_GPa": row[0], "yield_MPa": row[1],
                    "density_kgm3": row[2], "price_per_kg": row[3],
                    "alpha_per_C": row[4] if row[4] is not None else 12e-6}
        return {"E_GPa": 200.0, "yield_MPa": 250.0,
                "density_kgm3": 7850.0, "price_per_kg": 0.80,
                "alpha_per_C": 12e-6}

    # ── History ───────────────────────────────────────────────────────────────
    def save_result(self, username: str, record: dict):
        self.cursor.execute("""
            INSERT INTO project_history
              (username, beam_len, unit_system, load_summary, material,
               section_bxh, R1, R2, max_moment, max_shear, max_defl_mm,
               bending_stress, design_status, utilisation, cost_estimate)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (username,
             record.get("beam_len"),     record.get("unit_system"),
             record.get("load_summary"), record.get("material"),
             record.get("section_bxh"),
             record.get("R1"),           record.get("R2"),
             record.get("max_moment"),   record.get("max_shear"),
             record.get("max_defl_mm"),
             record.get("bending_stress"), record.get("design_status"),
             record.get("utilisation"),  record.get("cost_estimate")))
        self.conn.commit()

    def fetch_history(self, username: str, limit: int = 30) -> list:
        self.cursor.execute("""
            SELECT timestamp, beam_len, unit_system, material,
                   R1, R2, max_moment, max_defl_mm, design_status, utilisation
            FROM project_history
            WHERE username=? ORDER BY id DESC LIMIT ?""",
            (username, limit))
        return self.cursor.fetchall()


# ═════════════════════════════════════════════════════════════════════════════
#  UNIT CONVERSION ENGINE  (Feature 11)
# ═════════════════════════════════════════════════════════════════════════════

class UnitSystem:
    """
    Manages Metric (mm/kN) <-> SI (m/N) <-> Imperial (in/ft/lbs) conversion.
    All internal calculations are always in SI base units (m, N).
    Display values are converted for the user.
    """
    METRIC   = "Metric (mm / kN)"
    SI       = "SI (m / N)"
    IMPERIAL = "Imperial (in / lbs)"

    def __init__(self, system: str = None):
        self.system = system if system else self.METRIC

    @property
    def is_metric(self) -> bool:
        return self.system == self.METRIC

    @property
    def is_imperial(self) -> bool:
        return self.system == self.IMPERIAL

    # ── Length ────────────────────────────────────────────────────────────────
    def to_si_length(self, val: float) -> float:
        if self.is_metric:
            return val / 1000.0          # mm -> m
        elif self.is_imperial:
            return val * 0.0254          # in -> m
        return val

    def from_si_length(self, val_m: float) -> float:
        if self.is_metric:
            return val_m * 1000.0        # m -> mm
        elif self.is_imperial:
            return val_m / 0.0254        # m -> in
        return val_m

    # ── Force ─────────────────────────────────────────────────────────────────
    def to_si_force(self, val: float) -> float:
        if self.is_metric:
            return val * 1000.0          # kN -> N
        elif self.is_imperial:
            return val * 4.44822         # lbf -> N
        return val

    def from_si_force(self, val_N: float) -> float:
        if self.is_metric:
            return val_N / 1000.0        # N -> kN
        elif self.is_imperial:
            return val_N / 4.44822       # N -> lbf
        return val_N

    # ── Distributed load ──────────────────────────────────────────────────────
    def to_si_udl(self, val: float) -> float:
        if self.is_metric:
            return val * 1000.0          # kN/m -> N/m
        elif self.is_imperial:
            return val * 175.127         # lbf/ft -> N/m  (1 lbf/ft = 14.594 N/m approx)
        return val

    def from_si_udl(self, val_Nm: float) -> float:
        if self.is_metric:
            return val_Nm / 1000.0       # N/m -> kN/m
        elif self.is_imperial:
            return val_Nm / 175.127      # N/m -> lbf/ft
        return val_Nm

    # ── Section dimensions ────────────────────────────────────────────────────
    def to_si_section(self, val: float) -> float:
        if self.is_metric:
            return val / 1000.0          # mm -> m
        elif self.is_imperial:
            return val * 0.0254          # in -> m
        return val

    def from_si_section(self, val_m: float) -> float:
        if self.is_metric:
            return val_m * 1000.0        # m -> mm
        elif self.is_imperial:
            return val_m / 0.0254        # m -> in
        return val_m

    # ── Labels ────────────────────────────────────────────────────────────────
    @property
    def len_label(self) -> str:
        if self.is_imperial: return "in"
        return "mm" if self.is_metric else "m"

    @property
    def force_label(self) -> str:
        if self.is_imperial: return "lbf"
        return "kN" if self.is_metric else "N"

    @property
    def udl_label(self) -> str:
        if self.is_imperial: return "lbf/ft"
        return "kN/m" if self.is_metric else "N/m"

    @property
    def moment_label(self) -> str:
        if self.is_imperial: return "lbf.ft"
        return "kN.m" if self.is_metric else "N.m"

    @property
    def section_label(self) -> str:
        if self.is_imperial: return "in"
        return "mm" if self.is_metric else "m"


# ═════════════════════════════════════════════════════════════════════════════
#  IMPERIAL UNIT CONVERTER UTILITY  (v5.0 Feature 4)
# ═════════════════════════════════════════════════════════════════════════════

class ImperialConverter:
    """
    Standalone Metric <-> Imperial conversion reference.
    Used by the sidebar Unit Converter panel.

    All conversions are expressed as: SI_value = imperial_value * factor
    """

    # (display_name, from_unit, to_unit, factor_to_SI)
    CONVERSIONS = [
        # Length
        ("Length",     "mm",     "inch",  0.03937),
        ("Length",     "m",      "ft",    3.28084),
        ("Length",     "m",      "inch",  39.3701),
        ("Length",     "inch",   "mm",    25.4),
        ("Length",     "ft",     "m",     0.3048),
        # Force
        ("Force",      "kN",     "lbf",   224.809),
        ("Force",      "N",      "lbf",   0.224809),
        ("Force",      "kN",     "kip",   0.224809),
        ("Force",      "lbf",    "N",     4.44822),
        # Distributed Load
        ("UDL",        "kN/m",   "lbf/ft", 68.5218),
        ("UDL",        "N/m",    "lbf/ft", 0.0685218),
        ("UDL",        "lbf/ft", "kN/m",  0.0145939),
        # Stress
        ("Stress",     "MPa",    "psi",   145.038),
        ("Stress",     "GPa",    "ksi",   145.038),
        ("Stress",     "psi",    "MPa",   0.00689476),
        # Mass / Weight
        ("Mass",       "kg",     "lb",    2.20462),
        ("Mass",       "lb",     "kg",    0.453592),
        # Moment of Inertia
        ("I (section)", "cm4",   "in4",   0.0240251),
        ("I (section)", "in4",   "cm4",   41.6231),
        # Moment (Bending)
        ("Moment",     "kN.m",   "lbf.ft", 737.562),
        ("Moment",     "lbf.ft", "kN.m",  0.00135582),
    ]

    @staticmethod
    def convert(value: float, from_unit: str, to_unit: str) -> float:
        """Convert a value given explicit unit strings. Raises ValueError if unknown."""
        for _, fu, tu, factor in ImperialConverter.CONVERSIONS:
            if fu == from_unit and tu == to_unit:
                return value * factor
        raise ValueError(f"No conversion defined: {from_unit} -> {to_unit}")


# ═════════════════════════════════════════════════════════════════════════════
#  BEAM SOLVER ENGINE  (Features 1, 2, 3)
# ═════════════════════════════════════════════════════════════════════════════

class BeamSolver:
    """
    Universal beam analysis engine.

    Supported configurations:
      • Simply-supported (2 supports at x=0 and x=L)
      • Multi-span continuous (flexibility-matrix method — Three-Moment framework)

    Supported load types (superposition of unlimited loads):
      add_point_load(P_N, a_m)            — concentrated load (N) at position a (m)
      add_udl(w_Nm, x1_m, x2_m)          — uniform distributed load (N/m)
      add_uvl(w1_Nm, w2_Nm, x1_m, x2_m) — linearly varying load

    Cross-section (rectangular):
      set_section(b_m, h_m)               — breadth and height in metres

    After solve():
      .R1, .R2, .reactions  — support reactions (N)
      .x_arr, .V_arr, .M_arr, .y_arr
      .max_moment (N·m), .max_shear (N), .max_deflection (m)
      .bending_stress (Pa)
    """

    def __init__(self, L_m: float, E_GPa: float = 200.0, n: int = 800):
        if L_m <= 0:
            raise ValueError("Beam length L must be positive.")
        self.L   = float(L_m)
        self.E   = E_GPa * 1e9          # Pa
        self.n   = n
        self.loads: list = []
        self.int_supports: list = []

        # Default rectangular section 200 x 400 mm
        self.b = 0.20
        self.h = 0.40
        self._update_section()

        # Results
        self.R1 = self.R2 = 0.0
        self.reactions: dict = {}
        self.x_arr = np.linspace(0, self.L, self.n)
        self.V_arr = np.zeros(self.n)
        self.M_arr = np.zeros(self.n)
        self.y_arr = np.zeros(self.n)
        self.max_moment = self.max_shear = self.max_deflection = 0.0
        self.bending_stress = 0.0

        # Metadata (set by caller)
        self.load_desc: str = ""
        self.mat_name:  str = ""

    # ── Section ───────────────────────────────────────────────────────────────

    def set_section(self, b_m: float, h_m: float):
        if b_m <= 0 or h_m <= 0:
            raise ValueError("Section dimensions must be positive.")
        self.b, self.h = float(b_m), float(h_m)
        self._update_section()

    def _update_section(self):
        self.I     = (self.b * self.h ** 3) / 12.0   # m^4
        self.y_max = self.h / 2.0                     # m (extreme fibre)

    # ── Load management ───────────────────────────────────────────────────────

    def clear_loads(self):
        self.loads.clear()

    def add_point_load(self, P_N: float, a_m: float):
        if not (0 <= a_m <= self.L):
            raise ValueError(f"Point load position {a_m} m outside [0, {self.L}] m.")
        self.loads.append({"type": "point", "P": float(P_N), "a": float(a_m)})

    def add_udl(self, w_Nm: float, x1_m: float, x2_m: float):
        self._validate_range(x1_m, x2_m)
        self.loads.append({"type": "udl", "w": float(w_Nm),
                           "x1": float(x1_m), "x2": float(x2_m)})

    def add_uvl(self, w1_Nm: float, w2_Nm: float, x1_m: float, x2_m: float):
        self._validate_range(x1_m, x2_m)
        self.loads.append({"type": "uvl",
                           "w1": float(w1_Nm), "w2": float(w2_Nm),
                           "x1": float(x1_m),  "x2": float(x2_m)})

    def add_moment(self, M_Nm: float, a_m: float):
        """
        Add a concentrated external moment (couple) at position a.
        Sign convention: positive = sagging (hogging is negative).
        Effect on reactions for SS beam:
            R2 += M / L  (upward if M positive)
            R1 -= M / L
        Effect on SFD: none (no transverse force).
        Effect on BMD: step jump of +M at x = a.
        """
        if not (0 <= a_m <= self.L):
            raise ValueError(
                f"Moment position {a_m} m outside [0, {self.L}] m.")
        self.loads.append({"type": "moment", "M": float(M_Nm),
                           "a": float(a_m)})

    def add_intermediate_support(self, x_m: float):
        if not (0 < x_m < self.L):
            raise ValueError(
                f"Intermediate support {x_m} m must be inside (0, {self.L}) m.")
        if x_m not in self.int_supports:
            self.int_supports.append(float(x_m))

    def _validate_range(self, x1, x2):
        if x1 < 0 or x2 > self.L or x1 >= x2:
            raise ValueError(
                f"Load range [{x1}, {x2}] invalid for L = {self.L} m.")

    # ── Master solve ──────────────────────────────────────────────────────────

    def solve(self) -> "BeamSolver":
        """Run full analysis: reactions -> SFD/BMD -> deflection -> stress."""
        if not self.loads:
            raise ValueError(
                "No loads defined. Add at least one load before solving.")
        if self.int_supports:
            self._solve_multispan()
        else:
            self._compute_reactions_simple()
        self._build_sfd_bmd()
        self._compute_deflection()
        self.max_moment     = float(np.max(np.abs(self.M_arr)))
        self.max_shear      = float(np.max(np.abs(self.V_arr)))
        self.max_deflection = float(np.max(np.abs(self.y_arr)))
        # Bending stress: sigma = M * y / I  (M in N.m -> result in Pa)
        self.bending_stress = (self.max_moment * self.y_max) / self.I
        return self

    # ── Reactions: simply-supported ───────────────────────────────────────────

    def _compute_reactions_simple(self):
        total_F  = 0.0
        moment_A = 0.0
        for ld in self.loads:
            if ld["type"] == "moment":
                # External moment M at position a:
                # Taking moments about A: R2*L = M (positive M -> sagging)
                moment_A += ld["M"]          # direct moment contribution
            else:
                F, xc = self._load_resultant(ld)
                total_F  += F
                moment_A += F * xc
        self.R2 = moment_A / self.L
        self.R1 = total_F - self.R2
        self.reactions = {0.0: self.R1, self.L: self.R2}

    def _load_resultant(self, ld: dict):
        """Return (resultant N, centroid m) for a single non-moment load entry."""
        if ld["type"] == "point":
            return ld["P"], ld["a"]
        elif ld["type"] == "udl":
            w, x1, x2 = ld["w"], ld["x1"], ld["x2"]
            F  = w * (x2 - x1)
            xc = (x1 + x2) / 2.0
            return F, xc
        elif ld["type"] == "uvl":
            w1, w2, x1, x2 = ld["w1"], ld["w2"], ld["x1"], ld["x2"]
            length = x2 - x1
            F = 0.5 * (w1 + w2) * length
            if (w1 + w2) != 0:
                xc = x1 + length * (w1 + 2 * w2) / (3 * (w1 + w2))
            else:
                xc = (x1 + x2) / 2.0
            return F, xc
        return 0.0, 0.0

    # ── Reactions: multi-span (Three-Moment / flexibility matrix) ─────────────

    def _solve_multispan(self):
        """
        Compatibility Matrix method (Three-Moment framework).

        For n intermediate supports the base simply-supported beam has
        compatibility conditions: deflection at each intermediate support = 0.
        We solve [f]{R_int} = {delta_ss} using Green's function for SS beams.
        """
        s_pos = sorted(set([0.0] + self.int_supports + [self.L]))
        n_red = len(s_pos) - 2       # number of redundant reactions

        if n_red <= 0:
            self._compute_reactions_simple()
            return

        EI = self.E * self.I          # N.m^2

        def ss_green(xi: float, xj: float) -> float:
            """Green's function: deflection at xi due to unit load at xj on SS beam."""
            if xi > xj:
                xi, xj = xj, xi
            b = self.L - xj
            denom = 6.0 * self.L * EI
            if denom == 0:
                return 0.0
            return (xi * b * (self.L ** 2 - xi ** 2 - b ** 2)) / denom

        # delta_ss[i]: deflection at s_pos[i+1] due to all applied loads
        delta_ss = []
        for xs in s_pos[1:-1]:
            d = 0.0
            for ld in self.loads:
                F, xc = self._load_resultant(ld)
                d += F * ss_green(xs, xc)
            delta_ss.append(d)

        # Flexibility matrix
        f_mat = np.zeros((n_red, n_red))
        for i in range(n_red):
            for j in range(n_red):
                f_mat[i, j] = ss_green(s_pos[i + 1], s_pos[j + 1])

        try:
            R_red_N = np.linalg.solve(f_mat, np.array(delta_ss))
        except np.linalg.LinAlgError:
            self._compute_reactions_simple()
            return

        # Treat redundant reactions as upward point loads, then solve SS
        for i, xs in enumerate(s_pos[1:-1]):
            self.loads.append({"type": "point", "P": -R_red_N[i], "a": xs})
        self._compute_reactions_simple()
        for _ in range(n_red):
            self.loads.pop()

        # Store intermediate reactions
        for i, xs in enumerate(s_pos[1:-1]):
            self.reactions[xs] = float(R_red_N[i])

    # ── SFD / BMD via integration ─────────────────────────────────────────────

    def _build_sfd_bmd(self):
        x = self.x_arr
        V = np.full(self.n, self.R1)

        # Intermediate support reactions (upward jumps in shear)
        for xs, R in self.reactions.items():
            if xs not in (0.0, self.L):
                V += R * (x >= xs).astype(float)

        for ld in self.loads:
            if ld["type"] == "point":
                P, a = ld["P"], ld["a"]
                V -= P * (x >= a).astype(float)
            elif ld["type"] == "udl":
                w, x1, x2 = ld["w"], ld["x1"], ld["x2"]
                V -= np.where(x < x1, 0.0,
                     np.where(x <= x2, w * (x - x1), w * (x2 - x1)))
            elif ld["type"] == "uvl":
                w1, w2, x1, x2 = ld["w1"], ld["w2"], ld["x1"], ld["x2"]
                length = x2 - x1
                slope  = (w2 - w1) / length
                t = np.clip(x, x1, x2) - x1
                integrated = w1 * t + 0.5 * slope * t ** 2
                V -= np.where(x < x1, 0.0, integrated)
            # moment loads: no shear change, handled below in BMD

        dx = self.L / (self.n - 1)
        M  = np.zeros(self.n)
        for i in range(1, self.n):
            M[i] = M[i - 1] + 0.5 * (V[i - 1] + V[i]) * dx

        # Apply external moment step jumps to BMD
        # A clockwise (sagging) moment at position a causes +M jump at x >= a
        for ld in self.loads:
            if ld["type"] == "moment":
                M_val, a = ld["M"], ld["a"]
                M += M_val * (x >= a).astype(float)

        self.V_arr = V
        self.M_arr = M

    # ── Deflection (Euler-Bernoulli double integration) ───────────────────────

    def _compute_deflection(self):
        """Double-integrate M/EI with boundary conditions y(0) = y(L) = 0."""
        EI = self.E * self.I
        dx = self.L / (self.n - 1)

        theta = np.zeros(self.n)
        for i in range(1, self.n):
            theta[i] = theta[i-1] + 0.5 * (self.M_arr[i-1] + self.M_arr[i]) * dx / EI

        y = np.zeros(self.n)
        for i in range(1, self.n):
            y[i] = y[i-1] + 0.5 * (theta[i-1] + theta[i]) * dx

        # Apply BC: y(L) = 0 (linear correction for slope offset)
        slope_corr = y[-1] / self.L
        y -= slope_corr * self.x_arr
        self.y_arr = y   # metres


# ═════════════════════════════════════════════════════════════════════════════
#  DESIGN ENGINE  (Features 5 & 6)
# ═════════════════════════════════════════════════════════════════════════════

class DesignEngine:
    """Performs structural design validation and optimization."""

    @staticmethod
    def check(solver: BeamSolver, mat: dict, FoS: float = 1.5) -> dict:
        """
        Bending stress check: sigma = M*y/I vs allowable = f_y / FoS.

        Returns dict with keys:
            status       : 'SAFE' or 'FAIL'
            sigma_MPa    : actual bending stress (MPa)
            allowable    : allowable stress (MPa)
            utilisation  : ratio sigma/allowable * 100 (%)
            yield_MPa    : material yield strength (MPa)
            FoS          : factor of safety used
        """
        sigma_Pa  = solver.bending_stress
        sigma_MPa = sigma_Pa / 1e6
        allowable = mat["yield_MPa"] / FoS
        status    = "SAFE" if sigma_MPa <= allowable else "FAIL"
        util      = (sigma_MPa / allowable * 100.0) if allowable > 0 else float("inf")
        return {
            "status"     : status,
            "sigma_MPa"  : sigma_MPa,
            "allowable"  : allowable,
            "utilisation": util,
            "yield_MPa"  : mat["yield_MPa"],
            "FoS"        : FoS,
        }

    @staticmethod
    def optimize_section(solver: BeamSolver, mat: dict,
                         FoS: float = 1.5) -> dict:
        """
        Feature 6: Optimization Engine.

        If current section FAILS, suggests the minimum height h_opt (keeping
        same breadth b) that brings utilisation <= 100%.

        sigma = M*(h/2) / (b*h^3/12)  = 6*M / (b*h^2)
        Solve for h: h_opt = sqrt(6*M / (b * allowable_Pa))
        """
        allowable_Pa = (mat["yield_MPa"] * 1e6) / FoS
        M = solver.max_moment  # N.m
        b = solver.b           # m

        if allowable_Pa <= 0 or b <= 0:
            return {"feasible": False}

        h_opt = math.sqrt((6.0 * M) / (b * allowable_Pa))
        I_opt = (b * h_opt ** 3) / 12.0
        y_opt = h_opt / 2.0
        sigma_opt = (M * y_opt) / I_opt / 1e6  # MPa

        return {
            "feasible"      : True,
            "b_mm"          : b * 1000.0,
            "h_opt_mm"      : h_opt * 1000.0,
            "sigma_opt_MPa" : sigma_opt,
            "margin_pct"    : ((allowable_Pa / 1e6 - sigma_opt) /
                               (allowable_Pa / 1e6) * 100.0),
        }

    @staticmethod
    def suggest_materials(all_mats: list, solver: BeamSolver,
                          FoS: float = 1.5) -> list:
        """
        Return materials from the library that would make the current
        section SAFE, sorted by cost-efficiency (price_per_kg).
        """
        suggestions = []
        for mat in all_mats:
            chk = DesignEngine.check(solver, mat, FoS)
            if chk["status"] == "SAFE":
                suggestions.append({**mat, "utilisation": chk["utilisation"]})
        suggestions.sort(key=lambda m: m["price_per_kg"])
        return suggestions


# ═════════════════════════════════════════════════════════════════════════════
#  COST ESTIMATOR  (Feature 7)
# ═════════════════════════════════════════════════════════════════════════════

class CostEstimator:
    """
    Calculates project cost: volume x density x price_per_kg.
    Includes a basic wastage/fabrication factor (default 15%).
    """

    @staticmethod
    def estimate(solver: BeamSolver, mat: dict,
                 wastage_factor: float = 1.15) -> dict:
        volume_m3  = solver.b * solver.h * solver.L
        mass_kg    = volume_m3 * mat["density_kgm3"]
        raw_cost   = mass_kg * mat["price_per_kg"]
        total_cost = raw_cost * wastage_factor
        return {
            "volume_m3"   : volume_m3,
            "mass_kg"     : mass_kg,
            "raw_cost"    : raw_cost,
            "total_cost"  : total_cost,
            "density"     : mat["density_kgm3"],
            "price_per_kg": mat["price_per_kg"],
            "wastage_pct" : (wastage_factor - 1.0) * 100.0,
        }


# ═════════════════════════════════════════════════════════════════════════════
#  PDF REPORT GENERATOR  (Feature 8 — Hardened / Unicode-safe)
# ═════════════════════════════════════════════════════════════════════════════

class PDFReporter:
    """
    Generates a professional multi-page PDF design report using FPDF2.

    Hardening applied (from pdf_reporter_fixed.py):
    • All text routed through clean_text() — no Unicode / emoji crashes.
    • _header() — logo-safe: if assets/logo.png is missing, draws a styled
      blue banner instead of crashing.
    • Every numerical value carries its unit label (Metric / SI).
    """

    # Brand colours
    BLUE       = (21,  101, 192)
    WHITE      = (255, 255, 255)
    BLACK      = (0,   0,   0)
    GREEN      = (56,  142, 60)
    RED        = (198, 40,  40)
    AMBER      = (100, 50,  0)
    LIGHT_BLUE = (230, 240, 255)
    GREY_TEXT  = (130, 130, 130)

    # ── Public API ────────────────────────────────────────────────────────────

    def generate(
        self,
        solver: BeamSolver,
        mat: dict,
        mat_name: str,
        check: dict,
        cost: dict,
        opt: dict,
        unit: UnitSystem,
        username: str,
        out_dir: str = None,
    ) -> str:
        """Build and save the PDF report. Returns the absolute file path."""
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        self._header(pdf, username)
        self._section_inputs(pdf, solver, mat_name, mat, unit)
        self._section_reactions(pdf, solver, unit)
        self._section_results(pdf, solver, unit)
        self._section_design(pdf, check, opt)
        self._section_cost(pdf, cost)
        self._section_plots(pdf, solver)
        self._footer(pdf)

        if out_dir is None:
            out_dir = os.path.expanduser("~")
        filename = (
            f"BeamReport_v5_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        )
        out_path = os.path.join(out_dir, filename)
        pdf.output(out_path)
        return out_path

    # ── Internal layout helpers ───────────────────────────────────────────────

    def _safe_cell(self, pdf: FPDF, w, h, txt, **kwargs):
        """pdf.cell wrapper that sanitises text first."""
        pdf.cell(w, h, clean_text(txt), **kwargs)

    def _safe_multi_cell(self, pdf: FPDF, w, h, txt, **kwargs):
        """pdf.multi_cell wrapper that sanitises text first."""
        pdf.multi_cell(w, h, clean_text(txt), **kwargs)

    def _section_bar(self, pdf: FPDF, title: str):
        """Render a light-blue section-title bar."""
        pdf.set_fill_color(*self.LIGHT_BLUE)
        pdf.set_font("Helvetica", "B", 11)
        self._safe_cell(pdf, 0, 7, f"  {title}", ln=True, fill=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.ln(1)

    def _row(self, pdf: FPDF, label: str, value, unit_str: str = ""):
        """Two-column key/value row with bottom border."""
        pdf.set_font("Helvetica", "B", 10)
        self._safe_cell(pdf, 80, 5.5, label, border="B")
        pdf.set_font("Helvetica", "", 10)
        val_str = f"{value}  {unit_str}".strip() if unit_str else str(value)
        self._safe_cell(pdf, 0, 5.5, val_str, border="B", ln=True)

    # ── 1. HEADER — Logo-safe ─────────────────────────────────────────────────

    def _header(self, pdf: FPDF, username: str):
        """
        Draw a 32 mm tall blue banner.
        If assets/logo.png exists -> embed it on the left.
        If missing -> draw 'BEAM ANALYSIS REPORT' branding only (no crash).
        """
        logo_path = get_resource_path(os.path.join("assets", "logo.png"))

        # Blue background rectangle
        pdf.set_fill_color(*self.BLUE)
        pdf.rect(0, 0, 210, 32, "F")
        pdf.set_text_color(*self.WHITE)

        x_title = 10
        if os.path.exists(logo_path):
            try:
                pdf.image(logo_path, x=8, y=4, h=22)
                x_title = 50
            except Exception:
                pass   # fall through to text-only banner
        else:
            # Professional text fallback — no emoji, no crash
            pdf.set_font("Helvetica", "B", 14)
            pdf.set_xy(8, 10)
            self._safe_cell(pdf, 38, 10, "[BI]", ln=False)
            x_title = 50

        pdf.set_font("Helvetica", "B", 16)
        pdf.set_xy(x_title, 5)
        self._safe_cell(pdf, 0, 9, "BEAM INDUSTRY SUITE v7.0", ln=True, align="C")
        pdf.set_font("Helvetica", "", 9)
        pdf.set_xy(x_title, 15)
        self._safe_cell(
            pdf, 0, 7,
            clean_text(
                f"Beam Analysis & Design Report  |  "
                f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}  |  "
                f"User: {username or 'N/A'}"
            ),
            ln=True, align="C")
        pdf.set_text_color(*self.BLACK)
        pdf.ln(8)

    # ── 2. INPUT PARAMETERS ───────────────────────────────────────────────────

    def _section_inputs(self, pdf, solver, mat_name, mat, unit):
        self._section_bar(pdf, "1.  Input Parameters")
        self._row(pdf, "Beam Length L:",
                  f"{unit.from_si_length(solver.L):.3f}", unit.len_label)
        self._row(pdf, "Section (b x h):",
                  f"{unit.from_si_section(solver.b):.1f} x "
                  f"{unit.from_si_section(solver.h):.1f}", unit.section_label)
        self._row(pdf, "2nd Moment of Area I:",
                  f"{solver.I * 1e8:.4f}", "x10^-8 m^4")
        self._row(pdf, "Material:", mat_name)
        self._row(pdf, "Young's Modulus E:", f"{mat['E_GPa']:.1f}", "GPa")
        self._row(pdf, "Yield Strength f_y:", f"{mat['yield_MPa']:.1f}", "MPa")
        self._row(pdf, "Density:", f"{mat['density_kgm3']:.0f}", "kg/m3")
        self._row(pdf, "Applied Loads:", clean_text(solver.load_desc or "N/A"))
        self._row(pdf, "Intermediate Supports:",
                  str(len(solver.int_supports)) if solver.int_supports else "None")
        pdf.ln(4)

    # ── 3. SUPPORT REACTIONS ──────────────────────────────────────────────────

    def _section_reactions(self, pdf, solver, unit):
        self._section_bar(pdf, "2.  Support Reactions")
        f_lbl = unit.force_label
        self._row(pdf, "R1 (left support):",
                  f"{unit.from_si_force(solver.R1):.4f}", f_lbl)
        self._row(pdf, "R2 (right support):",
                  f"{unit.from_si_force(solver.R2):.4f}", f_lbl)
        for xs, R in solver.reactions.items():
            if xs not in (0.0, solver.L):
                self._row(
                    pdf,
                    f"R @ x = {unit.from_si_length(xs):.3f} {unit.len_label}:",
                    f"{unit.from_si_force(R):.4f}", f_lbl,
                )
        pdf.ln(4)

    # ── 4. ANALYSIS RESULTS ───────────────────────────────────────────────────

    def _section_results(self, pdf, solver, unit):
        self._section_bar(pdf, "3.  Analysis Results")
        idx_m = int(np.argmax(np.abs(solver.M_arr)))
        idx_d = int(np.argmax(np.abs(solver.y_arr)))
        m_lbl = unit.moment_label
        f_lbl = unit.force_label

        if unit.is_metric:
            m_disp = solver.max_moment / 1e3
        else:
            m_disp = solver.max_moment
        self._row(pdf, "Max Bending Moment M_max:", f"{m_disp:.4f}", m_lbl)
        self._row(pdf, "  at position:",
                  f"{unit.from_si_length(solver.x_arr[idx_m]):.3f}", unit.len_label)
        self._row(pdf, "Max Shear Force V_max:",
                  f"{unit.from_si_force(solver.max_shear):.4f}", f_lbl)
        self._row(pdf, "Max Deflection delta_max:",
                  f"{solver.max_deflection * 1000:.4f}", "mm")
        self._row(pdf, "  at position:",
                  f"{unit.from_si_length(solver.x_arr[idx_d]):.3f}", unit.len_label)
        self._row(pdf, "Bending Stress sigma_act:",
                  f"{solver.bending_stress / 1e6:.4f}", "MPa")
        pdf.ln(4)

    # ── 5. DESIGN VALIDATION ──────────────────────────────────────────────────

    def _section_design(self, pdf, check: dict, opt: dict):
        self._section_bar(pdf, "4.  Design Validation  (sigma = My/I)")

        self._row(pdf, "Bending Stress sigma:",    f"{check['sigma_MPa']:.4f}",  "MPa")
        self._row(pdf, "Allowable (f_y / FoS):",   f"{check['allowable']:.4f}",  "MPa")
        self._row(pdf, "Yield Strength f_y:",       f"{check['yield_MPa']:.1f}",  "MPa")
        self._row(pdf, "Factor of Safety (FoS):",   f"{check['FoS']:.2f}",        "")
        self._row(pdf, "Utilisation Ratio:",        f"{check['utilisation']:.1f}", "%")
        pdf.ln(2)

        # Status badge
        if check["status"] == "SAFE":
            pdf.set_fill_color(*self.GREEN)
            badge_text = clean_text(
                "DESIGN STATUS: SAFE  (Utilisation {:.1f}%)".format(
                    check["utilisation"]))
        else:
            pdf.set_fill_color(*self.RED)
            badge_text = clean_text(
                "DESIGN STATUS: FAIL  --  "
                "sigma ({:.2f} MPa) > Allowable ({:.2f} MPa)".format(
                    check["sigma_MPa"], check["allowable"]))

        pdf.set_text_color(*self.WHITE)
        pdf.set_font("Helvetica", "B", 12)
        self._safe_cell(pdf, 0, 9, badge_text, ln=True, fill=True, align="C")
        pdf.set_text_color(*self.BLACK)
        pdf.ln(2)

        # Optimisation suggestion
        if check["status"] == "FAIL" and opt.get("feasible"):
            pdf.set_font("Helvetica", "I", 10)
            pdf.set_text_color(*self.AMBER)
            opt_text = clean_text(
                "OPTIMIZATION SUGGESTION: Increase height to "
                "{:.1f} mm (keeping b = {:.1f} mm). "
                "New sigma approx. {:.2f} MPa "
                "(margin {:.1f}% below allowable).".format(
                    opt["h_opt_mm"],
                    opt["b_mm"],
                    opt["sigma_opt_MPa"],
                    opt["margin_pct"],
                )
            )
            self._safe_multi_cell(pdf, 0, 5, opt_text)
            pdf.set_text_color(*self.BLACK)
        pdf.ln(4)

    # ── 6. COST ESTIMATION ────────────────────────────────────────────────────

    def _section_cost(self, pdf, cost: dict):
        self._section_bar(pdf, "5.  Cost Estimation")
        self._row(pdf, "Material Volume:",
                  f"{cost['volume_m3']:.6f}", "m3")
        self._row(pdf, "Total Mass:",
                  f"{cost['mass_kg']:.2f}", "kg")
        self._row(pdf, "Density:",
                  f"{cost['density']:.0f}", "kg/m3")
        self._row(pdf, "Price per kg:",
                  f"$ {cost['price_per_kg']:.2f}")
        self._row(pdf, "Raw Material Cost:",
                  f"$ {cost['raw_cost']:.2f}")
        self._row(
            pdf,
            clean_text(f"Total (incl. {cost['wastage_pct']:.0f}% wastage/fabrication):"),
            f"$ {cost['total_cost']:.2f}",
        )
        pdf.ln(4)

    # ── 7 & 8. EMBEDDED PLOTS ─────────────────────────────────────────────────

    def _section_plots(self, pdf, solver):
        self._section_bar(pdf, "6.  Shear Force & Bending Moment Diagrams")
        self._embed_png(pdf, self._render_sfd_bmd(solver))
        pdf.ln(4)
        self._section_bar(pdf, "7.  Elastic Curve (Deflection)")
        self._embed_png(pdf, self._render_deflection(solver))

    def _embed_png(self, pdf: FPDF, png_bytes: bytes):
        """Write png_bytes to a temp file, embed in PDF, then delete."""
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tf.write(png_bytes)
            tmp_path = tf.name
        try:
            pdf.image(tmp_path, x=10, w=190)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def _render_sfd_bmd(self, solver: BeamSolver) -> bytes:
        matplotlib.use("Agg")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.5))
        x = solver.x_arr

        ax1.plot(x, solver.V_arr / 1e3, color="#1565c0", lw=2)
        ax1.fill_between(x, solver.V_arr / 1e3, alpha=0.25, color="#1565c0")
        ax1.axhline(0, color="black", lw=0.8, ls="--")
        ax1.set_title("Shear Force Diagram (SFD)", fontweight="bold")
        ax1.set_xlabel("x (m)"); ax1.set_ylabel("V (kN)")
        ax1.grid(True, ls=":", alpha=0.5)
        for xs in solver.reactions:
            ax1.axvline(xs, color="#888", lw=0.7, ls=":")

        ax2.plot(x, solver.M_arr / 1e3, color="#b71c1c", lw=2)
        ax2.fill_between(x, solver.M_arr / 1e3, alpha=0.25, color="#b71c1c")
        ax2.axhline(0, color="black", lw=0.8, ls="--")
        ax2.invert_yaxis()
        idx_m = int(np.argmax(np.abs(solver.M_arr)))
        ax2.annotate(
            f"M_max = {solver.max_moment/1e3:.2f} kN.m",
            xy=(x[idx_m], solver.M_arr[idx_m] / 1e3),
            color="#d84315", fontsize=9,
            xytext=(5, 5), textcoords="offset points",
        )
        ax2.set_title("Bending Moment Diagram (BMD)", fontweight="bold")
        ax2.set_xlabel("x (m)"); ax2.set_ylabel("M (kN.m)")
        ax2.grid(True, ls=":", alpha=0.5)

        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        return buf.read()

    def _render_deflection(self, solver: BeamSolver) -> bytes:
        matplotlib.use("Agg")
        fig, ax = plt.subplots(figsize=(13, 3.5))
        x = solver.x_arr
        ax.plot(x, solver.y_arr * 1000, color="#2e7d32", lw=2)
        ax.fill_between(x, solver.y_arr * 1000, alpha=0.2, color="#2e7d32")
        ax.axhline(0, color="black", lw=0.8, ls="--")
        idx_d = int(np.argmax(np.abs(solver.y_arr)))
        ax.annotate(
            f"delta_max = {solver.max_deflection*1000:.3f} mm",
            xy=(x[idx_d], solver.y_arr[idx_d] * 1000),
            color="#1b5e20", fontsize=9,
            xytext=(5, -12), textcoords="offset points",
        )
        ax.set_title("Elastic Curve (Deflection)", fontweight="bold")
        ax.set_xlabel("x (m)"); ax.set_ylabel("Deflection delta (mm)")
        ax.grid(True, ls=":", alpha=0.5)
        ax.invert_yaxis()
        plt.tight_layout()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        return buf.read()

    # ── FOOTER ────────────────────────────────────────────────────────────────

    def _footer(self, pdf: FPDF):
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(*self.GREY_TEXT)
        self._safe_multi_cell(
            pdf, 0, 5,
            "Note: Analysis based on Euler-Bernoulli beam theory with "
            "Macaulay's method. Multi-span reactions via compatibility "
            "matrix (Three-Moment framework). "
            "This report is auto-generated by Beam Industry Suite v7.0. "
            "Always verify critical designs with a licensed structural engineer."
        )
        pdf.set_text_color(*self.BLACK)


# ═════════════════════════════════════════════════════════════════════════════
#  CAD EXPORTER  (Feature 9)
# ═════════════════════════════════════════════════════════════════════════════

class CADExporter:
    """
    Exports beam geometry, loads, and elastic curve to a layered DXF file
    compatible with AutoCAD / CATIA / FreeCAD.

    Layers:
        BEAM_OUTLINE   — rectangular elevation profile
        NEUTRAL_AXIS   — beam centreline (dashed)
        SUPPORTS       — triangle symbols at each support
        LOADS          — force arrows and UDL/UVL bars
        DEFLECTION     — scaled elastic curve polyline
        ANNOTATIONS    — text labels and title block
    """

    def export(self, solver: BeamSolver, mat_name: str,
               out_dir: str = None) -> str:
        doc = ezdxf.new(dxfversion="R2010")
        for layer, color in [
            ("BEAM_OUTLINE", 2), ("NEUTRAL_AXIS", 3),
            ("SUPPORTS",     1), ("LOADS",        4),
            ("DEFLECTION",   5), ("ANNOTATIONS",  7),
        ]:
            doc.layers.new(layer, dxfattribs={"color": color})

        msp = doc.modelspace()
        L, b, h = solver.L, solver.b, solver.h
        y_bot, y_top = -h / 2.0, h / 2.0

        self._draw_beam(msp, L, y_bot, y_top)
        self._draw_supports(msp, solver, y_bot, h)
        self._draw_loads(msp, solver, y_top, h)
        self._draw_deflection(msp, solver, h)
        self._draw_title(msp, solver, mat_name, L, y_bot, h)

        if out_dir is None:
            out_dir = os.path.expanduser("~")
        filename = (
            f"BeamCAD_v5_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.dxf"
        )
        out_path = os.path.join(out_dir, filename)
        doc.saveas(out_path)
        return out_path

    def _draw_beam(self, msp, L, y_bot, y_top):
        msp.add_lwpolyline(
            [(0, y_bot), (L, y_bot), (L, y_top), (0, y_top), (0, y_bot)],
            close=True,
            dxfattribs={"layer": "BEAM_OUTLINE", "lineweight": 50})
        msp.add_line((0, 0), (L, 0),
                     dxfattribs={"layer": "NEUTRAL_AXIS", "linetype": "DASHED"})

    def _draw_supports(self, msp, solver, y_bot, h):
        support_h = h * 0.6
        for xs, R in solver.reactions.items():
            tri = [(xs, y_bot),
                   (xs - support_h * 0.5, y_bot - support_h),
                   (xs + support_h * 0.5, y_bot - support_h),
                   (xs, y_bot)]
            msp.add_lwpolyline(tri, dxfattribs={"layer": "SUPPORTS"})
            msp.add_text(
                f"R={R/1000:.2f}kN",
                dxfattribs={"layer": "ANNOTATIONS",
                            "height": h * 0.15,
                            "insert": (xs, y_bot - support_h - h * 0.18)})

    def _draw_loads(self, msp, solver, y_top, h):
        arrow_h = h * 0.8
        for ld in solver.loads:
            if ld["type"] == "point":
                a, P = ld["a"], ld["P"]
                msp.add_line((a, y_top + arrow_h), (a, y_top),
                             dxfattribs={"layer": "LOADS", "lineweight": 35})
                msp.add_text(f"P={P/1000:.1f}kN",
                             dxfattribs={"layer": "ANNOTATIONS",
                                         "height": h * 0.15,
                                         "insert": (a, y_top + arrow_h + h * 0.05)})
            elif ld["type"] == "udl":
                w, x1, x2 = ld["w"], ld["x1"], ld["x2"]
                msp.add_line((x1, y_top + arrow_h), (x2, y_top + arrow_h),
                             dxfattribs={"layer": "LOADS"})
                step = max((x2 - x1) / 8, 0.001)
                xi = x1
                while xi <= x2 + 1e-9:
                    msp.add_line((xi, y_top + arrow_h), (xi, y_top),
                                 dxfattribs={"layer": "LOADS"})
                    xi += step
                msp.add_text(f"w={w/1000:.1f}kN/m",
                             dxfattribs={"layer": "ANNOTATIONS",
                                         "height": h * 0.15,
                                         "insert": ((x1+x2)/2,
                                                    y_top + arrow_h + h*0.05)})
            elif ld["type"] == "uvl":
                w1, w2, x1, x2 = ld["w1"], ld["w2"], ld["x1"], ld["x2"]
                pts = np.linspace(x1, x2, 10)
                for xi in pts:
                    t = (xi - x1) / (x2 - x1) if x2 != x1 else 0
                    wi = w1 + t * (w2 - w1)
                    max_w = max(abs(w1), abs(w2)) or 1
                    h_arrow = arrow_h * abs(wi) / max_w
                    msp.add_line((xi, y_top + h_arrow), (xi, y_top),
                                 dxfattribs={"layer": "LOADS"})
                msp.add_text(f"UVL {w1/1000:.1f}->{w2/1000:.1f}kN/m",
                             dxfattribs={"layer": "ANNOTATIONS",
                                         "height": h * 0.15,
                                         "insert": ((x1+x2)/2,
                                                    y_top+arrow_h+h*0.05)})

    def _draw_deflection(self, msp, solver, h):
        if solver.max_deflection > 0:
            scale = (h * 1.5) / solver.max_deflection
            pts = [(float(solver.x_arr[i]), float(solver.y_arr[i] * scale))
                   for i in range(solver.n)]
            msp.add_lwpolyline(pts, dxfattribs={"layer": "DEFLECTION"})

    def _draw_title(self, msp, solver, mat_name, L, y_bot, h):
        support_h = h * 0.6
        msp.add_text(
            f"Beam Industry Suite v7.0  |  L={L:.2f}m  |  "
            f"b x h={solver.b*1000:.0f}x{solver.h*1000:.0f}mm  |  "
            f"{mat_name}  |  {datetime.datetime.now().strftime('%Y-%m-%d')}",
            dxfattribs={"layer": "ANNOTATIONS",
                        "height": h * 0.18,
                        "insert": (0, y_bot - support_h - h * 0.65)})


# ═════════════════════════════════════════════════════════════════════════════
#  MAIN APPLICATION CLASS  (Features 10, 11 + complete UI)
# ═════════════════════════════════════════════════════════════════════════════

class MainApplication:
    """
    Top-level application controller.
    Manages:
      • Login / Register screen (SQLite-backed)
      • Tabbed main workspace:
          Calculator | Load Manager | Supports | Section & Material |
          Dashboard  | Cost & Optimize | History
      • Unit system toggle (Metric <-> SI, Feature 11)
      • Real-time live dashboard (embedded Matplotlib, Feature 10)
      • All button callbacks delegating to engine classes
    """

    APP_TITLE = "Beam Industry Suite v7.0 — Complete UI Overhaul Edition"
    WIN_SIZE  = "860x980"

    def __init__(self):
        self.db       = Database()
        self.units    = UnitSystem(UnitSystem.METRIC)
        self.engine   = DesignEngine()
        self.pdf_rep  = PDFReporter()
        self.cad_exp  = CADExporter()
        self.cost_est = CostEstimator()
        self.mp_solver = MultiPhysicsSolver()

        # State
        self.current_user: str = None
        self._solver: BeamSolver = None
        self._check:  dict = None
        self._cost:   dict = None
        self._opt:    dict = None
        self._pending_loads: list = []   # staging list for multi-load
        self._int_supports:  list = []
        self._anim_running: bool = False
        self._anim_obj = None
        self._hist_check_vars: list = []   # v5.2: for comparison feature

        # Live-dashboard debounce timer handle
        self._live_timer = None

        self._build_app()

    # ─────────────────────────────────────────────────────────────────────────
    #  APP SKELETON
    # ─────────────────────────────────────────────────────────────────────────

    def _build_app(self):
        self.root = ctk.CTk()
        self.root.geometry(self.WIN_SIZE)
        self.root.title(self.APP_TITLE)
        self.root.resizable(True, True)
        self._build_login()
        self._build_main()

    def run(self):
        self.root.mainloop()

    # ─────────────────────────────────────────────────────────────────────────
    #  LOGIN SCREEN  (Feature 11)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_login(self):
        """
        v7.0 — Premium Login UI.
        • Vertical gradient Dark Navy (#0f172a) -> Deep Charcoal (#1e293b)
          simulated via a Canvas behind the CTkFrame.
        • Logo loaded from assets/logo.png (150x150), centered at top.
        • Rounded inputs with metallic-blue border (#4a9eff).
        • Hover FX on Login / Register via CTk hover_color.
        """
        import tkinter as tk

        # ── Gradient canvas background ────────────────────────────────────────
        self._login_canvas = tk.Canvas(
            self.root, highlightthickness=0, bd=0)
        self._login_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)

        def _draw_gradient(event=None):
            w = self.root.winfo_width()  or 860
            h = self.root.winfo_height() or 980
            self._login_canvas.delete("gradient")
            top_rgb    = (15,  23,  42)   # #0f172a
            bottom_rgb = (30,  41,  59)   # #1e293b
            steps = max(h, 2)
            for i in range(steps):
                t  = i / steps
                r  = int(top_rgb[0] + (bottom_rgb[0] - top_rgb[0]) * t)
                g  = int(top_rgb[1] + (bottom_rgb[1] - top_rgb[1]) * t)
                b  = int(top_rgb[2] + (bottom_rgb[2] - top_rgb[2]) * t)
                color = f"#{r:02x}{g:02x}{b:02x}"
                self._login_canvas.create_line(
                    0, i, w, i, fill=color, tags="gradient")

        self.root.bind("<Configure>", lambda e: _draw_gradient())
        _draw_gradient()

        # ── Transparent overlay frame for widgets ────────────────────────────
        self.login_frame = ctk.CTkFrame(
            self.root,
            fg_color="transparent",
            bg_color="transparent",
        )
        self.login_frame.place(relx=0.5, rely=0.5, anchor="center")

        # ── Logo ──────────────────────────────────────────────────────────────
        logo_path = get_resource_path(os.path.join("assets", "logo.png"))
        self._logo_photo = None
        try:
            from PIL import Image, ImageTk
            if os.path.exists(logo_path):
                img = Image.open(logo_path).resize(
                    (150, 150), Image.LANCZOS)
                self._logo_photo = ImageTk.PhotoImage(img)
                import tkinter as tk2
                logo_lbl = tk2.Label(
                    self.login_frame,
                    image=self._logo_photo,
                    bg="#0f172a",
                    bd=0)
                logo_lbl.pack(pady=(0, 6))
        except Exception:
            pass   # PIL not available or logo missing — skip silently

        # ── Title ─────────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self.login_frame,
            text="Beam Industry Suite",
            font=("Arial", 30, "bold"),
            text_color="#e2e8f0",
        ).pack(pady=(8, 0))

        ctk.CTkLabel(
            self.login_frame,
            text="v7.0  —  Industrial-Grade Beam Analysis & Design",
            font=("Arial", 12),
            text_color="#64748b",
        ).pack(pady=(0, 20))

        # ── Card container ────────────────────────────────────────────────────
        card = ctk.CTkFrame(
            self.login_frame,
            fg_color="#1e293b",
            corner_radius=16,
            border_width=1,
            border_color="#334155",
        )
        card.pack(padx=30, pady=10, ipadx=20, ipady=10)

        ctk.CTkLabel(card, text="Sign In", font=("Arial", 16, "bold"),
                     text_color="#94a3b8").pack(pady=(16, 4))

        # ── Username / Password — rounded, metallic-blue border ───────────────
        self.user_entry = ctk.CTkEntry(
            card,
            placeholder_text="  Username",
            width=320,
            height=42,
            corner_radius=10,
            border_width=2,
            border_color="#4a9eff",
            fg_color="#0f172a",
            text_color="#e2e8f0",
            placeholder_text_color="#475569",
            font=("Arial", 13),
        )
        self.user_entry.pack(pady=(8, 4), padx=20)

        self.pass_entry = ctk.CTkEntry(
            card,
            placeholder_text="  Password",
            show="*",
            width=320,
            height=42,
            corner_radius=10,
            border_width=2,
            border_color="#4a9eff",
            fg_color="#0f172a",
            text_color="#e2e8f0",
            placeholder_text_color="#475569",
            font=("Arial", 13),
        )
        self.pass_entry.pack(pady=(0, 8), padx=20)

        self.login_status = ctk.CTkLabel(
            card, text="", text_color="#ef9a9a", font=("Arial", 11))
        self.login_status.pack(pady=2)

        # ── Buttons with hover FX ─────────────────────────────────────────────
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(pady=(6, 16))

        ctk.CTkButton(
            btn_row,
            text="Login",
            command=self._login,
            width=148,
            height=40,
            corner_radius=10,
            font=("Arial", 13, "bold"),
            fg_color="#1d4ed8",          # rich blue
            hover_color="#3b82f6",       # lighter blue on hover
            text_color="white",
        ).pack(side="left", padx=6)

        ctk.CTkButton(
            btn_row,
            text="Register",
            command=self.handle_user_registration,
            width=148,
            height=40,
            corner_radius=10,
            font=("Arial", 13, "bold"),
            fg_color="#334155",          # slate dark
            hover_color="#475569",       # lighter slate on hover
            text_color="#cbd5e1",
        ).pack(side="left", padx=6)

        self.root.bind("<Return>", lambda e: self._login())

    def handle_user_registration(self):
        """Named explicitly to avoid clashing with Tkinter/CTk internal `_register` hooks."""
        u = self.user_entry.get().strip()
        p = self.pass_entry.get().strip()
        if not u or not p:
            self.login_status.configure(
                text="Username/password cannot be empty.")
            return
        if self.db.register_user(u, p):
            self.login_status.configure(
                text="Registered successfully. Please log in.",
                text_color="#a5d6a7")
        else:
            self.login_status.configure(
                text="Username already exists.", text_color="#ef9a9a")

    def _login(self):
        u = self.user_entry.get().strip()
        p = self.pass_entry.get().strip()
        if self.db.login_user(u, p):
            self.current_user = u
            # Hide login UI (gradient canvas + overlay frame)
            self._login_canvas.place_forget()
            self.login_frame.place_forget()
            self.root.unbind("<Configure>")
            self.main_frame.pack(fill="both", expand=True)
            self._refresh_history()
            self._update_unit_labels()
        else:
            self.login_status.configure(
                text="Invalid credentials.", text_color="#ef9a9a")

    # ─────────────────────────────────────────────────────────────────────────
    #  MAIN TABBED WORKSPACE
    # ─────────────────────────────────────────────────────────────────────────

    def _build_main(self):
        self.main_frame = ctk.CTkFrame(self.root)

        # Top bar
        top_bar = ctk.CTkFrame(self.main_frame, fg_color="#1a1a2e", height=44)
        top_bar.pack(fill="x", padx=0, pady=0)

        ctk.CTkLabel(top_bar, text="Beam Industry Suite v7.0",
                     font=("Arial", 15, "bold")).pack(
                         side="left", padx=14, pady=8)

        # Unit converter toggle (Feature 11)
        ctk.CTkLabel(top_bar, text="Unit System:",
                     font=("Arial", 11)).pack(side="right", padx=4, pady=8)
        self.unit_var = ctk.StringVar(value=UnitSystem.METRIC)
        ctk.CTkOptionMenu(
            top_bar,
            variable=self.unit_var,
            values=[UnitSystem.METRIC, UnitSystem.SI, UnitSystem.IMPERIAL],
            width=195,
            command=self._on_unit_change,
        ).pack(side="right", padx=8, pady=6)

        # Tabs
        self.tabs = ctk.CTkTabview(self.main_frame, width=840)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=6)
        for tab in ["Calculator", "Load Manager", "Supports",
                    "Section & Material", "Dashboard",
                    "Cost & Optimize", "Multi-Physics",
                    "Unit Converter", "History"]:
            self.tabs.add(tab)

        self._build_tab_calculator()
        self._build_tab_loads()
        self._build_tab_supports()
        self._build_tab_section_material()
        self._build_tab_dashboard()
        self._build_tab_cost()
        self._build_tab_multiphysics()
        self._build_tab_unit_converter()
        self._build_tab_history()

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 1 — CALCULATOR
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_calculator(self):
        tab = self.tabs.tab("Calculator")

        # Beam length
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=5)
        self._lbl_beam_len = ctk.CTkLabel(row, text="Beam Length L (mm):",
                                           width=230, anchor="w")
        self._lbl_beam_len.pack(side="left")
        self.entry_L = ctk.CTkEntry(row,
                                    placeholder_text="e.g. 10000", width=170)
        self.entry_L.pack(side="left")
        self.entry_L.bind("<KeyRelease>",
                          lambda e: self._schedule_live_update())

        # Solve button row
        btn_row = ctk.CTkFrame(tab, fg_color="transparent")
        btn_row.pack(pady=8)
        ctk.CTkButton(btn_row, text="Solve",
                      command=self._solve, width=120,
                      fg_color="#1565c0",
                      hover_color="#1976d2").pack(side="left", padx=4)
        ctk.CTkButton(btn_row, text="SFD / BMD",
                      command=self._popup_sfd_bmd,
                      width=110).pack(side="left", padx=4)
        ctk.CTkButton(btn_row, text="3D Stress Map",
                      command=self._show_3d,
                      width=120).pack(side="left", padx=4)
        ctk.CTkButton(btn_row, text="Save",
                      command=self._save_to_db, width=80,
                      fg_color="#2e7d32",
                      hover_color="#388e3c").pack(side="left", padx=4)
        ctk.CTkButton(btn_row, text="PDF Report",
                      command=self._export_pdf, width=100,
                      fg_color="#1565c0",
                      hover_color="#1976d2").pack(side="left", padx=4)
        ctk.CTkButton(btn_row, text="DXF Export",
                      command=self._export_dxf, width=100,
                      fg_color="#4a148c",
                      hover_color="#6a1b9a").pack(side="left", padx=4)

        # Result display
        res_box = ctk.CTkFrame(tab, fg_color="#1e1e2e", corner_radius=8)
        res_box.pack(fill="x", padx=20, pady=6)
        ctk.CTkLabel(res_box, text="Analysis Results",
                     font=("Arial", 12, "bold")).pack(pady=6)
        self.result_label = ctk.CTkLabel(
            res_box,
            text="No results yet. Define loads and press Solve.",
            font=("Courier", 11), justify="left", wraplength=740)
        self.result_label.pack(padx=12, pady=6)

        # Design badge
        self.design_badge = ctk.CTkLabel(
            tab, text="", font=("Arial", 14, "bold"),
            width=600, height=38, corner_radius=8)
        self.design_badge.pack(pady=4)

        # Optimization suggestion
        self.opt_label = ctk.CTkLabel(
            tab, text="", font=("Arial", 11),
            text_color="#ffcc80", wraplength=740, justify="left")
        self.opt_label.pack(pady=2, padx=20)

        # Status / save confirmation
        self.save_label = ctk.CTkLabel(tab, text="", text_color="#a5d6a7")
        self.save_label.pack()

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 2 — LOAD MANAGER  (Feature 2 — Multi-load superposition)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_loads(self):
        tab = self.tabs.tab("Load Manager")
        ctk.CTkLabel(tab, text="Multi-Load Superposition Manager",
                     font=("Arial", 16, "bold")).pack(pady=10)
        ctk.CTkLabel(tab,
                     text="Add multiple loads of different types. "
                          "All are superimposed via Macaulay's method.",
                     text_color="gray",
                     font=("Arial", 11)).pack(pady=2)

        # Load type selector
        type_row = ctk.CTkFrame(tab, fg_color="transparent")
        type_row.pack(fill="x", padx=20, pady=6)
        ctk.CTkLabel(type_row, text="Load Type:",
                     width=160, anchor="w").pack(side="left")
        self.load_type_var = ctk.StringVar(value="Point Load")
        ctk.CTkOptionMenu(
            type_row, variable=self.load_type_var,
            values=["Point Load", "UDL", "UVL", "External Moment"],
            width=200,
            command=lambda _: self._toggle_load_inputs(),
        ).pack(side="left")

        # Dynamic input panels
        self.load_dyn_frame = ctk.CTkFrame(tab, fg_color="#1e1e2e",
                                            corner_radius=8)
        self.load_dyn_frame.pack(fill="x", padx=20, pady=4)

        self.pl_frame  = ctk.CTkFrame(self.load_dyn_frame,
                                       fg_color="transparent")
        self.entry_P   = self._make_row(self.pl_frame, "Load P:",
                                        "e.g. 50")
        self.entry_a   = self._make_row(self.pl_frame,
                                        "Position a from left:", "e.g. 4")

        self.udl_frame = ctk.CTkFrame(self.load_dyn_frame,
                                       fg_color="transparent")
        self.entry_w   = self._make_row(self.udl_frame, "Intensity w:",
                                        "e.g. 20")
        self.entry_x1  = self._make_row(self.udl_frame, "Start x1:",
                                        "e.g. 2")
        self.entry_x2  = self._make_row(self.udl_frame, "End x2:",
                                        "e.g. 8")

        self.uvl_frame = ctk.CTkFrame(self.load_dyn_frame,
                                       fg_color="transparent")
        self.entry_w1  = self._make_row(self.uvl_frame,
                                        "Intensity w1 at x1:", "e.g. 0")
        self.entry_w2  = self._make_row(self.uvl_frame,
                                        "Intensity w2 at x2:", "e.g. 30")
        self.entry_ux1 = self._make_row(self.uvl_frame, "Start x1:",
                                        "e.g. 0")
        self.entry_ux2 = self._make_row(self.uvl_frame, "End x2:",
                                        "e.g. 10")

        # ── v5.2: External Moment input panel ────────────────────────────────
        self.mom_frame  = ctk.CTkFrame(self.load_dyn_frame,
                                        fg_color="transparent")
        ctk.CTkLabel(self.mom_frame,
                     text="  Positive = sagging (clockwise); negative = hogging",
                     font=("Arial", 10), text_color="gray").pack(anchor="w",
                                                                  padx=10)
        self.entry_M    = self._make_row(self.mom_frame, "Moment M (kN.m):",
                                         "e.g. 25")
        self.entry_Ma   = self._make_row(self.mom_frame,
                                          "Position a from left:", "e.g. 5")

        self._toggle_load_inputs()

        # Add / clear buttons
        lbtn_row = ctk.CTkFrame(tab, fg_color="transparent")
        lbtn_row.pack(pady=6)
        ctk.CTkButton(lbtn_row, text="+ Add Load",
                      command=self._add_load,
                      width=150).pack(side="left", padx=6)
        ctk.CTkButton(lbtn_row, text="Clear All Loads",
                      command=self._clear_loads, width=140,
                      fg_color="#555",
                      hover_color="#777").pack(side="left", padx=6)

        self.load_status = ctk.CTkLabel(tab, text="", text_color="#a5d6a7")
        self.load_status.pack()

        self.load_scroll = ctk.CTkScrollableFrame(
            tab, height=220, label_text="Staged Loads (pending solve)")
        self.load_scroll.pack(fill="x", padx=20, pady=4)
        self._load_list_widgets: list = []

    def _make_row(self, parent, label, placeholder) -> ctk.CTkEntry:
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(
            f,
            text=f"{label} ({self.units.len_label}/{self.units.force_label}):",
            width=280, anchor="w",
        ).pack(side="left")
        e = ctk.CTkEntry(f, placeholder_text=placeholder, width=160)
        e.pack(side="left")
        return e

    def _toggle_load_inputs(self):
        for f in (self.pl_frame, self.udl_frame, self.uvl_frame,
                  self.mom_frame):
            f.pack_forget()
        sel = self.load_type_var.get()
        if sel == "Point Load":
            self.pl_frame.pack(fill="x")
        elif sel == "UDL":
            self.udl_frame.pack(fill="x")
        elif sel == "UVL":
            self.uvl_frame.pack(fill="x")
        else:   # External Moment
            self.mom_frame.pack(fill="x")

    def _add_load(self):
        try:
            sel = self.load_type_var.get()
            if sel == "Point Load":
                P_ui = float(self.entry_P.get())
                a_ui = float(self.entry_a.get())
                P = self.units.to_si_force(P_ui)
                a = self.units.to_si_length(a_ui)
                self._pending_loads.append(
                    {"type": "point", "P": P, "a": a,
                     "label": (f"Point {P_ui} {self.units.force_label}"
                               f" @ {a_ui} {self.units.len_label}")})
            elif sel == "UDL":
                w_ui  = float(self.entry_w.get())
                x1_ui = float(self.entry_x1.get())
                x2_ui = float(self.entry_x2.get())
                w  = self.units.to_si_udl(w_ui)
                x1 = self.units.to_si_length(x1_ui)
                x2 = self.units.to_si_length(x2_ui)
                self._pending_loads.append(
                    {"type": "udl", "w": w, "x1": x1, "x2": x2,
                     "label": (f"UDL {w_ui} {self.units.udl_label}"
                               f" [{x1_ui}-{x2_ui}] {self.units.len_label}")})
            elif sel == "UVL":
                w1_ui  = float(self.entry_w1.get())
                w2_ui  = float(self.entry_w2.get())
                ux1_ui = float(self.entry_ux1.get())
                ux2_ui = float(self.entry_ux2.get())
                w1 = self.units.to_si_udl(w1_ui)
                w2 = self.units.to_si_udl(w2_ui)
                x1 = self.units.to_si_length(ux1_ui)
                x2 = self.units.to_si_length(ux2_ui)
                self._pending_loads.append(
                    {"type": "uvl", "w1": w1, "w2": w2, "x1": x1, "x2": x2,
                     "label": (f"UVL {w1_ui}->{w2_ui} {self.units.udl_label}"
                               f" [{ux1_ui}-{ux2_ui}] {self.units.len_label}")})
            elif sel == "External Moment":
                # v5.2: moment entered in kN.m regardless of unit system
                M_knm = float(self.entry_M.get())
                a_ui  = float(self.entry_Ma.get())
                M_Nm  = M_knm * 1e3               # convert kN.m -> N.m
                a     = self.units.to_si_length(a_ui)
                self._pending_loads.append(
                    {"type": "moment", "M": M_Nm, "a": a,
                     "label": (f"Moment {M_knm:+.2f} kN.m"
                               f" @ {a_ui} {self.units.len_label}")})

            self.load_status.configure(
                text=f"Load added ({len(self._pending_loads)} total)",
                text_color="#a5d6a7")
            self._refresh_load_list()
        except Exception as e:
            self.load_status.configure(text=f"Error: {e}",
                                       text_color="#ef9a9a")

    def _clear_loads(self):
        self._pending_loads.clear()
        self.load_status.configure(text="All loads cleared.",
                                   text_color="gray")
        self._refresh_load_list()

    def _refresh_load_list(self):
        for w in self._load_list_widgets:
            w.destroy()
        self._load_list_widgets.clear()
        if not self._pending_loads:
            lbl = ctk.CTkLabel(self.load_scroll,
                               text="No loads staged yet.",
                               text_color="gray")
            lbl.pack()
            self._load_list_widgets.append(lbl)
            return
        for i, ld in enumerate(self._pending_loads):
            row_f = ctk.CTkFrame(self.load_scroll, fg_color="transparent")
            row_f.pack(fill="x", pady=2)
            ctk.CTkLabel(row_f,
                         text=f"  {i+1}. {ld['label']}",
                         font=("Arial", 10),
                         anchor="w").pack(side="left", fill="x", expand=True)
            def mk_rm(idx=i):
                def _rm():
                    self._pending_loads.pop(idx)
                    self._refresh_load_list()
                return _rm
            ctk.CTkButton(row_f, text="X", command=mk_rm(),
                          width=32, height=22,
                          fg_color="#c62828",
                          hover_color="#e53935").pack(side="right", padx=4)
            self._load_list_widgets.append(row_f)

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 3 — SUPPORTS  (Feature 3 — Continuous Beam)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_supports(self):
        tab = self.tabs.tab("Supports")
        ctk.CTkLabel(tab, text="Intermediate & Inclined Supports  (v7.0)",
                     font=("Arial", 16, "bold")).pack(pady=10)
        ctk.CTkLabel(
            tab,
            text=("Add intermediate pin/roller supports for Three-Moment "
                  "equation analysis. End supports at x=0 and x=L are "
                  "always included."),
            text_color="gray", font=("Arial", 11),
            wraplength=700).pack(pady=3)

        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=6)
        self._lbl_sup = ctk.CTkLabel(row, text="Support position (mm):",
                                      width=230, anchor="w")
        self._lbl_sup.pack(side="left")
        self.entry_sup = ctk.CTkEntry(row, placeholder_text="e.g. 5000",
                                      width=160)
        self.entry_sup.pack(side="left")

        sup_btn_row = ctk.CTkFrame(tab, fg_color="transparent")
        sup_btn_row.pack(pady=5)
        ctk.CTkButton(sup_btn_row, text="Add Vertical Support",
                      command=self._add_support,
                      width=160).pack(side="left", padx=6)
        ctk.CTkButton(sup_btn_row, text="Clear All",
                      command=self._clear_supports, width=110,
                      fg_color="#555",
                      hover_color="#777").pack(side="left", padx=6)

        self.sup_status = ctk.CTkLabel(tab, text="", text_color="#a5d6a7")
        self.sup_status.pack()

        # ── v5.2: Inclined support resolver ──────────────────────────────────
        inc_box = ctk.CTkFrame(tab, fg_color="#1a1a2e", corner_radius=8)
        inc_box.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(inc_box,
                     text="Inclined Support Reaction Resolver  (v7.0)",
                     font=("Arial", 12, "bold"),
                     text_color="#ffcc80").pack(anchor="w", padx=12, pady=6)
        ctk.CTkLabel(inc_box,
                     text=("Enter total reaction magnitude R and angle theta "
                           "from vertical. Resolves into horizontal (Rx) and "
                           "vertical (Ry) components:  "
                           "Rx = R·sin(theta),  Ry = R·cos(theta)."),
                     text_color="gray", font=("Arial", 10),
                     wraplength=680).pack(anchor="w", padx=12)

        inc_r1 = ctk.CTkFrame(inc_box, fg_color="transparent")
        inc_r1.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(inc_r1, text="Total Reaction R (kN):",
                     width=240, anchor="w").pack(side="left")
        self.entry_R_inc = ctk.CTkEntry(inc_r1,
                                         placeholder_text="e.g. 120", width=140)
        self.entry_R_inc.pack(side="left")

        inc_r2 = ctk.CTkFrame(inc_box, fg_color="transparent")
        inc_r2.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(inc_r2, text="Angle theta from vertical (deg):",
                     width=240, anchor="w").pack(side="left")
        self.entry_theta_inc = ctk.CTkEntry(inc_r2,
                                             placeholder_text="e.g. 30",
                                             width=140)
        self.entry_theta_inc.pack(side="left")

        inc_r3 = ctk.CTkFrame(inc_box, fg_color="transparent")
        inc_r3.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(inc_r3, text="Support label / tag:",
                     width=240, anchor="w").pack(side="left")
        self.entry_inc_label = ctk.CTkEntry(inc_r3,
                                             placeholder_text="e.g. Support B",
                                             width=140)
        self.entry_inc_label.pack(side="left")

        ctk.CTkButton(inc_box, text="Resolve Reaction Components",
                      command=self._resolve_inclined,
                      width=230, fg_color="#4a148c",
                      hover_color="#6a1b9a").pack(pady=6)
        self.inc_result_lbl = ctk.CTkLabel(
            inc_box, text="", font=("Courier", 11),
            text_color="#f3e5f5", justify="left")
        self.inc_result_lbl.pack(padx=12, pady=(0, 10))

        self.sup_scroll = ctk.CTkScrollableFrame(
            tab, height=140, label_text="Intermediate Vertical Supports")
        self.sup_scroll.pack(fill="x", padx=20, pady=4)
        self._sup_list_widgets: list = []
        self._refresh_sup_list()

    def _resolve_inclined(self):
        """v5.2 — Resolve an inclined support reaction into Rx and Ry."""
        try:
            R         = float(self.entry_R_inc.get())
            theta     = float(self.entry_theta_inc.get())
            tag       = self.entry_inc_label.get().strip() or "Support"
            theta_rad = math.radians(theta)
            Rx = R * math.sin(theta_rad)
            Ry = R * math.cos(theta_rad)
            note = ""
            if theta > 45:
                note = "\n  [!] theta > 45 deg — horizontal component dominates"
            elif theta == 0:
                note = "\n  [i] Perfectly vertical support: Rx = 0"
            elif theta == 90:
                note = "\n  [i] Perfectly horizontal support: Ry = 0"
            self.inc_result_lbl.configure(text=(
                f"  {tag}  |  R = {R:.3f} kN  |  theta = {theta:.2f} deg\n"
                f"  Rx (horizontal) = {Rx:+.4f} kN\n"
                f"  Ry (vertical)   = {Ry:+.4f} kN\n"
                f"  Verification:  sqrt(Rx^2 + Ry^2) = "
                f"{math.sqrt(Rx**2 + Ry**2):.4f} kN{note}"
            ), text_color="#f3e5f5")
        except Exception as e:
            self.inc_result_lbl.configure(
                text=f"  Error: {e}", text_color="#ef9a9a")

    def _add_support(self):
        try:
            xs_ui = float(self.entry_sup.get())
            xs = self.units.to_si_length(xs_ui)
            self._int_supports.append(xs)
            self._int_supports.sort()
            self.entry_sup.delete(0, "end")
            self.sup_status.configure(
                text=f"Support added @ {xs_ui} {self.units.len_label}",
                text_color="#a5d6a7")
            self._refresh_sup_list()
        except Exception as e:
            self.sup_status.configure(text=f"Error: {e}",
                                      text_color="#ef9a9a")

    def _clear_supports(self):
        self._int_supports.clear()
        self.sup_status.configure(text="Supports cleared.",
                                  text_color="gray")
        self._refresh_sup_list()

    def _refresh_sup_list(self):
        for w in self._sup_list_widgets:
            w.destroy()
        self._sup_list_widgets.clear()
        if not self._int_supports:
            lbl = ctk.CTkLabel(self.sup_scroll,
                               text="No intermediate supports.",
                               text_color="gray")
            lbl.pack()
            self._sup_list_widgets.append(lbl)
            return
        for i, xs in enumerate(self._int_supports):
            row_f = ctk.CTkFrame(self.sup_scroll, fg_color="transparent")
            row_f.pack(fill="x", pady=2)
            xs_ui = self.units.from_si_length(xs)
            ctk.CTkLabel(
                row_f,
                text=(f"  Support {i+1}: x = {xs_ui:.2f} "
                      f"{self.units.len_label} (= {xs:.4f} m)"),
                font=("Arial", 10),
                anchor="w").pack(side="left", fill="x", expand=True)
            def mk_rm(x=xs):
                def _rm():
                    if x in self._int_supports:
                        self._int_supports.remove(x)
                    self._refresh_sup_list()
                return _rm
            ctk.CTkButton(row_f, text="X", command=mk_rm(),
                          width=32, height=22,
                          fg_color="#c62828",
                          hover_color="#e53935").pack(side="right", padx=4)
            self._sup_list_widgets.append(row_f)

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 4 — SECTION & MATERIAL  (Features 4)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_section_material(self):
        tab = self.tabs.tab("Section & Material")
        ctk.CTkLabel(tab, text="Cross-Section & Material Library",
                     font=("Arial", 16, "bold")).pack(pady=10)

        # ── IS-Code Section Library (v4.5) ────────────────────────────────────
        is_box = ctk.CTkFrame(tab, fg_color="#1e1e2e", corner_radius=8)
        is_box.pack(fill="x", padx=20, pady=6)
        ctk.CTkLabel(is_box,
                     text="IS-Code Section Library  (IS 808:1989)",
                     font=("Arial", 12, "bold")).pack(pady=6)

        # Search / filter row
        search_row = ctk.CTkFrame(is_box, fg_color="transparent")
        search_row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(search_row, text="Search:", width=80,
                     anchor="w").pack(side="left")
        self._is_search_var = ctk.StringVar()
        self._is_search_entry = ctk.CTkEntry(
            search_row, textvariable=self._is_search_var,
            placeholder_text="e.g. ISMB 200, ISLC", width=200)
        self._is_search_entry.pack(side="left", padx=4)
        self._is_search_var.trace_add("write",
                                      lambda *_: self._filter_is_sections())

        # Dropdown (filtered)
        sel_row = ctk.CTkFrame(is_box, fg_color="transparent")
        sel_row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(sel_row, text="Section:", width=80,
                     anchor="w").pack(side="left")
        self._is_sec_var = ctk.StringVar(value="(None — manual entry)")
        self._is_sec_menu = ctk.CTkOptionMenu(
            sel_row,
            variable=self._is_sec_var,
            values=IS_SECTION_NAMES,
            width=280,
            command=lambda _: self._apply_is_section(),
        )
        self._is_sec_menu.pack(side="left", padx=4)

        # Auto-fill info display
        self._is_info_lbl = ctk.CTkLabel(
            is_box, text="", font=("Arial", 11),
            text_color="#80cbc4", justify="left")
        self._is_info_lbl.pack(pady=4)

        # Section
        sec_box = ctk.CTkFrame(tab, fg_color="#1e1e2e", corner_radius=8)
        sec_box.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(sec_box, text="Rectangular Cross-Section",
                     font=("Arial", 12, "bold")).pack(pady=6)

        row_b = ctk.CTkFrame(sec_box, fg_color="transparent")
        row_b.pack(fill="x", padx=12, pady=3)
        self._lbl_b = ctk.CTkLabel(row_b, text="Breadth b (mm):",
                                    width=230, anchor="w")
        self._lbl_b.pack(side="left")
        self.entry_b = ctk.CTkEntry(row_b, placeholder_text="e.g. 200",
                                    width=160)
        self.entry_b.pack(side="left")
        self.entry_b.insert(0, "200")
        self.entry_b.bind("<KeyRelease>",
                          lambda e: self._schedule_live_update())

        row_h = ctk.CTkFrame(sec_box, fg_color="transparent")
        row_h.pack(fill="x", padx=12, pady=3)
        self._lbl_h = ctk.CTkLabel(row_h, text="Height h (mm):",
                                    width=230, anchor="w")
        self._lbl_h.pack(side="left")
        self.entry_h = ctk.CTkEntry(row_h, placeholder_text="e.g. 400",
                                    width=160)
        self.entry_h.pack(side="left")
        self.entry_h.insert(0, "400")
        self.entry_h.bind("<KeyRelease>",
                          lambda e: self._schedule_live_update())

        # Material library
        mat_box = ctk.CTkFrame(tab, fg_color="#1e1e2e", corner_radius=8)
        mat_box.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(mat_box, text="Material Library  (SQLite-Backed)",
                     font=("Arial", 12, "bold")).pack(pady=6)

        row_m = ctk.CTkFrame(mat_box, fg_color="transparent")
        row_m.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(row_m, text="Material:", width=200,
                     anchor="w").pack(side="left")
        self.material_var = ctk.StringVar(value="Mild Steel")
        self.mat_menu = ctk.CTkOptionMenu(
            row_m, variable=self.material_var,
            values=self.db.get_material_names(),
            width=250,
            command=lambda _: self._update_mat_display())
        self.mat_menu.pack(side="left")

        self.mat_display = ctk.CTkLabel(mat_box, text="",
                                         font=("Arial", 11), justify="left")
        self.mat_display.pack(pady=6)
        self._update_mat_display()

        # Factor of Safety
        fos_box = ctk.CTkFrame(tab, fg_color="#1e1e2e", corner_radius=8)
        fos_box.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(fos_box, text="Design Parameters",
                     font=("Arial", 12, "bold")).pack(pady=6)
        row_f = ctk.CTkFrame(fos_box, fg_color="transparent")
        row_f.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(row_f, text="Factor of Safety (FoS):",
                     width=230, anchor="w").pack(side="left")
        self.entry_fos = ctk.CTkEntry(row_f, placeholder_text="e.g. 1.5",
                                      width=120)
        self.entry_fos.pack(side="left")
        self.entry_fos.insert(0, "1.5")

    def _update_mat_display(self):
        m = self.db.get_material(self.material_var.get())
        alpha = m.get("alpha_per_C", 12e-6)
        self.mat_display.configure(
            text=(f"E = {m['E_GPa']} GPa  |  f_y = {m['yield_MPa']} MPa  |  "
                  f"rho = {m['density_kgm3']} kg/m3  |  "
                  f"Price = ${m['price_per_kg']:.2f}/kg  |  "
                  f"alpha = {alpha:.2e} /degC"))

    # ── IS-Code Section Library helpers (v4.5) ────────────────────────────────

    def _filter_is_sections(self):
        """Re-populate the IS section dropdown based on the search box text."""
        query = self._is_search_var.get().strip().upper()
        if not query:
            filtered = IS_SECTION_NAMES
        else:
            filtered = ["(None — manual entry)"] + [
                n for n in IS_SECTION_NAMES[1:]
                if query in n.upper()
            ]
        if not filtered:
            filtered = ["(None — manual entry)"]
        self._is_sec_menu.configure(values=filtered)
        # Reset selection to first match
        first = filtered[0]
        self._is_sec_var.set(first)
        self._apply_is_section()

    def _apply_is_section(self):
        """
        When a named IS section is chosen:
          • Convert I (cm^4) -> m^4, compute equivalent rectangular h keeping b.
          • Write back b and h into entry_b / entry_h fields.
          • Display I, A, d info.
        If '(None — manual entry)' chosen, clear the info label only.
        """
        sec_name = self._is_sec_var.get()
        if sec_name == "(None — manual entry)" or sec_name not in IS_SECTIONS:
            self._is_info_lbl.configure(text="")
            return

        I_cm4, A_cm2, d_mm = IS_SECTIONS[sec_name]
        I_m4 = I_cm4 * 1e-8
        A_m2 = A_cm2 * 1e-4

        # Represent as a rectangular section with the same I and A.
        # h = d_mm (use the standard depth), b = A / h
        h_m = d_mm / 1000.0
        b_m = A_m2 / h_m if h_m > 0 else 0.10

        # Write into existing b/h entry fields (convert to display units)
        b_disp = self.units.from_si_section(b_m)
        h_disp = self.units.from_si_section(h_m)
        for entry, val in ((self.entry_b, b_disp), (self.entry_h, h_disp)):
            entry.delete(0, "end")
            entry.insert(0, f"{val:.2f}")

        self._is_info_lbl.configure(
            text=(
                f"  {sec_name}  |  "
                f"I = {I_cm4:.1f} cm4  |  "
                f"A = {A_cm2:.2f} cm2  |  "
                f"d = {d_mm} mm  |  "
                f"b_eff = {b_m*1000:.1f} mm  "
                f"(rectangular equivalent, same A & d)"
            )
        )

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 5 — LIVE DASHBOARD  (Feature 10)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_dashboard(self):
        tab = self.tabs.tab("Dashboard")
        ctk.CTkLabel(tab, text="Interactive Live Dashboard",
                     font=("Arial", 16, "bold")).pack(pady=6)
        ctk.CTkLabel(tab,
                     text="SFD, BMD, and Elastic Curve update automatically "
                          "as inputs change.",
                     text_color="gray", font=("Arial", 11)).pack(pady=2)

        # Matplotlib figure embedded in CTk
        self.dash_fig, (self.dash_ax1, self.dash_ax2, self.dash_ax3) = \
            plt.subplots(3, 1, figsize=(8, 8), facecolor="#1c1c1e")
        for ax in (self.dash_ax1, self.dash_ax2, self.dash_ax3):
            ax.set_facecolor("#2c2c2e")
            ax.tick_params(colors="white", labelsize=8)
            for spine in ax.spines.values():
                spine.set_edgecolor("#444")
        self.dash_ax1.set_title("Shear Force Diagram (SFD)",
                                 color="white", fontsize=10)
        self.dash_ax2.set_title("Bending Moment Diagram (BMD)",
                                 color="white", fontsize=10)
        self.dash_ax3.set_title("Elastic Curve (Deflection)",
                                 color="white", fontsize=10)

        self.dash_canvas = FigureCanvasTkAgg(self.dash_fig, master=tab)
        self.dash_canvas.get_tk_widget().pack(fill="both", expand=True,
                                               padx=8, pady=4)

        # Button row
        btn_row = ctk.CTkFrame(tab, fg_color="transparent")
        btn_row.pack(pady=6)
        ctk.CTkButton(btn_row, text="Refresh Dashboard",
                      command=self._update_dashboard,
                      width=200).pack(side="left", padx=6)
        self._anim_running = False
        self._anim_obj = None
        self._anim_btn = ctk.CTkButton(
            btn_row, text="Animate Deflection",
            command=self._toggle_animation,
            width=200, fg_color="#4a148c",
            hover_color="#6a1b9a")
        self._anim_btn.pack(side="left", padx=6)

    def _update_dashboard(self):
        """Redraw the embedded SFD/BMD/deflection plots from the last solve."""
        if self._solver is None:
            return
        s = self._solver
        x = s.x_arr

        for ax in (self.dash_ax1, self.dash_ax2, self.dash_ax3):
            ax.cla()
            ax.set_facecolor("#2c2c2e")
            ax.tick_params(colors="white", labelsize=8)
            for spine in ax.spines.values():
                spine.set_edgecolor("#444")

        # SFD
        self.dash_ax1.plot(x, s.V_arr / 1e3, color="#4fc3f7", lw=1.8)
        self.dash_ax1.fill_between(x, s.V_arr / 1e3, alpha=0.25,
                                    color="#4fc3f7")
        self.dash_ax1.axhline(0, color="white", lw=0.7, ls="--")
        self.dash_ax1.set_ylabel("V (kN)", color="white", fontsize=8)
        self.dash_ax1.set_title("Shear Force Diagram (SFD)",
                                 color="white", fontsize=10)
        self.dash_ax1.grid(True, color="#333", ls=":")
        for xs in s.reactions:
            self.dash_ax1.axvline(xs, color="#aaa", lw=0.6, ls=":")

        # BMD (inverted for hogging convention)
        self.dash_ax2.plot(x, s.M_arr / 1e3, color="#ef9a9a", lw=1.8)
        self.dash_ax2.fill_between(x, s.M_arr / 1e3, alpha=0.25,
                                    color="#ef9a9a")
        self.dash_ax2.axhline(0, color="white", lw=0.7, ls="--")
        self.dash_ax2.invert_yaxis()
        idx_m = int(np.argmax(np.abs(s.M_arr)))
        self.dash_ax2.annotate(
            f"M_max={s.max_moment/1e3:.2f}kN.m",
            xy=(x[idx_m], s.M_arr[idx_m] / 1e3),
            color="#ffcc80", fontsize=8)
        self.dash_ax2.set_ylabel("M (kN.m)", color="white", fontsize=8)
        self.dash_ax2.set_title("Bending Moment Diagram (BMD)",
                                 color="white", fontsize=10)
        self.dash_ax2.grid(True, color="#333", ls=":")

        # Elastic curve
        self.dash_ax3.plot(x, s.y_arr * 1000, color="#a5d6a7", lw=1.8)
        self.dash_ax3.fill_between(x, s.y_arr * 1000, alpha=0.2,
                                    color="#a5d6a7")
        self.dash_ax3.axhline(0, color="white", lw=0.7, ls="--")
        self.dash_ax3.invert_yaxis()
        self.dash_ax3.set_ylabel("delta (mm)", color="white", fontsize=8)
        self.dash_ax3.set_xlabel("x (m)", color="white", fontsize=8)
        self.dash_ax3.set_title("Elastic Curve (Deflection)",
                                 color="white", fontsize=10)
        self.dash_ax3.grid(True, color="#333", ls=":")

        self.dash_fig.tight_layout(pad=1.5)
        self.dash_canvas.draw()

    def _toggle_animation(self):
        """Start or stop the deflection animation in the Dashboard."""
        if self._solver is None:
            messagebox.showinfo("Info", "Run a calculation first.")
            return

        if self._anim_running:
            # Stop animation
            self._anim_running = False
            self._anim_btn.configure(text="Animate Deflection",
                                     fg_color="#4a148c")
            self._update_dashboard()   # restore static view
        else:
            # Start animation
            self._anim_running = True
            self._anim_btn.configure(text="Stop Animation",
                                     fg_color="#b71c1c")
            self._run_deflection_animation()

    def _run_deflection_animation(self):
        """
        Animate deflection from 0 -> max over 40 frames, then reverse.
        Driven by repeated root.after() calls (no blocking FuncAnimation).
        """
        if not self._anim_running or self._solver is None:
            return

        s   = self._solver
        x   = s.x_arr
        N_FRAMES = 40

        # Build frame sequence: 0->1->0 (ping-pong)
        if not hasattr(self, "_anim_frame_idx"):
            self._anim_frame_idx   = 0
            self._anim_ping_pong   = list(range(N_FRAMES + 1)) + \
                                     list(range(N_FRAMES - 1, -1, -1))

        seq   = self._anim_ping_pong
        frac  = seq[self._anim_frame_idx % len(seq)] / N_FRAMES

        # Redraw only the deflection subplot
        ax = self.dash_ax3
        ax.cla()
        ax.set_facecolor("#2c2c2e")
        ax.tick_params(colors="white", labelsize=8)
        for spine in ax.spines.values():
            spine.set_edgecolor("#444")

        y_anim = s.y_arr * frac
        ax.plot(x, y_anim * 1000, color="#a5d6a7", lw=2)
        ax.fill_between(x, y_anim * 1000, alpha=0.2, color="#a5d6a7")
        ax.axhline(0, color="white", lw=0.7, ls="--")
        ax.invert_yaxis()
        ax.set_ylabel("delta (mm)", color="white", fontsize=8)
        ax.set_xlabel("x (m)", color="white", fontsize=8)
        ax.set_title(
            f"Elastic Curve — Animating  [{frac*100:.0f}% of max "
            f"{s.max_deflection*1000:.2f} mm]",
            color="#ffcc80", fontsize=9)
        ax.grid(True, color="#333", ls=":")

        self.dash_fig.tight_layout(pad=1.5)
        self.dash_canvas.draw()

        self._anim_frame_idx += 1
        if self._anim_running:
            self.root.after(40, self._run_deflection_animation)
        else:
            # Clean up index on stop
            if hasattr(self, "_anim_frame_idx"):
                del self._anim_frame_idx

    def _schedule_live_update(self):
        """Debounce: auto-solve + dashboard update 800 ms after last keystroke."""
        if self._live_timer is not None:
            self.root.after_cancel(self._live_timer)
        self._live_timer = self.root.after(800, self._live_solve)

    def _live_solve(self):
        """Silent background re-solve and dashboard refresh."""
        try:
            self._solve(silent=True)
            self._update_dashboard()
        except Exception:
            pass  # Silently ignore incomplete inputs during live typing

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 6 — COST & OPTIMIZATION  (Features 6, 7)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_cost(self):
        tab = self.tabs.tab("Cost & Optimize")
        ctk.CTkLabel(tab, text="Cost, Carbon & AI IS-Code Optimizer  (v7.0)",
                     font=("Arial", 16, "bold")).pack(pady=10)

        ctk.CTkButton(tab, text="Run Full Analysis",
                      command=self._run_cost_analysis,
                      width=220,
                      fg_color="#1565c0").pack(pady=8)

        self.cost_display = ctk.CTkTextbox(tab, height=160,
                                            font=("Courier", 11))
        self.cost_display.pack(fill="x", padx=20, pady=4)
        self.cost_display.insert(
            "1.0", "Run a calculation first, then click Run Full Analysis.")
        self.cost_display.configure(state="disabled")

        ctk.CTkLabel(tab,
                     text="AI IS-Code Optimizer  — Lightest & Cheapest Safe Section",
                     font=("Arial", 13, "bold"),
                     text_color="#80cbc4").pack(pady=6)
        self.is_opt_display = ctk.CTkTextbox(tab, height=220,
                                              font=("Courier", 11))
        self.is_opt_display.pack(fill="x", padx=20, pady=4)
        self.is_opt_display.insert(
            "1.0", "AI optimizer results appear here after solving.")
        self.is_opt_display.configure(state="disabled")

        ctk.CTkLabel(tab, text="Section Optimization & Material Suggestions",
                     font=("Arial", 13, "bold")).pack(pady=6)
        self.opt_display = ctk.CTkTextbox(tab, height=160,
                                           font=("Courier", 11))
        self.opt_display.pack(fill="x", padx=20, pady=4)
        self.opt_display.insert(
            "1.0", "Geometry and material suggestions appear here.")
        self.opt_display.configure(state="disabled")

    # Carbon emission factors (kg CO2-eq per kg material) — v5.2
    _CARBON_FACTORS: dict = {
        "Mild Steel"            : 1.85,
        "High-Strength Steel"   : 2.00,
        "Stainless Steel 316"   : 6.10,
        "Aluminium 6061-T6"     : 8.24,
        "Aluminium 7075-T6"     : 8.24,
        "Titanium Ti-6Al-4V"    : 35.0,
        "Carbon Fibre (UD)"     : 24.0,
        "Structural Timber"     : 0.42,
        "High-Speed Steel (HSS)": 2.10,
        "Cartridge Brass (C26000)": 3.80,
    }

    def _run_cost_analysis(self):
        if self._solver is None or self._check is None:
            messagebox.showwarning("No Data", "Run a calculation first.")
            return
        mat      = self.db.get_material(self.material_var.get())
        mat_name = self.material_var.get()
        try:
            cost = self.cost_est.estimate(self._solver, mat, 1.15)
        except Exception as e:
            messagebox.showerror("Cost Error", str(e))
            return
        self._cost = cost

        # Carbon footprint
        co2_factor = self._CARBON_FACTORS.get(mat_name, 1.85)
        co2_kg     = cost["mass_kg"] * co2_factor
        # Equivalent trees needed to offset (avg tree ~21 kg CO2/yr)
        trees_eq   = co2_kg / 21.0

        lines = [
            "==============================================",
            "   COST & CARBON ESTIMATION  (v7.0)",
            "==============================================",
            f"  Material        : {mat_name}",
            f"  Density         : {cost['density']:.0f} kg/m3",
            f"  Beam Volume     : {cost['volume_m3']:.6f} m3",
            f"  Beam Mass       : {cost['mass_kg']:.2f} kg",
            f"  Price / kg      : $ {cost['price_per_kg']:.2f}",
            f"  Raw Cost        : $ {cost['raw_cost']:.2f}",
            f"  Wastage/Fab     : {cost['wastage_pct']:.0f}%",
            f"  TOTAL COST      : $ {cost['total_cost']:.2f}",
            "  ──────────────────────────────────────────",
            f"  CO2 factor      : {co2_factor:.2f} kg CO2/kg",
            f"  Carbon footprint: {co2_kg:.2f} kg CO2-eq",
            f"  Tree offset     : {trees_eq:.1f} trees/yr",
            "==============================================",
        ]
        self._set_textbox(self.cost_display, "\n".join(lines))

        # Standard section + material geometry optimiser (original)
        opt = self._opt or {}
        mat_names = self.db.get_material_names()
        all_mats  = [self.db.get_material(n) for n in mat_names]
        for name, m in zip(mat_names, all_mats):
            m["name"] = name

        suggestions = self.engine.suggest_materials(
            all_mats, self._solver, self._get_fos())
        opt_lines = [
            "==============================================",
            "   GEOMETRY & MATERIAL OPTIMIZER",
            "==============================================",
        ]
        if self._check["status"] == "FAIL":
            if opt.get("feasible"):
                opt_lines += [
                    "  SECTION OPTIMIZATION:",
                    f"  Keep b = {opt['b_mm']:.1f} mm",
                    f"  Increase h to {opt['h_opt_mm']:.1f} mm",
                    f"  New sigma ~ {opt['sigma_opt_MPa']:.2f} MPa",
                    f"  Safety margin = {opt['margin_pct']:.1f}%",
                    "",
                ]
            opt_lines.append(
                "  MATERIALS THAT PASS WITH CURRENT SECTION:")
            if suggestions:
                for s in suggestions[:6]:
                    opt_lines.append(
                        f"  * {s.get('name','?'):26s}  "
                        f"util={s['utilisation']:.1f}%  "
                        f"${s['price_per_kg']:.2f}/kg")
            else:
                opt_lines.append(
                    "  None from library -- reduce load or increase section.")
        else:
            opt_lines.append(
                f"  Current design is SAFE "
                f"({self._check['utilisation']:.1f}% utilisation).")
            opt_lines.append("  No geometry optimization required.")
        opt_lines.append("==============================================")
        self._set_textbox(self.opt_display, "\n".join(opt_lines))

        # AI IS-Code optimizer
        self._run_is_section_optimization()

    def _run_is_section_optimization(self):
        """
        v7.0 — AI IS-Code Section Optimizer (enhanced).

        Scans the full IS_SECTIONS library. A section is SAFE only if its
        actual Factor of Safety >= 1.5 (hard-coded minimum per IS code).
        Presents:
          • Lightest SAFE section  (min mass = A_cm2 * L * density)
          • Cheapest SAFE section  (min cost)
          • Greenest SAFE section  (min CO2)
          • Best FoS SAFE section
          • Carbon Footprint badge for each champion (Mass × CO2 factor)
          • Full ranked table (top 15, sorted by mass)
        """
        if self._solver is None or self._check is None:
            return

        mat           = self.db.get_material(self.material_var.get())
        mat_name      = self.material_var.get()
        fos_target    = self._get_fos()
        # v7.0: enforce minimum IS-code FoS of 1.5 regardless of user entry
        FOS_MIN       = max(fos_target, 1.5)
        allowable_MPa = mat["yield_MPa"] / FOS_MIN
        M_Nm          = self._solver.max_moment
        L             = self._solver.L
        density       = mat["density_kgm3"]
        price_kg      = mat["price_per_kg"]
        co2_factor    = self._CARBON_FACTORS.get(mat_name, 1.85)

        is_lines = [
            "================================================",
            "   AI IS-CODE OPTIMIZER  (v7.0)",
            "   Lightest · Cheapest · Greenest Safe Section",
            f"   Minimum FoS enforced: {FOS_MIN:.2f}  (IS Code)",
            "================================================",
            f"  Material     : {mat_name}",
            f"  f_y          : {mat['yield_MPa']:.1f} MPa",
            f"  FoS >= min   : {FOS_MIN:.2f}",
            f"  Allowable σ  : {allowable_MPa:.2f} MPa",
            f"  Design M_max : {M_Nm/1e3:.4f} kN.m",
            f"  CO2 factor   : {co2_factor:.2f} kg CO2-eq / kg",
            f"  Status now   : {self._check['status']}  "
            f"({self._check['sigma_MPa']:.2f} MPa)",
            "",
        ]

        # Build list of all IS sections with FoS >= FOS_MIN
        passing = []
        for sec_name, (I_cm4, A_cm2, d_mm) in IS_SECTIONS.items():
            I_m4 = I_cm4 * 1e-8
            y_m  = (d_mm / 1000.0) / 2.0
            if I_m4 <= 0 or y_m <= 0:
                continue
            sigma_sec = (M_Nm * y_m) / I_m4 / 1e6    # MPa
            actual_fos = mat["yield_MPa"] / sigma_sec if sigma_sec > 0 else 999.0
            # Strict FoS >= FOS_MIN check
            if actual_fos < FOS_MIN:
                continue
            util     = (sigma_sec / allowable_MPa) * 100.0
            A_m2     = A_cm2 * 1e-4
            mass_kg  = A_m2 * L * density
            raw_cost = mass_kg * price_kg * 1.15   # 15% wastage
            co2_kg   = mass_kg * co2_factor        # v7.0: carbon footprint
            passing.append({
                "name"      : sec_name,
                "I_cm4"     : I_cm4,
                "A_cm2"     : A_cm2,
                "d_mm"      : d_mm,
                "sigma_MPa" : sigma_sec,
                "util_pct"  : util,
                "mass_kg"   : mass_kg,
                "cost"      : raw_cost,
                "co2_kg"    : co2_kg,
                "actual_fos": actual_fos,
            })

        if not passing:
            is_lines += [
                "  No standard IS section achieves FoS >= "
                f"{FOS_MIN:.2f} for this load.",
                "  Consider a custom section or reducing the load.",
                "================================================",
            ]
            self._set_textbox(self.is_opt_display, "\n".join(is_lines))
            return

        # Find champions
        lightest = min(passing, key=lambda s: s["mass_kg"])
        cheapest = min(passing, key=lambda s: s["cost"])
        greenest = min(passing, key=lambda s: s["co2_kg"])
        best_fos = max(passing, key=lambda s: s["actual_fos"])

        def _badge(sec, champs):
            tags = []
            if sec["name"] == champs[0]["name"]: tags.append("LIGHTEST")
            if sec["name"] == champs[1]["name"]: tags.append("CHEAPEST")
            if sec["name"] == champs[2]["name"]: tags.append("GREENEST")
            if sec["name"] == champs[3]["name"]: tags.append("MAX FoS")
            return " [" + " | ".join(tags) + "]" if tags else ""

        champs = [lightest, cheapest, greenest, best_fos]

        def _carbon_badge(sec):
            """Format a carbon footprint summary line for a champion."""
            trees = sec["co2_kg"] / 21.0
            return (
                f"    Carbon Footprint: {sec['mass_kg']:.2f} kg x "
                f"{co2_factor:.2f} = {sec['co2_kg']:.2f} kg CO2-eq "
                f"(~{trees:.1f} trees/yr to offset)"
            )

        is_lines += [
            f"  {'':=<50}",
            "  CHAMPION SECTIONS  (all FoS >= " + f"{FOS_MIN:.2f}):",
            f"  {'':=<50}",
            f"  LIGHTEST : {lightest['name']:<20s}  "
            f"{lightest['mass_kg']:>7.2f} kg  "
            f"${lightest['cost']:>7.2f}  "
            f"{lightest['co2_kg']:>6.1f} kgCO2  "
            f"FoS={lightest['actual_fos']:.2f}",
            _carbon_badge(lightest),
            "",
            f"  CHEAPEST : {cheapest['name']:<20s}  "
            f"{cheapest['mass_kg']:>7.2f} kg  "
            f"${cheapest['cost']:>7.2f}  "
            f"{cheapest['co2_kg']:>6.1f} kgCO2  "
            f"FoS={cheapest['actual_fos']:.2f}",
            _carbon_badge(cheapest),
            "",
            f"  GREENEST : {greenest['name']:<20s}  "
            f"{greenest['mass_kg']:>7.2f} kg  "
            f"${greenest['cost']:>7.2f}  "
            f"{greenest['co2_kg']:>6.1f} kgCO2  "
            f"FoS={greenest['actual_fos']:.2f}",
            _carbon_badge(greenest),
            "",
            f"  BEST FoS : {best_fos['name']:<20s}  "
            f"{best_fos['mass_kg']:>7.2f} kg  "
            f"${best_fos['cost']:>7.2f}  "
            f"{best_fos['co2_kg']:>6.1f} kgCO2  "
            f"FoS={best_fos['actual_fos']:.2f}",
            _carbon_badge(best_fos),
            "",
            f"  {'':=<50}",
            "  FULL RANKED TABLE (lightest first, top 15, FoS >= "
            + f"{FOS_MIN:.2f}):",
            f"  {'':=<50}",
            f"  {'Section':<20s} {'Mass':>7} {'Cost':>8} "
            f"{'CO2':>7} {'FoS':>6} {'Util%':>6}  Flags",
            "  " + "-" * 70,
        ]

        by_mass = sorted(passing, key=lambda s: s["mass_kg"])
        for sec in by_mass[:15]:
            flags = _badge(sec, champs)
            is_lines.append(
                f"  {sec['name']:<20s} "
                f"{sec['mass_kg']:>6.1f}kg "
                f"${sec['cost']:>7.2f} "
                f"{sec['co2_kg']:>5.1f}kg "
                f"{sec['actual_fos']:>6.2f} "
                f"{sec['util_pct']:>5.1f}%"
                f"{flags}"
            )
        if len(passing) > 15:
            is_lines.append(
                f"  ... and {len(passing)-15} more sections also pass.")

        is_lines += ["", "================================================"]
        self._set_textbox(self.is_opt_display, "\n".join(is_lines))

    def _set_textbox(self, box: ctk.CTkTextbox, text: str):
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("1.0", text)
        box.configure(state="disabled")

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 7 — MULTI-PHYSICS SOLVER  (v4.5 Feature B)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_multiphysics(self):
        tab = self.tabs.tab("Multi-Physics")
        ctk.CTkLabel(tab, text="Multi-Physics Solver  (v7.0)",
                     font=("Arial", 16, "bold")).pack(pady=8)
        ctk.CTkLabel(
            tab,
            text="Thermal Stress  |  Euler Buckling Load  |  Natural Frequency",
            text_color="gray", font=("Arial", 11)).pack()

        scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=10, pady=4)

        # ── A: Thermal Stress ─────────────────────────────────────────────────
        therm_box = ctk.CTkFrame(scroll, fg_color="#1a1a2e", corner_radius=8)
        therm_box.pack(fill="x", padx=4, pady=6)
        ctk.CTkLabel(therm_box,
                     text="A.  Thermal Stress   sigma = E * alpha * dT",
                     font=("Arial", 12, "bold"),
                     text_color="#80cbc4").pack(anchor="w", padx=12, pady=6)

        self._mp_E_th = self._mp_row(
            therm_box, "Young's Modulus E (GPa):", "e.g. 200")
        self._mp_alpha = self._mp_row(
            therm_box, "Thermal Expansion alpha (1/degC):", "e.g. 12e-6")
        self._mp_dT = self._mp_row(
            therm_box, "Temperature Change dT (degC):", "e.g. 50")

        ctk.CTkButton(therm_box, text="Compute Thermal Stress",
                      command=self._run_thermal,
                      width=220, fg_color="#006064",
                      hover_color="#00838f").pack(pady=6)
        self._th_result = ctk.CTkLabel(
            therm_box, text="", font=("Courier", 11),
            text_color="#e0f7fa", justify="left")
        self._th_result.pack(padx=12, pady=(0, 8))

        # ── B: Euler Buckling ─────────────────────────────────────────────────
        buck_box = ctk.CTkFrame(scroll, fg_color="#1a1a2e", corner_radius=8)
        buck_box.pack(fill="x", padx=4, pady=6)
        ctk.CTkLabel(buck_box,
                     text="B.  Euler Buckling Load   Pcr = pi^2 * E * I / Le^2",
                     font=("Arial", 12, "bold"),
                     text_color="#ffcc80").pack(anchor="w", padx=12, pady=6)

        self._mp_E_bk = self._mp_row(
            buck_box, "Young's Modulus E (GPa):", "e.g. 200")
        self._mp_I_bk = self._mp_row(
            buck_box, "Moment of Inertia I (cm^4):", "e.g. 8603.6")
        self._mp_L_bk = self._mp_row(
            buck_box, "Column / Beam Length L (m):", "e.g. 5.0")

        ec_row = ctk.CTkFrame(buck_box, fg_color="transparent")
        ec_row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(ec_row, text="End Condition:",
                     width=270, anchor="w").pack(side="left")
        self._mp_ec_var = ctk.StringVar(value="pinned-pinned")
        ctk.CTkOptionMenu(
            ec_row, variable=self._mp_ec_var,
            values=["pinned-pinned", "fixed-free",
                    "fixed-pinned", "fixed-fixed"],
            width=200).pack(side="left")

        ctk.CTkButton(buck_box, text="Compute Buckling Load",
                      command=self._run_buckling,
                      width=220, fg_color="#4a148c",
                      hover_color="#6a1b9a").pack(pady=6)
        self._bk_result = ctk.CTkLabel(
            buck_box, text="", font=("Courier", 11),
            text_color="#f3e5f5", justify="left")
        self._bk_result.pack(padx=12, pady=(0, 8))

        # ── C: Natural Frequency ──────────────────────────────────────────────
        freq_box = ctk.CTkFrame(scroll, fg_color="#1a1a2e", corner_radius=8)
        freq_box.pack(fill="x", padx=4, pady=6)
        ctk.CTkLabel(freq_box,
                     text="C.  Natural Frequency   fn = (betaL)^2 / (2*pi*L^2) * sqrt(EI/rhoA)",
                     font=("Arial", 12, "bold"),
                     text_color="#a5d6a7").pack(anchor="w", padx=12, pady=6)

        self._mp_E_fr = self._mp_row(
            freq_box, "Young's Modulus E (GPa):", "e.g. 200")
        self._mp_I_fr = self._mp_row(
            freq_box, "Moment of Inertia I (cm^4):", "e.g. 8603.6")
        self._mp_rho  = self._mp_row(
            freq_box, "Density rho (kg/m^3):", "e.g. 7850")
        self._mp_A_fr = self._mp_row(
            freq_box, "Cross-Section Area A (cm^2):", "e.g. 58.25")
        self._mp_L_fr = self._mp_row(
            freq_box, "Beam Span L (m):", "e.g. 6.0")

        bc_row = ctk.CTkFrame(freq_box, fg_color="transparent")
        bc_row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(bc_row, text="Boundary Condition:",
                     width=270, anchor="w").pack(side="left")
        self._mp_bc_var = ctk.StringVar(value="simply-supported")
        ctk.CTkOptionMenu(
            bc_row, variable=self._mp_bc_var,
            values=["simply-supported", "cantilever", "fixed-fixed"],
            width=200).pack(side="left")

        ctk.CTkButton(freq_box, text="Compute Natural Frequency",
                      command=self._run_frequency,
                      width=230, fg_color="#1b5e20",
                      hover_color="#2e7d32").pack(pady=6)
        self._fr_result = ctk.CTkLabel(
            freq_box, text="", font=("Courier", 11),
            text_color="#c8e6c9", justify="left")
        self._fr_result.pack(padx=12, pady=(0, 8))

        # ── Quick-fill from last solve ─────────────────────────────────────────
        ctk.CTkButton(
            scroll,
            text="Auto-fill E, I, rho, A, L from last Beam Solve",
            command=self._mp_autofill,
            width=340, fg_color="#37474f",
            hover_color="#546e7a").pack(pady=8)

    def _mp_row(self, parent, label: str, placeholder: str) -> ctk.CTkEntry:
        """Helper: create a labelled entry row in the multi-physics panel."""
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(f, text=label, width=270, anchor="w").pack(side="left")
        e = ctk.CTkEntry(f, placeholder_text=placeholder, width=200)
        e.pack(side="left")
        return e

    def _mp_autofill(self):
        """
        Pre-populate multi-physics fields from the last BeamSolver run.
        Uses the material currently selected and the last solver's geometry.
        """
        if self._solver is None:
            messagebox.showinfo("Info", "Run a beam solve first.")
            return
        s   = self._solver
        mat = self.db.get_material(self.material_var.get())
        E   = mat["E_GPa"]
        rho = mat["density_kgm3"]
        I_m4 = s.I
        A_m2 = s.b * s.h
        I_cm4 = I_m4 * 1e8
        A_cm2 = A_m2 * 1e4
        L     = s.L

        for entry, val in [
            (self._mp_E_th, E),
            (self._mp_E_bk, E), (self._mp_I_bk, f"{I_cm4:.4f}"),
            (self._mp_L_bk, L),
            (self._mp_E_fr, E), (self._mp_I_fr, f"{I_cm4:.4f}"),
            (self._mp_rho,  rho), (self._mp_A_fr, f"{A_cm2:.4f}"),
            (self._mp_L_fr, L),
        ]:
            entry.delete(0, "end")
            entry.insert(0, str(val))

    def _run_thermal(self):
        try:
            E     = float(self._mp_E_th.get())
            alpha = float(self._mp_alpha.get())
            dT    = float(self._mp_dT.get())
            res   = MultiPhysicsSolver.thermal_stress(E, alpha, dT)
            sign  = "compressive" if dT > 0 else "tensile"
            self._th_result.configure(text=(
                f"  sigma_thermal = {res['sigma_MPa']:.4f} MPa  ({sign})\n"
                f"  E = {E} GPa  |  alpha = {alpha:.2e} /degC"
                f"  |  dT = {dT} degC"
            ))
        except Exception as e:
            self._th_result.configure(
                text=f"  Error: {e}", text_color="#ef9a9a")

    def _run_buckling(self):
        try:
            E    = float(self._mp_E_bk.get())
            I    = float(self._mp_I_bk.get())
            L    = float(self._mp_L_bk.get())
            ec   = self._mp_ec_var.get()
            res  = MultiPhysicsSolver.euler_buckling(E, I, L, ec)
            self._bk_result.configure(text=(
                f"  P_cr = {res['P_cr_kN']:.4f} kN"
                f"  ({res['P_cr_kN']/1e3:.4f} MN)\n"
                f"  End condition: {ec}  |  Ke = {res['Ke']:.2f}"
                f"  |  Le = {res['Le_m']:.3f} m\n"
                f"  I = {I} cm4  |  E = {E} GPa  |  L = {L} m"
            ))
        except Exception as e:
            self._bk_result.configure(
                text=f"  Error: {e}", text_color="#ef9a9a")

    def _run_frequency(self):
        try:
            E   = float(self._mp_E_fr.get())
            I   = float(self._mp_I_fr.get())
            rho = float(self._mp_rho.get())
            A   = float(self._mp_A_fr.get())
            L   = float(self._mp_L_fr.get())
            bc  = self._mp_bc_var.get()
            res = MultiPhysicsSolver.natural_frequency(E, I, rho, A, L, bc)
            self._fr_result.configure(text=(
                f"  fn = {res['fn_Hz']:.4f} Hz"
                f"  |  omega = {res['omega_rads']:.4f} rad/s"
                f"  |  T = {res['period_s']:.4f} s\n"
                f"  BC: {bc}  |  (betaL)^2 = {res['beta_L_sq']:.4f}\n"
                f"  E = {E} GPa  |  I = {I} cm4  |  rho = {rho} kg/m3"
                f"  |  A = {A} cm2  |  L = {L} m"
            ))
        except Exception as e:
            self._fr_result.configure(
                text=f"  Error: {e}", text_color="#ef9a9a")

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB — UNIT CONVERTER  (v5.0 Feature 4)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_unit_converter(self):
        """
        Standalone unit converter with Metric / Imperial / SI.
        Categories: Length, Force, UDL, Stress, Mass, Section I, Moment.
        """
        tab = self.tabs.tab("Unit Converter")
        ctk.CTkLabel(tab, text="Integrated Unit Converter",
                     font=("Arial", 16, "bold")).pack(pady=8)
        ctk.CTkLabel(
            tab,
            text="Convert between Metric, SI, and Imperial units instantly.",
            text_color="gray", font=("Arial", 11)).pack(pady=2)

        scroll = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=10, pady=6)

        # ── From/To selector row ──────────────────────────────────────────────
        sel_box = ctk.CTkFrame(scroll, fg_color="#1a1a2e", corner_radius=8)
        sel_box.pack(fill="x", padx=4, pady=6)
        ctk.CTkLabel(sel_box, text="Unit Pair (From -> To):",
                     font=("Arial", 12, "bold")).pack(pady=6)

        pair_labels = [
            f"{fu}  ->  {tu}" for _, fu, tu, _ in ImperialConverter.CONVERSIONS
        ]
        self._uc_pair_var = ctk.StringVar(value=pair_labels[0])

        pair_row = ctk.CTkFrame(sel_box, fg_color="transparent")
        pair_row.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(pair_row, text="Conversion:", width=120,
                     anchor="w").pack(side="left")
        self._uc_pair_menu = ctk.CTkOptionMenu(
            pair_row, variable=self._uc_pair_var,
            values=pair_labels, width=280,
            command=lambda _: self._uc_convert())
        self._uc_pair_menu.pack(side="left")

        # ── Input / Output row ────────────────────────────────────────────────
        io_row = ctk.CTkFrame(sel_box, fg_color="transparent")
        io_row.pack(fill="x", padx=12, pady=8)

        ctk.CTkLabel(io_row, text="Input:", width=80,
                     anchor="w").pack(side="left")
        self._uc_input_var = ctk.StringVar(value="1.0")
        self._uc_input_entry = ctk.CTkEntry(
            io_row, textvariable=self._uc_input_var,
            width=140, placeholder_text="Enter value")
        self._uc_input_entry.pack(side="left", padx=4)
        self._uc_input_var.trace_add("write", lambda *_: self._uc_convert())

        ctk.CTkLabel(io_row, text="=", width=30).pack(side="left")

        self._uc_result_lbl = ctk.CTkLabel(
            io_row, text="—", font=("Arial", 13, "bold"),
            text_color="#80cbc4", width=200, anchor="w")
        self._uc_result_lbl.pack(side="left", padx=4)

        ctk.CTkButton(sel_box, text="Convert",
                      command=self._uc_convert,
                      width=140, fg_color="#1565c0").pack(pady=(0, 8))

        # ── Quick Reference Table ─────────────────────────────────────────────
        ref_box = ctk.CTkFrame(scroll, fg_color="#1a1a2e", corner_radius=8)
        ref_box.pack(fill="x", padx=4, pady=6)
        ctk.CTkLabel(ref_box, text="Quick Reference Table",
                     font=("Arial", 12, "bold")).pack(pady=6)

        headers = ["Category", "From", "To", "Factor"]
        col_widths = [100, 100, 100, 120]
        hdr_row = ctk.CTkFrame(ref_box, fg_color="transparent")
        hdr_row.pack(fill="x", padx=12)
        for h, w in zip(headers, col_widths):
            ctk.CTkLabel(hdr_row, text=h, width=w, anchor="w",
                         font=("Arial", 10, "bold"),
                         text_color="#90caf9").pack(side="left")

        for cat, fu, tu, factor in ImperialConverter.CONVERSIONS:
            row_f = ctk.CTkFrame(ref_box, fg_color="transparent")
            row_f.pack(fill="x", padx=12)
            for val, w in zip([cat, fu, tu, f"{factor:.6g}"], col_widths):
                ctk.CTkLabel(row_f, text=val, width=w, anchor="w",
                             font=("Arial", 9)).pack(side="left")

        # ── Common Engineering Values panel ───────────────────────────────────
        vals_box = ctk.CTkFrame(scroll, fg_color="#1a1a2e", corner_radius=8)
        vals_box.pack(fill="x", padx=4, pady=6)
        ctk.CTkLabel(vals_box,
                     text="Common Engineering Values (Metric vs Imperial)",
                     font=("Arial", 12, "bold")).pack(pady=6)

        common = [
            ("1 kN",      "224.81 lbf"),
            ("1 MPa",     "145.04 psi"),
            ("1 GPa",     "145,038 psi"),
            ("1 kN/m",    "68.52 lbf/ft"),
            ("1 kN.m",    "737.56 lbf.ft"),
            ("1 m",       "39.37 in  /  3.281 ft"),
            ("1 mm",      "0.03937 in"),
            ("1 kg/m3",   "0.0624 lb/ft3"),
            ("1 cm4",     "0.02403 in4"),
            ("E=200 GPa", "E=29,000 ksi  (mild steel)"),
            ("fy=250 MPa","fy=36,260 psi  (A36 equiv.)"),
        ]
        for metric, imperial in common:
            r = ctk.CTkFrame(vals_box, fg_color="transparent")
            r.pack(fill="x", padx=12)
            ctk.CTkLabel(r, text=metric, width=150, anchor="w",
                         font=("Courier", 10),
                         text_color="#a5d6a7").pack(side="left")
            ctk.CTkLabel(r, text=imperial, width=260, anchor="w",
                         font=("Courier", 10),
                         text_color="#ffcc80").pack(side="left")
        ctk.CTkLabel(vals_box, text="").pack(pady=2)

    def _uc_convert(self):
        """Perform the selected unit conversion."""
        pair_str = self._uc_pair_var.get()
        try:
            parts = pair_str.split("  ->  ")
            fu, tu = parts[0].strip(), parts[1].strip()
            val_str = self._uc_input_var.get().strip()
            val = float(val_str)
            result = ImperialConverter.convert(val, fu, tu)
            self._uc_result_lbl.configure(
                text=f"{result:.6g} {tu}", text_color="#80cbc4")
        except (ValueError, IndexError):
            self._uc_result_lbl.configure(
                text="Invalid input", text_color="#ef9a9a")
        except Exception as e:
            self._uc_result_lbl.configure(
                text=f"Error: {e}", text_color="#ef9a9a")

    # ─────────────────────────────────────────────────────────────────────────
    #  TAB 8 — HISTORY  (Feature 11 — SQLite project log)
    # ─────────────────────────────────────────────────────────────────────────

    def _build_tab_history(self):
        tab = self.tabs.tab("History")
        ctk.CTkLabel(tab, text="Project History & Comparison  (v7.0)",
                     font=("Arial", 16, "bold")).pack(pady=8)

        btn_row = ctk.CTkFrame(tab, fg_color="transparent")
        btn_row.pack(pady=4)
        ctk.CTkButton(btn_row, text="Refresh",
                      command=self._refresh_history,
                      width=120).pack(side="left", padx=6)
        ctk.CTkButton(btn_row,
                      text="Compare Selected (tick 2)",
                      command=self._compare_selected,
                      width=200, fg_color="#4a148c",
                      hover_color="#6a1b9a").pack(side="left", padx=6)

        ctk.CTkLabel(tab,
                     text="Tick any two rows then press 'Compare' for a side-by-side popup.",
                     text_color="gray", font=("Arial", 10)).pack()

        self.hist_scroll = ctk.CTkScrollableFrame(
            tab, height=430, fg_color="#1a1a2e")
        self.hist_scroll.pack(fill="both", expand=True, padx=10, pady=4)
        self._hist_widgets: list = []
        # Store (BoolVar, row_data) for comparison checkboxes
        self._hist_check_vars: list = []

    def _refresh_history(self):
        for w in self._hist_widgets:
            w.destroy()
        self._hist_widgets.clear()
        self._hist_check_vars.clear()
        if not self.current_user:
            return
        rows = self.db.fetch_history(self.current_user)
        if not rows:
            lbl = ctk.CTkLabel(self.hist_scroll,
                               text="No saved results yet.",
                               text_color="gray")
            lbl.pack(pady=10)
            self._hist_widgets.append(lbl)
            return

        headers = ["", "Timestamp", "L(m)", "Units", "Material",
                   "R1", "R2", "M_max", "d(mm)", "Status", "Util%"]
        col_w   = [28, 110, 55, 65, 110, 60, 60, 60, 60, 55, 50]
        for col, (h, w) in enumerate(zip(headers, col_w)):
            lbl = ctk.CTkLabel(self.hist_scroll, text=h,
                               font=("Arial", 9, "bold"),
                               text_color="#90caf9",
                               width=w, anchor="w")
            lbl.grid(row=0, column=col, padx=2, pady=2, sticky="w")
            self._hist_widgets.append(lbl)

        for r, row in enumerate(rows, start=1):
            bv = ctk.BooleanVar(value=False)
            self._hist_check_vars.append((bv, row))
            cb = ctk.CTkCheckBox(self.hist_scroll, text="",
                                  variable=bv, width=24)
            cb.grid(row=r, column=0, padx=2, pady=1, sticky="w")
            self._hist_widgets.append(cb)

            for col, val in enumerate(row, start=1):
                color = "white"
                if col == 9:   # status column (offset by 1 for checkbox)
                    color = "#a5d6a7" if str(val) == "SAFE" else "#ef9a9a"
                txt = str(val) if val is not None else "-"
                if isinstance(val, float):
                    txt = f"{val:.3f}"
                lbl = ctk.CTkLabel(self.hist_scroll, text=txt,
                                   width=col_w[col], anchor="w",
                                   font=("Arial", 8), text_color=color)
                lbl.grid(row=r, column=col, padx=2, pady=1, sticky="w")
                self._hist_widgets.append(lbl)

    def _compare_selected(self):
        """v5.2 — Pop up a side-by-side comparison of two ticked history rows."""
        selected = [(bv, row) for bv, row in self._hist_check_vars
                    if bv.get()]
        if len(selected) != 2:
            messagebox.showwarning(
                "Select 2 Designs",
                f"Please tick exactly 2 rows to compare "
                f"(you have {len(selected)} selected).")
            return

        _, rowA = selected[0]
        _, rowB = selected[1]

        # Row schema from fetch_history:
        # 0:timestamp, 1:beam_len, 2:unit_system, 3:material,
        # 4:R1, 5:R2, 6:max_moment, 7:max_defl_mm, 8:design_status,
        # 9:utilisation
        # We also need mass and cost — derive from beam geometry if missing.
        # Since history only stores scalar results, compute mass from volume
        # estimate is not directly possible; we display what we have and note it.

        def _fmt(v, decimals=3):
            if v is None: return "—"
            try:    return f"{float(v):.{decimals}f}"
            except: return str(v)

        popup = ctk.CTkToplevel(self.root)
        popup.title("Design Comparison  (v7.0)")
        popup.geometry("680x420")
        popup.grab_set()

        ctk.CTkLabel(popup, text="Side-by-Side Design Comparison",
                     font=("Arial", 15, "bold")).pack(pady=10)

        tbl = ctk.CTkFrame(popup, fg_color="#1a1a2e", corner_radius=8)
        tbl.pack(fill="both", expand=True, padx=16, pady=6)

        headers = ["Parameter", "Design A", "Design B", "Winner"]
        col_w   = [200, 180, 180, 100]
        for col, (h, w) in enumerate(zip(headers, col_w)):
            ctk.CTkLabel(tbl, text=h, width=w, anchor="w",
                         font=("Arial", 10, "bold"),
                         text_color="#90caf9").grid(
                row=0, column=col, padx=4, pady=4, sticky="w")

        def _row(parent, r, param, valA, valB, lower_is_better=True,
                 unit=""):
            valA_s = f"{valA} {unit}".strip() if valA != "—" else "—"
            valB_s = f"{valB} {unit}".strip() if valB != "—" else "—"
            try:
                fA, fB = float(valA), float(valB)
                if lower_is_better:
                    winner = "A" if fA < fB else ("B" if fB < fA else "Tie")
                else:
                    winner = "A" if fA > fB else ("B" if fB > fA else "Tie")
                wcolor = "#a5d6a7" if winner in ("A", "B") else "#ffcc80"
            except Exception:
                winner, wcolor = "—", "gray"

            bg = "#1e1e3a" if r % 2 == 0 else "#23233e"
            for col, (txt, tc) in enumerate([
                (param,  "white"),
                (valA_s, "#80cbc4"),
                (valB_s, "#80cbc4"),
                (winner, wcolor),
            ]):
                ctk.CTkLabel(parent, text=txt, width=col_w[col],
                              anchor="w", font=("Arial", 9),
                              text_color=tc,
                              fg_color=bg, corner_radius=0).grid(
                    row=r, column=col, padx=4, pady=2, sticky="w")

        metrics = [
            ("Timestamp",         rowA[0],  rowB[0],  False, ""),
            ("Material",          rowA[3],  rowB[3],  False, ""),
            ("Beam Length (m)",   _fmt(rowA[1]), _fmt(rowB[1]), False, "m"),
            ("Max Moment (kN.m)", _fmt(rowA[6]), _fmt(rowB[6]), True,  "kN.m"),
            ("Max Deflection",    _fmt(rowA[7]), _fmt(rowB[7]), True,  "mm"),
            ("Utilisation (%)",   _fmt(rowA[9],1), _fmt(rowB[9],1), True, "%"),
            ("Design Status",     rowA[8],  rowB[8],  False, ""),
            ("R1 (kN)",           _fmt(rowA[4]), _fmt(rowB[4]), True,  "kN"),
            ("R2 (kN)",           _fmt(rowA[5]), _fmt(rowB[5]), True,  "kN"),
        ]
        for r, (param, vA, vB, lib, unit) in enumerate(metrics, start=1):
            _row(tbl, r, param, vA, vB, lib, unit)

        ctk.CTkButton(popup, text="Close",
                      command=popup.destroy,
                      width=120).pack(pady=10)

    # ─────────────────────────────────────────────────────────────────────────
    #  UNIT SYSTEM TOGGLE  (Feature 11)
    # ─────────────────────────────────────────────────────────────────────────

    def _on_unit_change(self, new_system: str):
        """
        Convert all current UI entry values to the new unit system,
        then update all labels.
        """
        old = self.units
        self.units = UnitSystem(new_system)

        # Convert beam length
        try:
            old_L = float(self.entry_L.get())
            L_m   = old.to_si_length(old_L)
            new_L = self.units.from_si_length(L_m)
            self.entry_L.delete(0, "end")
            self.entry_L.insert(0, f"{new_L:.4g}")
        except Exception:
            pass

        # Convert section dimensions
        for entry in (self.entry_b, self.entry_h):
            try:
                old_val = float(entry.get())
                val_m   = old.to_si_section(old_val)
                new_val = self.units.from_si_section(val_m)
                entry.delete(0, "end")
                entry.insert(0, f"{new_val:.4g}")
            except Exception:
                pass

        self._update_unit_labels()

    def _update_unit_labels(self):
        u = self.units
        self._lbl_beam_len.configure(text=f"Beam Length L ({u.len_label}):")
        self._lbl_b.configure(text=f"Breadth b ({u.section_label}):")
        self._lbl_h.configure(text=f"Height h ({u.section_label}):")
        self._lbl_sup.configure(
            text=f"Support position ({u.len_label}):")

    # ─────────────────────────────────────────────────────────────────────────
    #  SOLVE  (core orchestration)
    # ─────────────────────────────────────────────────────────────────────────

    def _get_fos(self) -> float:
        try:
            return float(self.entry_fos.get())
        except Exception:
            return 1.5

    def _solve(self, silent: bool = False):
        """
        Build BeamSolver from UI state, run analysis, update result widgets.
        silent=True suppresses error dialogs (used by live-update debounce).
        """
        try:
            # Beam length
            L_ui = float(self.entry_L.get())
            L_m  = self.units.to_si_length(L_ui)

            # Material
            mat_name = self.material_var.get()
            mat      = self.db.get_material(mat_name)

            # Create solver
            solver = BeamSolver(L_m, E_GPa=mat["E_GPa"])

            # Section
            b_ui = float(self.entry_b.get())
            h_ui = float(self.entry_h.get())
            b_m  = self.units.to_si_section(b_ui)
            h_m  = self.units.to_si_section(h_ui)
            solver.set_section(b_m, h_m)

            # Intermediate supports
            for xs in self._int_supports:
                solver.add_intermediate_support(xs)

            # Loads
            if not self._pending_loads:
                raise ValueError(
                    "No loads defined. Go to Load Manager and add loads.")
            labels = []
            for ld in self._pending_loads:
                t = ld["type"]
                if t == "point":
                    solver.add_point_load(ld["P"], ld["a"])
                elif t == "udl":
                    solver.add_udl(ld["w"], ld["x1"], ld["x2"])
                elif t == "uvl":
                    solver.add_uvl(ld["w1"], ld["w2"], ld["x1"], ld["x2"])
                elif t == "moment":
                    solver.add_moment(ld["M"], ld["a"])
                labels.append(ld["label"])
            solver.load_desc = "; ".join(labels)
            solver.mat_name  = mat_name

            # Run analysis
            solver.solve()
            self._solver = solver

            # Design check  (Feature 5)
            fos   = self._get_fos()
            check = self.engine.check(solver, mat, fos)
            self._check = check

            # Optimization  (Feature 6)
            opt = self.engine.optimize_section(solver, mat, fos)
            self._opt = opt

            # Update result widgets
            if not silent:
                u = self.units
                self.result_label.configure(text=(
                    f"R1 = {u.from_si_force(solver.R1):.3f} {u.force_label}     "
                    f"R2 = {u.from_si_force(solver.R2):.3f} {u.force_label}\n"
                    f"Max BM = {solver.max_moment/1e3:.4f} kN.m     "
                    f"Max V  = {solver.max_shear/1e3:.4f} kN\n"
                    f"Max d  = {solver.max_deflection*1000:.4f} mm     "
                    f"I      = {solver.I*1e8:.4f} x 10^-8 m4\n"
                    f"sigma_act   = {check['sigma_MPa']:.3f} MPa     "
                    f"sigma_allow = {check['allowable']:.3f} MPa     "
                    f"Utilisation = {check['utilisation']:.1f}%"
                ))

                if check["status"] == "SAFE":
                    self.design_badge.configure(
                        text=(f"SAFE  --  Utilisation "
                              f"{check['utilisation']:.1f}%  "
                              f"(FoS = {fos:.2f})"),
                        fg_color="#2e7d32", text_color="white")
                    self.opt_label.configure(text="")
                else:
                    self.design_badge.configure(
                        text=(f"FAIL  --  sigma = "
                              f"{check['sigma_MPa']:.2f} MPa  "
                              f"> Allowable "
                              f"{check['allowable']:.2f} MPa"),
                        fg_color="#c62828", text_color="white")
                    if opt.get("feasible"):
                        self.opt_label.configure(
                            text=(f"Optimization: Increase h to "
                                  f"{opt['h_opt_mm']:.1f} mm "
                                  f"(b = {opt['b_mm']:.1f} mm kept) "
                                  f"-> New sigma ~ "
                                  f"{opt['sigma_opt_MPa']:.2f} MPa"))
                    else:
                        self.opt_label.configure(text="")

            self._update_dashboard()
            return solver

        except Exception as e:
            if not silent:
                self.result_label.configure(text=f"Error: {e}")
                self.design_badge.configure(text="",
                                            fg_color="transparent")
            raise

    # ─────────────────────────────────────────────────────────────────────────
    #  ACTION CALLBACKS
    # ─────────────────────────────────────────────────────────────────────────

    def _save_to_db(self):
        if self._solver is None or self._check is None:
            self.save_label.configure(
                text="Run calculation first.", text_color="#ef9a9a")
            return
        s   = self._solver
        mat = self.db.get_material(self.material_var.get())
        cost = self.cost_est.estimate(s, mat) if self._cost is None \
               else self._cost
        record = {
            "beam_len"      : round(s.L, 4),
            "unit_system"   : self.units.system,
            "load_summary"  : s.load_desc[:200],
            "material"      : s.mat_name,
            "section_bxh"   : f"{s.b*1000:.1f}x{s.h*1000:.1f}mm",
            "R1"            : round(s.R1 / 1e3, 4),
            "R2"            : round(s.R2 / 1e3, 4),
            "max_moment"    : round(s.max_moment / 1e3, 4),
            "max_shear"     : round(s.max_shear  / 1e3, 4),
            "max_defl_mm"   : round(s.max_deflection * 1000, 4),
            "bending_stress": round(self._check["sigma_MPa"], 4),
            "design_status" : self._check["status"],
            "utilisation"   : round(self._check["utilisation"], 2),
            "cost_estimate" : round(cost["total_cost"], 2),
        }
        self.db.save_result(self.current_user, record)
        self.save_label.configure(text="Saved to project history.",
                                  text_color="#a5d6a7")
        self._refresh_history()

    def _popup_sfd_bmd(self):
        """Open a floating Matplotlib window with dark SFD + BMD."""
        if self._solver is None:
            messagebox.showinfo("Info", "Run a calculation first.")
            return
        s = self._solver
        matplotlib.use("TkAgg")
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
        fig.patch.set_facecolor("#1c1c1e")
        for ax in (ax1, ax2):
            ax.set_facecolor("#2c2c2e")
            ax.tick_params(colors="white")
            for spine in ax.spines.values():
                spine.set_edgecolor("#555")

        x = s.x_arr
        ax1.plot(x, s.V_arr / 1e3, color="#4fc3f7", lw=2)
        ax1.fill_between(x, s.V_arr / 1e3, alpha=0.3, color="#4fc3f7")
        ax1.axhline(0, color="white", lw=0.8, ls="--")
        ax1.set_title("SFD", color="white")
        ax1.set_xlabel("x (m)", color="white")
        ax1.set_ylabel("V (kN)", color="white")
        ax1.grid(True, color="#444", ls=":")
        for xs in s.reactions:
            ax1.axvline(xs, color="#888", lw=0.7, ls=":")

        ax2.plot(x, s.M_arr / 1e3, color="#ef9a9a", lw=2)
        ax2.fill_between(x, s.M_arr / 1e3, alpha=0.3, color="#ef9a9a")
        ax2.axhline(0, color="white", lw=0.8, ls="--")
        ax2.invert_yaxis()
        idx_m = int(np.argmax(np.abs(s.M_arr)))
        ax2.annotate(f"M_max={s.max_moment/1e3:.2f}kN.m",
                     xy=(x[idx_m], s.M_arr[idx_m] / 1e3),
                     color="#ffcc80", fontsize=9)
        ax2.set_title("BMD", color="white")
        ax2.set_xlabel("x (m)", color="white")
        ax2.set_ylabel("M (kN.m)", color="white")
        ax2.grid(True, color="#444", ls=":")

        plt.tight_layout()
        plt.show()
        matplotlib.use("Agg")

    # ── v5.1 helper: compute point-wise bending stress array ─────────────────

    def _compute_stress_array(self, solver) -> np.ndarray:
        """
        Return bending stress sigma(x) = |M(x)| * y_max / I  in MPa
        for every point in solver.x_arr.
        Sign convention: positive = tensile at extreme fibre.
        """
        return np.abs(solver.M_arr) * solver.y_max / solver.I / 1e6  # MPa

    # ── v5.1 helper: build the 3D beam ribbon surface ─────────────────────────

    def _build_beam_ribbon(self, solver, color_arr, colorscale,
                           cmin, cmax, colorbar_title,
                           hover_extra_arr=None):
        """
        Build a Plotly Surface trace representing the beam as a flat ribbon.

        Parameters
        ──────────
        solver         : solved BeamSolver instance
        color_arr      : 1-D np.ndarray, one value per x-point (stress or FoS)
        colorscale     : Plotly colorscale string ('Jet', 'Viridis', 'RdYlGn')
        cmin / cmax    : color axis limits
        colorbar_title : string shown next to the color bar
        hover_extra_arr: optional 1-D array shown in custom hover text

        Returns a go.Surface trace.
        """
        x = solver.x_arr
        n = len(x)

        scale = (solver.L * 0.18 / solver.max_deflection) \
                if solver.max_deflection > 0 else 1.0
        z_def = solver.y_arr * scale          # deflected z-values
        half_w = solver.h * 0.5              # ribbon half-width in y-direction

        # Surface needs 2-D grids: two rows (top and bottom edge of ribbon)
        X = np.vstack([x, x])                            # (2, n)
        Y = np.vstack([np.full(n, -half_w),
                       np.full(n,  half_w)])             # (2, n)
        Z = np.vstack([z_def, z_def])                    # (2, n) same deflection

        C = np.vstack([color_arr, color_arr])            # (2, n) color values

        # Build hover text matrix
        if hover_extra_arr is not None:
            hover = [[
                f"x = {x[j]:.3f} m<br>"
                f"Stress σ = {solver.M_arr[j]*solver.y_max/solver.I/1e6:.2f} MPa<br>"
                f"Deflection δ = {solver.y_arr[j]*1000:.3f} mm<br>"
                f"{colorbar_title} = {hover_extra_arr[j]:.3f}"
                for j in range(n)
            ] for _ in range(2)]
        else:
            stress_arr = np.abs(solver.M_arr) * solver.y_max / solver.I / 1e6
            hover = [[
                f"x = {x[j]:.3f} m<br>"
                f"Stress σ = {stress_arr[j]:.2f} MPa<br>"
                f"Deflection δ = {solver.y_arr[j]*1000:.3f} mm<br>"
                f"Color value = {color_arr[j]:.3f}"
                for j in range(n)
            ] for _ in range(2)]

        return go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=C,
            colorscale=colorscale,
            cmin=cmin, cmax=cmax,
            colorbar=dict(
                title=dict(
                    text=colorbar_title,
                    side="right",
                    font=dict(color="white"),
                ),
                thickness=18,
                tickfont=dict(color="white"),
            ),
            hovertemplate="%{customdata}<extra></extra>",
            customdata=[[hover[i][j] for j in range(n)] for i in range(2)],
            showscale=True,
            name="Beam Surface",
            opacity=0.92,
        )

    # ── v5.1 main 3D viewer with stress contour mapping ───────────────────────

    def _show_3d(self):
        """
        v5.1 — 3D Stress Contour Map (opens in default browser).

        Features:
          • Color-coded beam ribbon (Jet colorscale) showing σ(x) in MPa
          • Dynamic color bar legend (MPa)
          • Hover tooltips: stress, deflection, x-coordinate
          • Toggle button for Stress Map vs FoS Heatmap
            (FoS < 1.5 regions pulse red via updatemenus)
        """
        if self._solver is None:
            messagebox.showinfo("Info", "Run a calculation first.")
            return

        s   = self._solver
        mat = self.db.get_material(self.material_var.get())
        fos_threshold = self._get_fos()    # user-set FoS (default 1.5)

        # ── Stress array ──────────────────────────────────────────────────────
        stress_arr = self._compute_stress_array(s)          # MPa per point
        sigma_max  = float(stress_arr.max()) or 1.0
        sigma_min  = 0.0

        # ── FoS array: FoS(x) = f_y / sigma(x)  (clip at 5 for display) ─────
        fy_MPa = mat["yield_MPa"]
        with np.errstate(divide="ignore", invalid="ignore"):
            fos_arr = np.where(stress_arr > 0, fy_MPa / stress_arr,
                               np.full_like(stress_arr, 5.0))
        fos_arr = np.clip(fos_arr, 0.0, 5.0)
        fos_min, fos_max = 0.0, 5.0

        x     = s.x_arr
        scale = (s.L * 0.18 / s.max_deflection) if s.max_deflection > 0 \
                else 1.0
        z_def = s.y_arr * scale

        # ── Build traces ──────────────────────────────────────────────────────

        # Trace 0: Stress map surface (Jet colorscale)
        stress_surface = self._build_beam_ribbon(
            s, stress_arr, "Jet", sigma_min, sigma_max,
            "Stress σ (MPa)"
        )

        # Trace 1: FoS heatmap surface
        # Use RdYlGn (red=low FoS, green=high FoS), reversed so danger is red
        fos_hover = fos_arr
        fos_surface = self._build_beam_ribbon(
            s, fos_arr, "RdYlGn", fos_min, fos_max,
            f"FoS  (threshold={fos_threshold:.1f})",
            hover_extra_arr=fos_hover
        )
        fos_surface.visible = False

        # Trace 2: Undeformed neutral axis
        na_trace = go.Scatter3d(
            x=x, y=np.zeros_like(x), z=np.zeros_like(x),
            mode="lines",
            line=dict(color="rgba(180,180,180,0.5)", width=3),
            name="Neutral Axis (undeformed)",
            hoverinfo="skip",
        )

        # Trace 3: Elastic curve (centreline of deformed beam)
        elastic_trace = go.Scatter3d(
            x=x, y=np.zeros_like(x), z=z_def,
            mode="lines",
            line=dict(color="cyan", width=4),
            name="Elastic Curve",
            hovertemplate=(
                "x = %{x:.3f} m<br>"
                "δ = %{customdata:.3f} mm<extra>Elastic Curve</extra>"
            ),
            customdata=s.y_arr * 1000,
        )

        # Trace 4: FoS < threshold warning markers (flashing red dots)
        danger_mask = fos_arr < fos_threshold
        danger_x    = x[danger_mask]
        danger_z    = z_def[danger_mask]
        danger_fos  = fos_arr[danger_mask]
        danger_stress = stress_arr[danger_mask]

        danger_trace = go.Scatter3d(
            x=danger_x,
            y=np.zeros_like(danger_x),
            z=danger_z,
            mode="markers",
            marker=dict(
                size=6,
                color="red",
                symbol="circle",
                line=dict(width=1, color="darkred"),
            ),
            name=f"⚠ FoS < {fos_threshold:.1f}",
            visible=False,
            hovertemplate=(
                "x = %{x:.3f} m<br>"
                "FoS = %{customdata[0]:.3f}<br>"
                "σ = %{customdata[1]:.2f} MPa"
                "<extra>⚠ Danger Zone</extra>"
            ),
            customdata=np.column_stack([danger_fos, danger_stress])
                if len(danger_x) > 0 else np.zeros((0, 2)),
        )

        # Trace 5: Reaction markers
        react_x = list(s.reactions.keys())
        react_labels = [f"R = {R/1e3:.2f} kN" for R in s.reactions.values()]
        reaction_trace = go.Scatter3d(
            x=react_x,
            y=[0] * len(react_x),
            z=[0] * len(react_x),
            mode="markers+text",
            marker=dict(size=9, color="gold", symbol="diamond"),
            text=react_labels,
            textfont=dict(color="gold", size=10),
            textposition="top center",
            name="Reactions",
            hoverinfo="text",
        )

        # Trace 6: Point load arrows
        load_traces = []
        for ld in s.loads:
            if ld["type"] == "point":
                a = ld["a"]
                arrow = go.Scatter3d(
                    x=[a, a], y=[0, 0], z=[s.L * 0.22, 0],
                    mode="lines+markers",
                    line=dict(color="orangered", width=5),
                    marker=dict(size=[6, 0]),
                    name=f"P = {ld['P']/1e3:.1f} kN",
                    hovertemplate=f"Point load {ld['P']/1e3:.1f} kN @ x={a:.2f} m<extra></extra>",
                )
                load_traces.append(arrow)

        all_traces = [
            stress_surface,   # 0  — visible in Stress Map view
            fos_surface,      # 1  — visible in FoS view
            na_trace,         # 2  — always visible
            elastic_trace,    # 3  — always visible
            danger_trace,     # 4  — visible in FoS view
            reaction_trace,   # 5  — always visible
        ] + load_traces        # 6+ — always visible

        n_load_traces = len(load_traces)
        always_on = [True] * (4 + n_load_traces)  # na, elastic, reactions, loads

        def _vis(stress_on, fos_on):
            """Build visibility list for updatemenus."""
            base = [stress_on, fos_on, True, True, fos_on, True]
            base += [True] * n_load_traces
            return base

        # ── Layout and updatemenus toggle ─────────────────────────────────────
        has_danger = int(danger_mask.sum())
        danger_note = (
            f"  ⚠ {has_danger} point(s) with FoS < {fos_threshold:.1f}"
            if has_danger > 0 else f"  ✓ All points FoS ≥ {fos_threshold:.1f}"
        )

        fig = go.Figure(data=all_traces)

        fig.update_layout(
            title=dict(
                text=(
                    f"Beam Industry Suite v7.0 — Stress Contour Map  |  "
                    f"σ_max = {sigma_max:.2f} MPa  |  "
                    f"f_y = {fy_MPa:.1f} MPa  |  "
                    f"FoS_min = {float(fos_arr.min()):.2f}{danger_note}"
                ),
                font=dict(color="white", size=13),
                x=0.01,
            ),
            scene=dict(
                xaxis=dict(
                    title="x — Beam Length (m)",
                    color="white", gridcolor="#333",
                    backgroundcolor="rgb(15,15,25)",
                ),
                yaxis=dict(
                    title="y — Width",
                    color="white", gridcolor="#333",
                    backgroundcolor="rgb(15,15,25)",
                ),
                zaxis=dict(
                    title="z — Deflection (scaled)",
                    color="white", gridcolor="#333",
                    backgroundcolor="rgb(15,15,25)",
                ),
                bgcolor="rgb(15,15,25)",
                camera=dict(eye=dict(x=1.6, y=1.2, z=0.8)),
            ),
            paper_bgcolor="rgb(20,20,30)",
            plot_bgcolor="rgb(20,20,30)",
            font=dict(color="white"),
            legend=dict(
                bgcolor="rgba(30,30,50,0.8)",
                bordercolor="#555",
                borderwidth=1,
                font=dict(color="white"),
            ),
            margin=dict(l=0, r=0, b=0, t=60),
            # ── Toggle buttons: Stress Map | FoS Heatmap ─────────────────────
            updatemenus=[
                dict(
                    type="buttons",
                    direction="left",
                    buttons=[
                        dict(
                            label="📊  Stress Map  (σ)",
                            method="update",
                            args=[
                                {"visible": _vis(True, False)},
                                {"title": {
                                    "text": (
                                        f"Beam Industry Suite v7.0 — "
                                        f"STRESS MAP  |  "
                                        f"σ_max = {sigma_max:.2f} MPa  |  "
                                        f"Colorscale: Jet  "
                                        f"(Blue = low, Red = high)"
                                    ),
                                    "font": {"color": "white", "size": 13},
                                }},
                            ],
                        ),
                        dict(
                            label="🔥  FoS Heatmap",
                            method="update",
                            args=[
                                {"visible": _vis(False, True)},
                                {"title": {
                                    "text": (
                                        f"Beam Industry Suite v7.0 — "
                                        f"FoS HEATMAP  |  "
                                        f"FoS_min = {float(fos_arr.min()):.2f}  |  "
                                        f"Threshold = {fos_threshold:.1f}"
                                        f"{danger_note}"
                                    ),
                                    "font": {"color": "white", "size": 13},
                                }},
                            ],
                        ),
                    ],
                    pad={"r": 10, "t": 10},
                    showactive=True,
                    x=0.0,
                    xanchor="left",
                    y=1.12,
                    yanchor="top",
                    bgcolor="rgba(40,40,60,0.9)",
                    bordercolor="#90caf9",
                    font=dict(color="white", size=12),
                    active=0,
                )
            ],
            # Annotation box: colour-scale key
            annotations=[
                dict(
                    text=(
                        f"<b>Stress Colour Key</b><br>"
                        f"Blue  → 0 MPa (min)<br>"
                        f"Cyan  → {sigma_max*0.25:.1f} MPa<br>"
                        f"Green → {sigma_max*0.5:.1f} MPa<br>"
                        f"Yellow→ {sigma_max*0.75:.1f} MPa<br>"
                        f"Red   → {sigma_max:.1f} MPa (max)<br>"
                        f"<br><b>FoS Key</b><br>"
                        f"Green → FoS ≥ {fos_threshold:.1f} (SAFE)<br>"
                        f"Red   → FoS < {fos_threshold:.1f} (DANGER)"
                    ),
                    align="left",
                    showarrow=False,
                    xref="paper", yref="paper",
                    x=1.13, y=0.98,
                    bordercolor="#555",
                    borderwidth=1,
                    borderpad=6,
                    bgcolor="rgba(20,20,40,0.85)",
                    font=dict(color="white", size=10),
                )
            ],
        )

        fig.show()

    def _export_pdf(self):
        """Generate and save the hardened PDF report (Feature 8)."""
        if self._solver is None or self._check is None:
            messagebox.showwarning("No Data", "Run a calculation first.")
            return
        try:
            mat  = self.db.get_material(self.material_var.get())
            cost = self._cost or self.cost_est.estimate(self._solver, mat)
            opt  = self._opt or {}
            path = self.pdf_rep.generate(
                solver   = self._solver,
                mat      = mat,
                mat_name = self.material_var.get(),
                check    = self._check,
                cost     = cost,
                opt      = opt,
                unit     = self.units,
                username = self.current_user or "N/A",
            )
            self.save_label.configure(
                text=f"PDF saved: {os.path.basename(path)}",
                text_color="#a5d6a7")
        except Exception as e:
            messagebox.showerror("PDF Error", str(e))

    def _export_dxf(self):
        """Export beam geometry to a layered DXF file (Feature 9)."""
        if self._solver is None:
            messagebox.showwarning("No Data", "Run a calculation first.")
            return
        try:
            path = self.cad_exp.export(
                solver   = self._solver,
                mat_name = self.material_var.get(),
            )
            self.save_label.configure(
                text=f"DXF saved: {os.path.basename(path)}",
                text_color="#a5d6a7")
        except Exception as e:
            messagebox.showerror("DXF Error", str(e))


# ═════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = MainApplication()
    app.run()