import traceback
from datetime import datetime


def _header(label: str) -> str:
    line = "=" * 60
    return f"\n{line}\n[CHECKPOINT] {label}\n{line}"


def log_checkpoint(step: str, details: dict = None):
    print(_header(step))
    if details:
        for key, value in details.items():
            print(f"  {key}: {value}")
    print(f"  Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def log_error(step: str, error: Exception, extra: dict = None):
    print(_header(f"ERROR — {step}"))
    print(f"  Error Type: {type(error).__name__}")
    print(f"  Message: {str(error)}")
    if extra:
        for key, value in extra.items():
            print(f"  {key}: {value}")
    print("  Traceback:")
    traceback.print_exc()
    print(f"  Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


def log_pdf_validation(results: list[dict]):
    print(_header("PDF Validation"))
    passed = sum(1 for r in results if r["valid"])
    print(f"  Total files: {len(results)}")
    print(f"  Passed: {passed}/{len(results)}")
    for r in results:
        status = "PASS" if r["valid"] else "FAIL"
        print(f"  [{status}] {r['filename']}: {r.get('message', 'OK')}")


def log_web_search(query1: str, query2: str, summary: str):
    print(_header("Web Search Complete"))
    print(f"  Query 1: {query1}")
    print(f"  Query 2: {query2}")
    print(f"  Result Summary (first 500 chars): {summary[:500]}")


def log_parameters(parameters: list[dict]):
    print(_header("Parameters Generated"))
    total_weight = sum(p["weight"] for p in parameters)
    for p in parameters:
        print(f"  - {p['name']}: {p['weight']}%")
    print(f"  Total Weight: {total_weight}")


def log_extraction(results: list[dict]):
    print(_header("PDF Extraction Complete"))
    for r in results:
        chars = len(r.get("text", ""))
        print(f"  - {r['filename']}: {chars} characters extracted")


def log_score(filename: str, score: float, parameter_scores: list[dict] = None):
    print(_header(f"Scored: {filename}"))
    print(f"  Overall Score: {score}/100")
    if parameter_scores:
        print("  Parameter Breakdown:")
        for p in parameter_scores:
            bar = "█" * int(p["score"]) + "░" * (10 - int(p["score"]))
            print(f"    {p['name']:<35} {bar}  {p['score']}/10")


def log_export(filepath: str):
    print(_header("Excel Export Complete"))
    print(f"  File: {filepath}")
