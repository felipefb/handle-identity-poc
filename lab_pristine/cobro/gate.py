"""Approval check used by the draft endpoint before writing to the local outbox."""
from dn7 import normalized


def check(draft, receipt, do_not_contact):
    if receipt and receipt['status'] == 'paid':
        return False, 'The receipt is already paid.'
    blocked = {(r['broker'], r['name_key']) for r in do_not_contact}
    if (draft['broker'], normalized(draft['recipient'])) in blocked:
        return False, 'This customer is on the do-not-contact list.'
    if receipt and receipt['reminder_kind'] == 'group_contribution':
        return True, 'Ready for a group contribution request in the local outbox.'
    return True, 'Ready for the local outbox.'
