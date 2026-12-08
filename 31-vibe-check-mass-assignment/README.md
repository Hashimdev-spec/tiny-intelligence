# 31 · Vibe Check #11: I made myself admin by adding one word to my signup

A tiny app on localhost with a signup and a profile-update endpoint. The first version saves
signups the quick way: it copies **every field the request sends** into the user record
(`user.update(request.json)`). This bug is called **mass assignment**.

```bash
python mass_assignment.py     # ~1 second, fake users, everything on 127.0.0.1
```

**What I found** (timings from my machine)

| | Vulnerable: `user.update(request.json)` | Fixed: allowlist of fields |
|---|---|---|
| Normal signup | role=user, credits=10 | role=user, credits=10 |
| Signup + `"role": "admin"` | **role=admin** (0.6 ms) | 400 unknown fields: ['role'] |
| 12 sensitive fields (role, plan, credits, email_verified, can_delete_users...) | **12 of 12 accepted** | **0 accepted** |
| Profile update + `"credits": 1000000` | **credits = 1,000,000** | credits stay 10 |

**The fix:** an allowlist. Signup accepts exactly `name`, `email`, `password`; profile updates accept
exactly the fields a user may change. Role, plan, credits and anything else are set by the server only.
Look for code that saves the whole request body: `update(request.json)`, `{...req.body}`, `Model.create(req.body)`.
