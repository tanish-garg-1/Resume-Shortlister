def build_results(scored_resumes: list[dict], shortlist_count: int) -> list[dict]:
    """
    Sorts resumes by score descending, assigns verdict (Selected/Rejected),
    and returns them with selected first, then rejected.
    """
    sorted_resumes = sorted(scored_resumes, key=lambda r: r["score"], reverse=True)

    results = []
    for i, resume in enumerate(sorted_resumes):
        verdict = "Selected" if i < shortlist_count else "Rejected"
        results.append({
            "filename": resume["filename"],
            "display_name": resume["display_name"],
            "score": resume["score"],
            "strengths": resume.get("strengths", []),
            "gaps": resume.get("gaps", []),
            "verdict": verdict,
        })

    return results


def split_by_verdict(results: list[dict]) -> tuple[list[dict], list[dict]]:
    selected = [r for r in results if r["verdict"] == "Selected"]
    rejected = [r for r in results if r["verdict"] == "Rejected"]
    return selected, rejected
