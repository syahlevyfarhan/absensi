"""Tema & komponen UI bersama (warna, font, tombol, style tabel)."""
import tkinter as tk
from tkinter import ttk

# ---- Palet warna (skema Teal / Emerald) ----
BG = "#f0fdfa"        # latar utama (mint sangat muda)
CARD = "#ffffff"      # latar kartu
PRIMARY = "#0d9488"   # teal (aksen utama)
PRIMARY_DARK = "#0f766e"
ACCENT = "#14b8a6"    # teal terang (tombol sekunder, mis. logout)
TEXT = "#134e4a"      # teks gelap kehijauan
MUTED = "#64748b"     # teks abu
SUCCESS = "#22c55e"   # hijau
WARNING = "#f59e0b"   # oranye
DANGER = "#e11d48"    # merah rose
INFO = "#0284c7"      # biru
BORDER = "#cbd5e1"    # garis tepi input/kartu
ROW_ALT = "#ecfdf5"   # baris ganjil tabel
ON_PRIMARY_MUTED = "#99f6e4"  # teks redup di atas header teal

FONT = "Calibri"


def setup_styles(root):
    """Atur tema global + style Treeview. Panggil sekali saat app mulai."""
    root.configure(bg=BG)
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Treeview",
        rowheight=32,
        font=(FONT, 11),
        background=CARD,
        fieldbackground=CARD,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        font=(FONT, 11, "bold"),
        background=PRIMARY,
        foreground="white",
        relief="flat",
        padding=8,
    )
    style.map("Treeview.Heading", background=[("active", PRIMARY_DARK)])
    style.map("Treeview", background=[("selected", ACCENT)],
              foreground=[("selected", "white")])
    return style


def make_button(parent, text, command, color=PRIMARY, width=16, fg="white"):
    """Tombol flat modern + efek hover."""
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        font=(FONT, 11, "bold"),
        bg=color,
        fg=fg,
        activebackground=color,
        activeforeground=fg,
        relief="flat",
        cursor="hand2",
        width=width,
        bd=0,
        padx=6,
        pady=9,
    )

    def _on_enter(_):
        btn.configure(bg=_darken(color))

    def _on_leave(_):
        btn.configure(bg=color)

    btn.bind("<Enter>", _on_enter)
    btn.bind("<Leave>", _on_leave)
    return btn


def stat_card(parent, judul, nilai, warna=PRIMARY):
    """Kartu statistik dengan aksen di ATAS dan angka di atas judul.
    Return (frame, label_nilai) supaya nilainya bisa di-update."""
    card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER,
                    highlightthickness=1)
    bar = tk.Frame(card, bg=warna, height=4)
    bar.pack(fill="x")
    isi = tk.Frame(card, bg=CARD, padx=16, pady=14)
    isi.pack(fill="both", expand=True)
    lbl = tk.Label(isi, text=str(nilai), font=(FONT, 22, "bold"),
                   bg=CARD, fg=warna)
    lbl.pack(anchor="w")
    tk.Label(isi, text=judul.upper(), font=(FONT, 9, "bold"),
             bg=CARD, fg=MUTED).pack(anchor="w")
    return card, lbl


def _darken(hex_color, factor=0.85):
    """Gelapkan warna hex sedikit (buat efek hover)."""
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (int(c * factor) for c in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"
