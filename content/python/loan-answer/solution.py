def loan(has_job: bool, good_history: bool) -> str:
    if has_job and good_history:
        return "approved"
    if has_job or good_history:
        return "review"
    return "refused"
