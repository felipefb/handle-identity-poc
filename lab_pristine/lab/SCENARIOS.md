# Source behavior

The Brújula portal is a read-only synthetic source. Log in as `alder` or `birch`, password `demo`. Each session sees only its own broker book. Restarting the server clears sessions and selects the source date; it does not change your POC or Cobro state.

```sh
python3 lab/portal.py --port 8765 --as-of 2026-11-02 --scenario normal
```

Defaults are `--as-of 2026-11-09 --scenario normal`. Choose either supplied date. Customers, policies and receipts have HTML and `/api/` routes, with page size 10 and `?page=N`. Each record also has a detail route. Account selection comes from login, not query parameters.

| Scenario | Behavior |
| --- | --- |
| `normal` | Both broker logins and all supplied records are available. |
| `failure` | Alder's second receipts page and its detail records return 503. |
| `drift` | Alder's second receipts page uses `items` instead of `receipts`; its HTML amount heading changes. |
| `code` | Birch login asks for a one-time code. The local broker inbox is `lab/mailbox/birch-code.txt`. Submit it on the page, or to `/login/code` with `username` and `code`. A wrong code returns 401. A used code cannot be reused. |

These are investigation tools, not required features. The portal has no real carrier connection, CAPTCHA or email delivery. `captures/` describes what the supplied nightly captures managed; a successful portal session now does not change that historical record.
