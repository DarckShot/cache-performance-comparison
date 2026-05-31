import csv
import random
import time
from dataclasses import dataclass
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle


@dataclass
class ExperimentResult:
    requests: int
    time_no_cache_ms: float
    time_cache_ms: float
    repeats_no_cache: int
    cache_hits: int
    cache_size: int


def slow_calculation(n: int) -> int:
    """Имитация ресурсоемкого вычисления: сумма квадратов с задержкой."""
    total = 0
    for i in range(1, n + 1):
        total += i * i
    # Небольшая задержка, чтобы разница во времени была заметнее.
    time.sleep(0.0002)
    return total


def build_requests(count: int, pool_size: int = 25) -> List[int]:
    """Генерация повторяющихся запросов из небольшого пула для эффекта кэша."""
    random.seed(42 + count)
    pool = [random.randint(200, 800) for _ in range(pool_size)]
    return [random.choice(pool) for _ in range(count)]


def run_without_cache(requests: List[int]) -> Tuple[List[int], float, int]:
    start = time.perf_counter()
    results = [slow_calculation(n) for n in requests]
    elapsed_ms = (time.perf_counter() - start) * 1000

    unique_count = len(set(requests))
    repeats = len(requests) - unique_count
    return results, elapsed_ms, repeats


def run_with_cache(requests: List[int]) -> Tuple[List[int], float, int, int, int]:
    # Простой кэш-словарь: ключ — аргумент, значение — результат вычисления.
    cache: Dict[int, int] = {}
    cache_hits = 0
    computed = 0

    start = time.perf_counter()
    results: List[int] = []
    for n in requests:
        if n in cache:
            cache_hits += 1
            results.append(cache[n])
        else:
            computed += 1
            value = slow_calculation(n)
            cache[n] = value
            results.append(value)
    elapsed_ms = (time.perf_counter() - start) * 1000

    # Повторы — это запросы, которые не запускали новое вычисление.
    repeats = len(requests) - computed
    cache_size = len(cache)
    return results, elapsed_ms, repeats, cache_hits, cache_size


def print_table(rows: List[ExperimentResult]) -> None:
    headers = [
        "Запросы",
        "Без кэша, мс",
        "С кэшем, мс",
        "Повторы (без кэша)",
        "Обращения к кэшу",
        "Размер кэша",
    ]

    col_widths = [len(h) for h in headers]
    for row in rows:
        values = [
            str(row.requests),
            f"{row.time_no_cache_ms:.2f}",
            f"{row.time_cache_ms:.2f}",
            str(row.repeats_no_cache),
            str(row.cache_hits),
            str(row.cache_size),
        ]
        for i, value in enumerate(values):
            col_widths[i] = max(col_widths[i], len(value))

    def format_row(values: List[str]) -> str:
        return " | ".join(value.ljust(col_widths[i]) for i, value in enumerate(values))

    print(format_row(headers))
    print("-+-".join("-" * w for w in col_widths))
    for row in rows:
        print(
            format_row(
                [
                    str(row.requests),
                    f"{row.time_no_cache_ms:.2f}",
                    f"{row.time_cache_ms:.2f}",
                    str(row.repeats_no_cache),
                    str(row.cache_hits),
                    str(row.cache_size),
                ]
            )
        )


def save_csv(rows: List[ExperimentResult], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "запросы",
                "время_без_кэша_мс",
                "время_с_кэшем_мс",
                "повторы_без_кэша",
                "обращения_к_кэшу",
                "размер_кэша",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.requests,
                    f"{row.time_no_cache_ms:.2f}",
                    f"{row.time_cache_ms:.2f}",
                    row.repeats_no_cache,
                    row.cache_hits,
                    row.cache_size,
                ]
            )


def build_graph(rows: List[ExperimentResult], path: str) -> None:
    x = [row.requests for row in rows]
    no_cache = [row.time_no_cache_ms for row in rows]
    with_cache = [row.time_cache_ms for row in rows]

    plt.figure(figsize=(8, 5))
    plt.plot(x, no_cache, marker="o", label="Без кэша")
    plt.plot(x, with_cache, marker="o", label="С кэшем")
    plt.title("Сравнение времени выполнения")
    plt.xlabel("Количество запросов")
    plt.ylabel("Время (мс)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def draw_cache_scheme(path: str) -> None:
    fig, ax = plt.subplots(figsize=(9, 7))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis("off")

    def box(x: float, y: float, text: str) -> Rectangle:
        rect = Rectangle((x, y), 3.6, 1.0, facecolor="#f0f0f0", edgecolor="#333333")
        ax.add_patch(rect)
        ax.text(x + 1.8, y + 0.5, text, ha="center", va="center", fontsize=9)
        return rect

    boxes = {}
    boxes["request"] = box(3.2, 10.5, "Запрос")
    boxes["check"] = box(3.2, 8.7, "Проверка кэша")
    boxes["hit"] = box(0.6, 6.9, "Данные есть в кэше")
    boxes["read"] = box(0.6, 5.1, "Чтение из памяти")
    boxes["miss"] = box(5.8, 6.9, "Данных нет в кэше")
    boxes["compute"] = box(5.8, 5.1, "Выполнение вычисления")
    boxes["store"] = box(5.8, 3.3, "Сохранение в кэш")
    boxes["output"] = box(3.2, 1.5, "Вывод результата")

    def arrow(x1: float, y1: float, x2: float, y2: float) -> None:
        ax.add_patch(
            FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                arrowstyle="->",
                mutation_scale=12,
                linewidth=1,
                color="#333333",
            )
        )

    arrow(5.0, 10.5, 5.0, 9.7)
    arrow(3.2, 9.2, 2.4, 7.9)
    arrow(6.8, 9.2, 7.6, 7.9)
    arrow(2.4, 6.9, 2.4, 6.1)
    arrow(7.6, 6.9, 7.6, 6.1)
    arrow(7.6, 5.1, 7.6, 4.3)
    arrow(2.4, 5.1, 5.0, 2.6)
    arrow(7.6, 3.3, 5.0, 2.6)

    ax.text(2.1, 8.1, "Да", fontsize=8)
    ax.text(7.7, 8.1, "Нет", fontsize=8)

    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()


def main() -> None:
    request_counts = [10, 100, 1000, 5000]
    results: List[ExperimentResult] = []

    for count in request_counts:
        requests = build_requests(count)

        no_cache_values, time_no_cache_ms, repeats_no_cache = run_without_cache(requests)
        cache_values, time_cache_ms, repeats_cache, cache_hits, cache_size = run_with_cache(
            requests
        )

        if no_cache_values != cache_values:
            raise RuntimeError("Несовпадение результатов с кэшем и без кэша")

        results.append(
            ExperimentResult(
                requests=count,
                time_no_cache_ms=time_no_cache_ms,
                time_cache_ms=time_cache_ms,
                repeats_no_cache=repeats_no_cache,
                cache_hits=cache_hits,
                cache_size=cache_size,
            )
        )

    print_table(results)
    save_csv(results, "results.csv")
    build_graph(results, "graph.png")
    draw_cache_scheme("cache_scheme.png")

    print("\nСохранены: results.csv, graph.png, cache_scheme.png")


if __name__ == "__main__":
    main()
