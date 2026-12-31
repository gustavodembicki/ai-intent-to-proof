def split_bill(total_cents, people):
    """Split a bill into one share per person, in cents."""
    return [total_cents // people] * people
