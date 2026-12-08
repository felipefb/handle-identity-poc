"""Approval check used by the draft endpoint before writing to the local outbox."""
from dn7 import identity, normalized


def blocked_by_stable_id(draft, do_not_contact, book):
    """D10 #1: do-not-contact by stable customer id (only with the stable-id ledger, i.e. rule v2+).

    The draft's customer is found through its record (to_record) or by following its id; it is blocked
    if any member of that customer is a DNC record or carries the CRM do_not_contact=Y flag.
    """
    if not book or not book.get('ledger'):
        return False
    cid = (book['by_record'].get(draft.get('to_record') or '')
           or identity.follow(book['ledger'], draft['customer_id'])[0])
    customer = book['customers'].get(cid)
    if not customer:
        return False
    members = {f"{r['source']}/{r['broker']}/{r['ref']}" for r in customer['records']}
    return (bool(members & {r.get('record') for r in do_not_contact})
            or any(r.get('do_not_contact') == 'Y' for r in customer['records']))


def check(draft, receipt, do_not_contact, book=None):
    if receipt and receipt['status'] == 'paid':
        return False, 'The receipt is already paid.'
    blocked = {(r['broker'], r['name_key']) for r in do_not_contact}
    if (draft['broker'], normalized(draft['recipient'])) in blocked:
        return False, 'This customer is on the do-not-contact list.'
    if blocked_by_stable_id(draft, do_not_contact, book):
        return False, 'This customer is on the do-not-contact list (matched by customer id).'
    if receipt and receipt['reminder_kind'] == 'group_contribution':
        return True, 'Ready for a group contribution request in the local outbox.'
    return True, 'Ready for the local outbox.'
