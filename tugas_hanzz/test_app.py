import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

DB_NAME = "absensi.db"

# ── Database ──────────────────────────────────────────────────────────────────

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS karyawan (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL UNIQUE,
                divisi TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS absensi (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                karyawan_id INTEGER NOT NULL,
                tanggal     TEXT NOT NULL,
                jam_masuk   TEXT,
                jam_keluar  TEXT,
                FOREIGN KEY (karyawan_id) REFERENCES karyawan(id)
            )
        """)
        conn.commit()

def get_karyawan():
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("SELECT id, nama, divisi FROM karyawan ORDER BY nama").fetchall()

def tambah_karyawan(nama, divisi):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("INSERT INTO karyawan (nama, divisi) VALUES (?, ?)", (nama, divisi))
        conn.commit()

def hapus_karyawan(karyawan_id):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM absensi WHERE karyawan_id = ?", (karyawan_id,))
        conn.execute("DELETE FROM karyawan WHERE id = ?", (karyawan_id,))
        conn.commit()

def absen_masuk(karyawan_id):
    tanggal = datetime.now().strftime("%Y-%m-%d")
    jam = datetime.now().strftime("%H:%M:%S")
    with sqlite3.connect(DB_NAME) as conn:
        existing = conn.execute(
            "SELECT id, jam_masuk FROM absensi WHERE karyawan_id=? AND tanggal=?",
            (karyawan_id, tanggal)
        ).fetchone()
        if existing:
            return False, "Sudah absen masuk hari ini."
        conn.execute(
            "INSERT INTO absensi (karyawan_id, tanggal, jam_masuk) VALUES (?, ?, ?)",
            (karyawan_id, tanggal, jam)
        )
        conn.commit()
    return True, f"Absen masuk tercatat: {jam}"

def absen_keluar(karyawan_id):
    tanggal = datetime.now().strftime("%Y-%m-%d")
    jam = datetime.now().strftime("%H:%M:%S")
    with sqlite3.connect(DB_NAME) as conn:
        row = conn.execute(
            "SELECT id, jam_keluar FROM absensi WHERE karyawan_id=? AND tanggal=?",
            (karyawan_id, tanggal)
        ).fetchone()
        if not row:
            return False, "Belum absen masuk hari ini."
        if row[1]:
            return False, "Sudah absen keluar hari ini."
        conn.execute(
            "UPDATE absensi SET jam_keluar=? WHERE id=?",
            (jam, row[0])
        )
        conn.commit()
    return True, f"Absen keluar tercatat: {jam}"

def get_laporan(tanggal_filter=None):
    sql = """
        SELECT k.nama, k.divisi, a.tanggal, a.jam_masuk, a.jam_keluar
        FROM absensi a
        JOIN karyawan k ON k.id = a.karyawan_id
    """
    params = ()
    if tanggal_filter:
        sql += " WHERE a.tanggal = ?"
        params = (tanggal_filter,)
    sql += " ORDER BY a.tanggal DESC, k.nama"
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute(sql, params).fetchall()

# ── App ───────────────────────────────────────────────────────────────────────

class AbsensiApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistem Absensi")
        self.root.geometry("1000x820")
        self.root.resizable(False, False)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook.Tab", padding=[12, 6], font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("TButton", padding=[8, 4])

        notebook = ttk.Notebook(root)
        notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_absen = ttk.Frame(notebook)
        self.tab_karyawan = ttk.Frame(notebook)
        self.tab_laporan = ttk.Frame(notebook)

        notebook.add(self.tab_absen, text="  Absensi  ")
        notebook.add(self.tab_karyawan, text="  Karyawan  ")
        notebook.add(self.tab_laporan, text="  Laporan  ")

        self._build_absen()
        self._build_karyawan()
        self._build_laporan()

        self._refresh_karyawan_list()
        self._refresh_combo()
        self._load_laporan()

    # ── Tab Absensi ───────────────────────────────────────────────────────────

    def _build_absen(self):
        f = self.tab_absen
        ttk.Label(f, text="Rekam Kehadiran", style="Header.TLabel").pack(pady=(16, 4))

        info_frame = ttk.Frame(f)
        info_frame.pack(pady=4)
        ttk.Label(info_frame, text="Tanggal:").grid(row=0, column=0, sticky="e", padx=4)
        self.lbl_tanggal = ttk.Label(info_frame, text="")
        self.lbl_tanggal.grid(row=0, column=1, sticky="w")
        ttk.Label(info_frame, text="Waktu:").grid(row=1, column=0, sticky="e", padx=4)
        self.lbl_jam = ttk.Label(info_frame, text="")
        self.lbl_jam.grid(row=1, column=1, sticky="w")
        self._tick()

        sel_frame = ttk.Frame(f)
        sel_frame.pack(pady=12)
        ttk.Label(sel_frame, text="Pilih Karyawan:").grid(row=0, column=0, padx=6)
        self.combo_karyawan = ttk.Combobox(sel_frame, state="readonly", width=28)
        self.combo_karyawan.grid(row=0, column=1, padx=6)

        btn_frame = ttk.Frame(f)
        btn_frame.pack(pady=8)
        ttk.Button(btn_frame, text="Absen Masuk", command=self._do_absen_masuk, width=18).grid(row=0, column=0, padx=12)
        ttk.Button(btn_frame, text="Absen Keluar", command=self._do_absen_keluar, width=18).grid(row=0, column=1, padx=12)

        self.lbl_status = ttk.Label(f, text="", foreground="green", font=("Segoe UI", 10))
        self.lbl_status.pack(pady=6)

        # Mini tabel hari ini
        ttk.Label(f, text="Kehadiran Hari Ini", style="Header.TLabel").pack(pady=(10, 2))
        cols = ("Nama", "Divisi", "Masuk", "Keluar")
        self.tree_hari = ttk.Treeview(f, columns=cols, show="headings", height=6)
        for c in cols:
            self.tree_hari.heading(c, text=c)
            self.tree_hari.column(c, width=150 if c == "Nama" else 110, anchor="center")
        self.tree_hari.pack(padx=10, pady=4)
        self._refresh_hari_ini()

    def _tick(self):
        now = datetime.now()
        self.lbl_tanggal.config(text=now.strftime("%d %B %Y"))
        self.lbl_jam.config(text=now.strftime("%H:%M:%S"))
        self.root.after(1000, self._tick)

    def _selected_karyawan_id(self):
        idx = self.combo_karyawan.current()
        if idx < 0:
            return None
        return self._karyawan_data[idx][0]

    def _do_absen_masuk(self):
        kid = self._selected_karyawan_id()
        if not kid:
            messagebox.showwarning("Peringatan", "Pilih karyawan terlebih dahulu.")
            return
        ok, msg = absen_masuk(kid)
        self.lbl_status.config(text=msg, foreground="green" if ok else "red")
        self._refresh_hari_ini()

    def _do_absen_keluar(self):
        kid = self._selected_karyawan_id()
        if not kid:
            messagebox.showwarning("Peringatan", "Pilih karyawan terlebih dahulu.")
            return
        ok, msg = absen_keluar(kid)
        self.lbl_status.config(text=msg, foreground="green" if ok else "red")
        self._refresh_hari_ini()

    def _refresh_hari_ini(self):
        for row in self.tree_hari.get_children():
            self.tree_hari.delete(row)
        hari_ini = datetime.now().strftime("%Y-%m-%d")
        for row in get_laporan(hari_ini):
            self.tree_hari.insert("", "end", values=(row[0], row[1] or "-", row[3] or "-", row[4] or "-"))

    # ── Tab Karyawan ──────────────────────────────────────────────────────────

    def _build_karyawan(self):
        f = self.tab_karyawan
        ttk.Label(f, text="Manajemen Karyawan", style="Header.TLabel").pack(pady=(16, 4))

        form = ttk.Frame(f)
        form.pack(pady=8)
        ttk.Label(form, text="Nama:").grid(row=0, column=0, sticky="e", padx=4, pady=4)
        self.entry_nama = ttk.Entry(form, width=24)
        self.entry_nama.grid(row=0, column=1, padx=4)
        ttk.Label(form, text="Divisi:").grid(row=1, column=0, sticky="e", padx=4, pady=4)
        self.entry_divisi = ttk.Entry(form, width=24)
        self.entry_divisi.grid(row=1, column=1, padx=4)
        ttk.Button(form, text="Tambah Karyawan", command=self._tambah_karyawan).grid(row=2, column=0, columnspan=2, pady=8)

        ttk.Separator(f, orient="horizontal").pack(fill="x", padx=20, pady=4)

        cols = ("ID", "Nama", "Divisi")
        self.tree_karyawan = ttk.Treeview(f, columns=cols, show="headings", height=9)
        self.tree_karyawan.heading("ID", text="ID")
        self.tree_karyawan.column("ID", width=50, anchor="center")
        self.tree_karyawan.heading("Nama", text="Nama")
        self.tree_karyawan.column("Nama", width=220)
        self.tree_karyawan.heading("Divisi", text="Divisi")
        self.tree_karyawan.column("Divisi", width=200)
        self.tree_karyawan.pack(padx=10)

        ttk.Button(f, text="Hapus Karyawan Terpilih", command=self._hapus_karyawan).pack(pady=6)

    def _tambah_karyawan(self):
        nama = self.entry_nama.get().strip()
        divisi = self.entry_divisi.get().strip()
        if not nama:
            messagebox.showwarning("Peringatan", "Nama tidak boleh kosong.")
            return
        try:
            tambah_karyawan(nama, divisi)
            self.entry_nama.delete(0, "end")
            self.entry_divisi.delete(0, "end")
            self._refresh_karyawan_list()
            self._refresh_combo()
            messagebox.showinfo("Sukses", f"Karyawan '{nama}' berhasil ditambahkan.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", f"Nama '{nama}' sudah terdaftar.")

    def _hapus_karyawan(self):
        sel = self.tree_karyawan.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih karyawan yang ingin dihapus.")
            return
        values = self.tree_karyawan.item(sel[0])["values"]
        kid, nama = values[0], values[1]
        if not messagebox.askyesno("Konfirmasi", f"Hapus karyawan '{nama}' beserta seluruh data absensinya?"):
            return
        hapus_karyawan(kid)
        self._refresh_karyawan_list()
        self._refresh_combo()

    def _refresh_karyawan_list(self):
        for row in self.tree_karyawan.get_children():
            self.tree_karyawan.delete(row)
        self._karyawan_data = get_karyawan()
        for k in self._karyawan_data:
            self.tree_karyawan.insert("", "end", values=k)

    def _refresh_combo(self):
        if not hasattr(self, "_karyawan_data"):
            self._karyawan_data = get_karyawan()
        self.combo_karyawan["values"] = [k[1] for k in self._karyawan_data]
        if self._karyawan_data:
            self.combo_karyawan.current(0)

    # ── Tab Laporan ───────────────────────────────────────────────────────────

    def _build_laporan(self):
        f = self.tab_laporan
        ttk.Label(f, text="Laporan Absensi", style="Header.TLabel").pack(pady=(16, 4))

        filter_frame = ttk.Frame(f)
        filter_frame.pack(pady=6)
        ttk.Label(filter_frame, text="Filter Tanggal (YYYY-MM-DD):").grid(row=0, column=0, padx=4)
        self.entry_filter = ttk.Entry(filter_frame, width=14)
        self.entry_filter.grid(row=0, column=1, padx=4)
        ttk.Button(filter_frame, text="Tampilkan", command=self._load_laporan).grid(row=0, column=2, padx=4)
        ttk.Button(filter_frame, text="Semua", command=self._reset_laporan).grid(row=0, column=3, padx=4)

        cols = ("Nama", "Divisi", "Tanggal", "Masuk", "Keluar")
        self.tree_laporan = ttk.Treeview(f, columns=cols, show="headings", height=14)
        widths = {"Nama": 170, "Divisi": 130, "Tanggal": 110, "Masuk": 90, "Keluar": 90}
        for c in cols:
            self.tree_laporan.heading(c, text=c)
            self.tree_laporan.column(c, width=widths[c], anchor="center")

        sb = ttk.Scrollbar(f, orient="vertical", command=self.tree_laporan.yview)
        self.tree_laporan.configure(yscrollcommand=sb.set)
        self.tree_laporan.pack(side="left", padx=(10, 0), pady=4, fill="both", expand=True)
        sb.pack(side="left", pady=4, fill="y")

    def _load_laporan(self):
        tanggal = self.entry_filter.get().strip() or None
        rows = get_laporan(tanggal)
        for r in self.tree_laporan.get_children():
            self.tree_laporan.delete(r)
        for row in rows:
            self.tree_laporan.insert("", "end", values=(row[0], row[1] or "-", row[2], row[3] or "-", row[4] or "-"))

    def _reset_laporan(self):
        self.entry_filter.delete(0, "end")
        self._load_laporan()


# ── Entry Point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    root = tk.Tk()
    app = AbsensiApp(root)
    root.mainloop()
