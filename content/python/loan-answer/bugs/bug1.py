def loan(has_job: bool, good_history: bool) -> str:
    if has_job:
        return "approved"
    if has_job or good_history:
        return "review"
    return "refused"
