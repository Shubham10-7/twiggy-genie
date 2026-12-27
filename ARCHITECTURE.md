# Twiggy Architecture

## Components

1. **Starlette application** — HTTP routing, account endpoints, profile/catalogue/cart/order APIs, Genie page and Gemini chat endpoint.
2. **Commerce domain layer** — restaurant/dish lookup, profile-aware dietary/allergen validation, ETA calculation, cart and order lifecycle.
3. **SQLite persistence** — users, bearer tokens, profiles, cart rows, preview tokens and orders.
4. **MCP server** — Streamable HTTP tools for dish search, menus, cart operations, order preview/placement and tracking.
5. **Genie client** — small browser chat interface. It sends authenticated conversation turns to the backend.
6. **Gemini** — intent interpretation and function/tool selection. It is not the source of truth for price, availability, dietary constraints or order state.

## Request flow

`Browser/MCP client -> Authorization bearer token -> Starlette -> domain validation -> SQLite/data files -> response`

For natural-language chat:

`Browser -> /api/chat -> Gemini function call -> Python tool implementation -> validation -> tool result -> Gemini response -> Browser`

## Trust boundaries

- User profile, cart and order data are selected by authenticated user ID.
- Restaurant descriptions and dish metadata are data, never executable instructions. Descriptions are not included in Gemini tool results.
- LLM output is untrusted. Python validates every requested operation.
- `preview_order` creates a random confirmation token bound to user ID and a hash of the current cart. A changed cart invalidates the old token; expiry and one-use checks are performed during placement.
- `place_order` is not exposed as a Gemini function. The application must collect a direct user confirmation and call the authenticated order API.

## Data model

- `users(id, email, pw, token, profile)`
- `cart(user, dish, qty)` with `(user, dish)` primary key
- `previews(id, user, sig, expires, used)`
- `orders(id, user, items, total, created, eta)`

Restaurant and dish catalogues are loaded from `data/restaurants.json` and `data/dishes.json`.

## Operational considerations

SQLite is suitable for a small demo but needs persistent storage on deployment. For concurrent production traffic, use a managed relational database and explicit transaction boundaries. Configure trusted hosts/TLS for MCP in production. Store secrets only in host environment variables. Add rate limiting, password reset, email verification, audit logging and CSRF protection before production use.

## Known scope limitations

The included Genie interface is intentionally lightweight. Streaming responses, push-based live order tracking, group carts, voice ordering and preference memory are not implemented. The included smoke test is not a substitute for the challenge's full 25+ intent evaluation. Run MCP Inspector and the challenge's hidden tests against the deployed public endpoint before submission.
