"""Собирает фразы из Вордстата: по одному лимиту за исходную фразу."""
import argparse
import csv

from prcy_free import Prcy, PrcyError, cli


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phrases", nargs="+", help="исходные фразы, каждая в кавычках")
    parser.add_argument("--region", type=int, default=225, help="код региона Яндекса, 225 — Россия")
    parser.add_argument("--min", type=int, default=10, help="минимальная частотность")
    parser.add_argument("--minus", default="", help="убрать фразы с этими частями слов, через запятую")
    parser.add_argument("--similar", action="store_true", help="добавить похожие запросы, в них много мусора")
    parser.add_argument("--csv", help="сохранить все фразы в файл")
    parser.add_argument("--top", type=int, default=60, help="сколько фраз показать")
    parser.add_argument("--max", type=float, default=3, help="сколько лимитов можно потратить")
    args = parser.parse_args()
    prcy = Prcy(args.max)
    seeds = list(dict.fromkeys(" ".join(phrase.lower().split()) for phrase in args.phrases))
    tests = prcy.run("wordstatChecker", {
        "keywords": seeds, "types": ["general"], "regions": [args.region], "engine": "yandex",
        "needRelatedPhrases": True, "needIncludingPhrases": True,
    })
    if "wordstatCheckerTool" not in tests:
        raise PrcyError("Вордстат не ответил. Повторите запуск позже.")
    result = tests["wordstatCheckerTool"]["results"]
    found = {}
    for item in result.get("wordstat") or []:
        for value in item["values"]:
            if value.get("count") is not None:
                found[item["keyword"]] = (value["count"], item["keyword"], "исходная")
    sources = [("includingPhrasesWordstat", "вложенная")]
    if args.similar:
        sources.append(("relatedPhrasesWordstat", "похожая"))
    for field, kind in sources:
        for group in result.get(field) or []:
            for row in group["phrases"]:
                found.setdefault(row["phrase"], (row["count"], group["keyword"], kind))
    minus = [part.strip().lower() for part in args.minus.split(",") if part.strip()]
    rows = [
        (phrase, *data) for phrase, data in found.items()
        if data[2] == "исходная"
        or data[0] >= args.min and not any(part in phrase for part in minus)
    ]
    rows.sort(key=lambda row: -row[1])
    missing = [seed for seed in seeds if seed not in found]
    if missing:
        print("Нет данных:", ", ".join(missing))
    print(f"Фраз: {len(rows)}. Частотность широкая, в месяц.")
    for phrase, count, seed, kind in rows[:args.top]:
        print(f"{count}\t{phrase}\t{kind}, из «{seed}»")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow(["фраза", "частотность", "исходная фраза", "тип"])
            writer.writerows(rows)
        print(f"Все фразы сохранены: {args.csv}")
    print(prcy.report())


if __name__ == "__main__":
    cli(main)
