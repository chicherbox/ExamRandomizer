from pathlib import Path
import random
import tkinter as tk
from tkinter import messagebox, ttk


PROGRAM_DIR = Path(__file__).resolve().parent
LIST_FILE = PROGRAM_DIR / "list.txt"
QUEUE_NAMES = ("Первая очередь", "Серединка", "В конец")


class ExamRandomizer:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Рандомайзер очереди на экзамен")
        self.root.geometry("760x780")
        self.root.minsize(560, 580)

        self.people: list[tuple[int, str]] = []
        self.queue_vars: list[tuple[int, tk.StringVar]] = []
        self.last_order: list[str] = []

        self._build_ui()
        self.load_list()

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, padx=18, pady=16)
        outer.pack(fill="both", expand=True)

        tk.Label(
            outer,
            text="Рандомайзер очереди на экзамен",
            font=("TkDefaultFont", 17, "bold"),
        ).pack(anchor="w")
        tk.Label(
            outer,
            text=f"Список автоматически загружается из файла:\n{LIST_FILE}",
            justify="left",
            fg="#526174",
        ).pack(anchor="w", pady=(5, 12))

        controls = tk.Frame(outer)
        controls.pack(fill="x", pady=(0, 8))
        tk.Button(controls, text="Обновить список", command=self.load_list).pack(side="left")
        tk.Button(controls, text="Всех в первую", command=lambda: self.set_all(QUEUE_NAMES[0])).pack(side="left", padx=(8, 0))
        tk.Button(controls, text="Всех в серединку", command=lambda: self.set_all(QUEUE_NAMES[1])).pack(side="left", padx=(8, 0))
        tk.Button(controls, text="Всех в конец", command=lambda: self.set_all(QUEUE_NAMES[2])).pack(side="left", padx=(8, 0))

        self.count_label = tk.Label(outer, text="", anchor="w", fg="#526174")
        self.count_label.pack(fill="x", pady=(0, 6))

        list_frame = tk.Frame(outer, bd=1, relief="solid")
        list_frame.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(list_frame, highlightthickness=0)
        scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.rows_frame = tk.Frame(self.canvas)
        self.rows_frame.bind(
            "<Configure>",
            lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas_window = self.canvas.create_window((0, 0), window=self.rows_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.bind(
            "<Configure>",
            lambda event: self.canvas.itemconfigure(self.canvas_window, width=event.width),
        )
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        tk.Label(
            outer,
            text="Для каждого участника выберите одну из трёх очередей. Очерёдность внутри каждой группы будет случайной.",
            wraplength=710,
            justify="left",
            fg="#526174",
        ).pack(anchor="w", pady=(10, 8))
        tk.Button(
            outer,
            text="Сформировать очереди",
            command=self.form_queues,
            bg="#2457c5",
            fg="white",
            activebackground="#1c469e",
            activeforeground="white",
            padx=12,
            pady=7,
        ).pack(anchor="w")

        self.result_frame = tk.LabelFrame(outer, text="Результат", padx=10, pady=8)
        self.result_frame.pack(fill="both", expand=True, pady=(12, 0))
        self.result_text = tk.Text(self.result_frame, height=13, wrap="word", state="disabled")
        self.result_text.pack(fill="both", expand=True)
        tk.Button(self.result_frame, text="Скопировать очереди", command=self.copy_result).pack(anchor="e", pady=(7, 0))

    def _on_mousewheel(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def load_list(self) -> None:
        if not LIST_FILE.exists():
            messagebox.showerror(
                "Файл не найден",
                f"Рядом с программой не найден файл list.txt.\nСоздайте его и добавьте ФИО — по одному на строку.\n\nПуть: {LIST_FILE}",
            )
            self.people = []
            self._render_people()
            self._set_result("")
            return

        try:
            names = [
                line.strip()
                for line in LIST_FILE.read_text(encoding="utf-8-sig").splitlines()
                if line.strip() and not line.lstrip().startswith("#")
            ]
        except OSError as exc:
            messagebox.showerror("Не удалось прочитать list.txt", str(exc))
            return

        # Duplicate names remain separate participants.
        self.people = list(enumerate(names))
        self._render_people()
        self._set_result("")

    def _render_people(self) -> None:
        for child in self.rows_frame.winfo_children():
            child.destroy()
        self.queue_vars = []

        if not self.people:
            tk.Label(
                self.rows_frame,
                text="Список пуст. Добавьте ФИО в list.txt, по одному на строку.",
                fg="#526174",
                padx=10,
                pady=12,
            ).pack(anchor="w")
        else:
            header = tk.Frame(self.rows_frame, padx=8, pady=6)
            header.pack(fill="x")
            tk.Label(header, text="Участник", font=("TkDefaultFont", 10, "bold"), anchor="w").pack(side="left", fill="x", expand=True)
            tk.Label(header, text="Очередь", font=("TkDefaultFont", 10, "bold"), width=20, anchor="w").pack(side="right")

            for person_id, name in self.people:
                row = tk.Frame(self.rows_frame, padx=8, pady=3)
                row.pack(fill="x")
                tk.Label(row, text=name, anchor="w").pack(side="left", fill="x", expand=True)
                queue_var = tk.StringVar(value=QUEUE_NAMES[1])
                self.queue_vars.append((person_id, queue_var))
                selector = ttk.Combobox(
                    row,
                    textvariable=queue_var,
                    values=QUEUE_NAMES,
                    state="readonly",
                    width=18,
                )
                selector.pack(side="right", padx=(8, 0))
                queue_var.trace_add("write", self._update_count)

        self._update_count()

    def _update_count(self, *_args: object) -> None:
        counts = {queue: 0 for queue in QUEUE_NAMES}
        for _person_id, var in self.queue_vars:
            if var.get() in counts:
                counts[var.get()] += 1
        self.count_label.config(
            text=(
                f"Всего: {len(self.people)}   |   Первая очередь: {counts[QUEUE_NAMES[0]]}"
                f"   |   Серединка: {counts[QUEUE_NAMES[1]]}"
                f"   |   В конец: {counts[QUEUE_NAMES[2]]}"
            )
        )

    def set_all(self, queue_name: str) -> None:
        for _person_id, var in self.queue_vars:
            var.set(queue_name)

    def form_queues(self) -> None:
        if not self.people:
            messagebox.showinfo("Нет участников", "Заполните list.txt и нажмите «Обновить список».")
            return

        assignment = {person_id: var.get() for person_id, var in self.queue_vars}
        groups: dict[str, list[str]] = {queue: [] for queue in QUEUE_NAMES}
        for person_id, name in self.people:
            groups[assignment[person_id]].append(name)
        for group in groups.values():
            random.shuffle(group)

        lines: list[str] = []
        sequence = 1
        for queue_name in QUEUE_NAMES:
            lines.append(queue_name)
            group = groups[queue_name]
            if group:
                for name in group:
                    lines.append(f"{sequence}. {name}")
                    sequence += 1
            else:
                lines.append("—")
            lines.append("")

        self.last_order = [name for queue in QUEUE_NAMES for name in groups[queue]]
        self._set_result("\n".join(lines).rstrip())
        self.last_order = [name for queue in QUEUE_NAMES for name in groups[queue]]

    def _set_result(self, text: str) -> None:
        self.result_text.config(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", text)
        self.result_text.config(state="disabled")
        if not text:
            self.last_order = []

    def copy_result(self) -> None:
        text = self.result_text.get("1.0", "end").strip()
        if not text:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        messagebox.showinfo("Скопировано", "Очереди скопированы в буфер обмена.")


def main() -> None:
    root = tk.Tk()
    ExamRandomizer(root)
    root.mainloop()


if __name__ == "__main__":
    main()