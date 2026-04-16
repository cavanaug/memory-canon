---
description: Manage agent memories — remember, list, or forget
---

Perform the memory operation described by the user.

The user invoked `/memory` with these arguments: $ARGUMENTS

Based on the arguments, call the appropriate tool:

- If the arguments start with "remember " or "r " — call `memory_remember` with the remaining text as content. Infer the type and scope from context. Default type=context, scope=project.
- If the arguments are "list" or empty — call `memory_list` and display all results clearly.
- If the arguments start with "forget " or "f " — call `memory_forget` with the remaining text as hint.
- If unsure, ask the user to clarify: "remember <text>", "list", or "forget <hint>".
