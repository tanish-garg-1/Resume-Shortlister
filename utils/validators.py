from config import MIN_RESUMES, MAX_RESUMES


def validate_file_count(num_files: int) -> tuple[bool, str]:
    if num_files < MIN_RESUMES:
        return False, f"Please upload at least {MIN_RESUMES} resumes. You uploaded {num_files}."
    if num_files > MAX_RESUMES:
        return False, f"Maximum {MAX_RESUMES} resumes allowed. You uploaded {num_files}."
    return True, ""


def validate_shortlist_count(shortlist_count: int, total_files: int) -> tuple[bool, str]:
    if shortlist_count < 1:
        return False, "Shortlist count must be at least 1."
    if shortlist_count >= total_files:
        return (
            False,
            f"Shortlist count must be less than total uploaded resumes ({total_files}). "
            f"Please enter a number between 1 and {total_files - 1}.",
        )
    return True, ""


def validate_text_inputs(company_name: str, job_profile: str) -> tuple[bool, str]:
    if not company_name or not company_name.strip():
        return False, "Company name cannot be empty."
    if not job_profile or not job_profile.strip():
        return False, "Job profile cannot be empty."
    return True, ""
