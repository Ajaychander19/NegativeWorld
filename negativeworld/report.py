import csv
import json


def save_results(output, rows, metadata):
    output.mkdir(parents=True, exist_ok=True)
    negative = [row for row in rows if row["sentiment"] == "negative"]
    report = {**metadata, "mentions_analyzed": len(rows), "negative_count": len(negative),
              "negative_percentage": round(100 * len(negative) / len(rows), 1) if rows else 0,
              "comments": rows}
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    fields = ["id", "created_utc", "body", "analyzed_text", "compound", "sentiment", "permalink"]
    with (output / "negative_comments.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in negative:
            writer.writerow({key: "'" + value if isinstance(value, str) and value.startswith(
                ("=", "+", "-", "@", "\t", "\r")) else value for key, value in row.items()})
    return report
