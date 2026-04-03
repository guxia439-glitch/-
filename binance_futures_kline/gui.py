"""GUI application for Binance Futures K-line viewer."""

import tkinter as tk
from tkinter import ttk, messagebox
import threading

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import mplfinance as mpf

from binance_futures_kline.api import get_perpetual_symbols, get_klines

INTERVALS = [
    ("1 分钟", "1m"),
    ("3 分钟", "3m"),
    ("5 分钟", "5m"),
    ("15 分钟", "15m"),
    ("30 分钟", "30m"),
    ("1 小时", "1h"),
    ("2 小时", "2h"),
    ("4 小时", "4h"),
    ("6 小时", "6h"),
    ("12 小时", "12h"),
    ("1 天", "1d"),
    ("1 周", "1w"),
]

CANDLE_COUNTS = ["50", "100", "200", "500", "1000", "1500"]


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("币安永续合约 K线查看器")
        self.root.geometry("1280x800")
        self.root.minsize(960, 600)

        self.all_symbols = []
        self.filtered_symbols = []

        self._build_ui()
        self._load_symbols()

    # ── UI Construction ──────────────────────────────────────────────

    def _build_ui(self):
        # Main paned window: left panel (symbol list) + right panel (chart)
        paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        # ── Left panel ───────────────────────────────────────────────
        left = ttk.Frame(paned, width=260)
        paned.add(left, weight=0)

        # Search box
        search_frame = ttk.Frame(left)
        search_frame.pack(fill=tk.X, padx=4, pady=(4, 2))
        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search)
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        # Symbol count label
        self.count_label = ttk.Label(left, text="交易对: 加载中...")
        self.count_label.pack(fill=tk.X, padx=4)

        # Symbol listbox with scrollbar
        list_frame = ttk.Frame(left)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL)
        self.symbol_listbox = tk.Listbox(
            list_frame, yscrollcommand=scrollbar.set,
            font=("Consolas", 10), exportselection=False,
        )
        scrollbar.config(command=self.symbol_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.symbol_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.symbol_listbox.bind("<<ListboxSelect>>", self._on_symbol_select)

        # ── Right panel ──────────────────────────────────────────────
        right = ttk.Frame(paned)
        paned.add(right, weight=1)

        # Controls bar
        ctrl = ttk.Frame(right)
        ctrl.pack(fill=tk.X, padx=4, pady=4)

        self.symbol_label = ttk.Label(ctrl, text="请选择交易对", font=("", 12, "bold"))
        self.symbol_label.pack(side=tk.LEFT)

        # Refresh button
        self.refresh_btn = ttk.Button(ctrl, text="刷新", command=self._refresh_chart)
        self.refresh_btn.pack(side=tk.RIGHT, padx=(4, 0))

        # Candle count selector
        ttk.Label(ctrl, text="K线数量:").pack(side=tk.RIGHT, padx=(8, 0))
        self.count_var = tk.StringVar(value="200")
        count_combo = ttk.Combobox(
            ctrl, textvariable=self.count_var,
            values=CANDLE_COUNTS, width=6, state="readonly",
        )
        count_combo.pack(side=tk.RIGHT)

        # Interval selector
        ttk.Label(ctrl, text="周期:").pack(side=tk.RIGHT, padx=(8, 0))
        self.interval_var = tk.StringVar(value="1h")
        interval_combo = ttk.Combobox(
            ctrl, textvariable=self.interval_var,
            values=[label for label, _ in INTERVALS], width=8, state="readonly",
        )
        interval_combo.current(5)  # default "1 小时"
        interval_combo.pack(side=tk.RIGHT)
        interval_combo.bind("<<ComboboxSelected>>", self._on_interval_change)

        # Chart area
        self.chart_frame = ttk.Frame(right)
        self.chart_frame.pack(fill=tk.BOTH, expand=True)

        # Status bar
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(right, textvariable=self.status_var, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, padx=4, pady=(0, 4))

        # Placeholder for matplotlib widgets
        self.canvas = None
        self.toolbar = None
        self.current_symbol = None

    # ── Data Loading ─────────────────────────────────────────────────

    def _load_symbols(self):
        """Load perpetual symbols in a background thread."""
        self.status_var.set("正在从币安获取永续合约交易对列表...")

        def task():
            try:
                symbols = get_perpetual_symbols()
                self.root.after(0, self._on_symbols_loaded, symbols)
            except Exception as e:
                self.root.after(0, lambda: self._show_error(f"获取交易对失败:\n{e}"))

        threading.Thread(target=task, daemon=True).start()

    def _on_symbols_loaded(self, symbols):
        self.all_symbols = symbols
        self.filtered_symbols = list(symbols)
        self._populate_listbox()
        self.status_var.set(f"已加载 {len(symbols)} 个永续合约交易对")

    def _populate_listbox(self):
        self.symbol_listbox.delete(0, tk.END)
        for s in self.filtered_symbols:
            self.symbol_listbox.insert(tk.END, s["symbol"])
        self.count_label.config(text=f"交易对: {len(self.filtered_symbols)} 个")

    # ── Search / Filter ──────────────────────────────────────────────

    def _on_search(self, *_args):
        query = self.search_var.get().upper().strip()
        if not query:
            self.filtered_symbols = list(self.all_symbols)
        else:
            self.filtered_symbols = [
                s for s in self.all_symbols if query in s["symbol"]
            ]
        self._populate_listbox()

    # ── Chart ────────────────────────────────────────────────────────

    def _on_symbol_select(self, _event):
        sel = self.symbol_listbox.curselection()
        if not sel:
            return
        symbol = self.filtered_symbols[sel[0]]["symbol"]
        self.current_symbol = symbol
        self.symbol_label.config(text=symbol)
        self._load_klines(symbol)

    def _on_interval_change(self, _event):
        if self.current_symbol:
            self._load_klines(self.current_symbol)

    def _refresh_chart(self):
        if self.current_symbol:
            self._load_klines(self.current_symbol)

    def _get_selected_interval(self):
        label = self.interval_var.get()
        for l, v in INTERVALS:
            if l == label:
                return v
        return "1h"

    def _load_klines(self, symbol):
        interval = self._get_selected_interval()
        limit = int(self.count_var.get())
        self.status_var.set(f"正在加载 {symbol} {interval} K线数据...")
        self.refresh_btn.config(state=tk.DISABLED)

        def task():
            try:
                df = get_klines(symbol, interval=interval, limit=limit)
                self.root.after(0, self._draw_chart, symbol, interval, df)
            except Exception as e:
                self.root.after(0, lambda: self._show_error(f"获取K线数据失败:\n{e}"))
            finally:
                self.root.after(0, lambda: self.refresh_btn.config(state=tk.NORMAL))

        threading.Thread(target=task, daemon=True).start()

    def _draw_chart(self, symbol, interval, df):
        # Clear previous chart
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        self.canvas = None
        self.toolbar = None

        # Create mplfinance chart
        mc = mpf.make_marketcolors(
            up="#26a69a", down="#ef5350",
            edge="inherit", wick="inherit",
            volume={"up": "#26a69a80", "down": "#ef535080"},
        )
        style = mpf.make_mpf_style(
            base_mpf_style="nightclouds",
            marketcolors=mc,
            gridstyle="-",
            gridcolor="#333333",
            facecolor="#1e1e1e",
        )

        fig, axes = mpf.plot(
            df, type="candle", style=style,
            volume=True, returnfig=True,
            title=f"\n{symbol}  {interval}",
            figsize=(10, 6),
        )

        fig.tight_layout()

        self.canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        self.canvas.draw()

        # Toolbar for zoom/pan
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.chart_frame)
        self.toolbar.update()

        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.status_var.set(
            f"{symbol} | {interval} | {len(df)} 根K线 | "
            f"最新价: {df['Close'].iloc[-1]:.4f}"
        )

        # Close figure to prevent memory leak
        plt.close(fig)

    # ── Helpers ──────────────────────────────────────────────────────

    def _show_error(self, msg):
        self.status_var.set("错误")
        messagebox.showerror("错误", msg)


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
