"""Deliver newly detected carrier payments to the sandbox CRM."""
from crm import apply, ledger


def crm_push(ctx):
    state = ctx.state
    if state.get('fence', 'crm'):
        return dict(skipped='in_flight')
    pushed = ledger(state)
    for payment in sorted(state.all('payments'), key=lambda r: r['seq']):
        if payment['receipt_id'] in pushed:
            continue
        state.put('fence', 'crm', dict(receipt_id=payment['receipt_id'], since=state.get('clock', 'utc')))
        for attempt in range(3):
            try:
                apply(state, payment)
                state.put('fence', 'crm', None)
                break
            except TimeoutError:
                # Three attempts cover transient service delays; retain the fence if unresolved.
                if attempt == 2:
                    return dict(skipped='in_flight', attempts=3)
        ctx.checkpoint('crm_push.after_payment')
    return dict(recorded=len(state.all('payments')))
