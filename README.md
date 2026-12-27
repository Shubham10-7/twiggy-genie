# Twiggy — Commerce API, MCP server and Gemini Genie

Twiggy is a restaurant ordering demo built around a Python commerce service, authenticated MCP tools, and a Gemini-powered chat agent. Restaurant and dish descriptions are treated as untrusted data. Safety and ordering rules are enforced in Python, not delegated to the LLM.

## Requirements

- Python 3.10+
- A Gemini API key for `/genie` and `/api/chat`
- Internet access from the deployed server to Google's Gemini API

## Run locally

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# macOS/Linux
export GEMINI_API_KEY="your-key"
export DB="twiggy.db"
# Windows PowerShell
$env:GEMINI_API_KEY="your-key"
$env:DB="twiggy.db"

uvicorn app:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000/genie`. Create a test token:

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'
```

Use the returned token as `Authorization: Bearer <token>`.

## HTTP API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/signup` | Create account with email/password/profile |
| POST | `/api/login` | Authenticate account |
| POST | `/api/eval/token` | Create evaluation user and bearer token |
| GET/PATCH | `/api/profile` | Read/update authenticated profile |
| GET | `/api/restaurants` | Search restaurants in profile city (`q`, `cuisine`) |
| GET | `/api/restaurants/{restaurant_id}/menu` | Safe menu for a restaurant |
| GET | `/api/cart` | Current user's cart |
| POST | `/api/cart/items` | Add/set quantity (`dish_id`, `quantity`) |
| POST | `/api/orders/preview` | Create a five-minute, one-use preview ID |
| POST | `/api/orders` | Place order using preview ID; >₹2,000 needs `confirm_high_value: true` |
| GET | `/api/orders` | List authenticated user's orders |
| POST | `/api/chat` | Gemini chat with tool calling |
| GET | `/genie` | Minimal Genie web UI |
| POST | `/mcp` | MCP Streamable HTTP endpoint |

## MCP tools

- `search_dishes`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order`
- `place_order`
- `track_order`

Connect an MCP client to `http://localhost:8000/mcp` and configure the bearer token as its Authorization header. Use MCP Inspector to verify tool schemas and authenticated calls.

## Guardrails

- Every cart/order is scoped to the authenticated user.
- Diet and allergen constraints are checked on search, menu, cart changes, preview and order placement.
- A cart can contain dishes from only one restaurant.
- Closed restaurants are blocked using both the supplied `is_open` flag and `open_hours` in Asia/Kolkata time.
- Preview IDs are tied to the user and cart signature, expire after five minutes and can be used once.
- Orders above ₹2,000 require a separate high-value confirmation flag.
- The Gemini agent does not receive restaurant descriptions, reducing prompt-injection exposure.
- The Gemini agent exposes preview, but not direct order-placement, as an LLM-callable function. A client must collect explicit user confirmation and call the order endpoint.

## Configuration

- `GEMINI_API_KEY` — required for Genie chat; never commit this value.
- `GEMINI_MODEL` — optional; defaults to `gemini-2.5-flash`.
- `DB` — optional SQLite path; defaults to `twiggy.db`.
- `STEP_SECONDS` — optional order lifecycle simulation interval; defaults to `30`.

## Important deployment note

SQLite on ephemeral/free hosting may be reset when an instance is redeployed or replaced. Use a persistent disk or migrate to managed PostgreSQL before relying on durable accounts/orders. Set allowed hosts and HTTPS at the hosting layer. Do not disable MCP transport security in a public production deployment without configuring the appropriate trusted-host policy.

## Verification

```bash
python -m py_compile app.py
python smoke.py
# after starting uvicorn in another terminal:
python eval.py --base-url http://127.0.0.1:8000
```

`smoke.py` exercises the MCP endpoint, diet/allergen filtering, cart operations and one-use preview behavior. It requires the dependencies in `requirements.txt`. The challenge's 25+ intent evaluation and full live Gemini/MCP Inspector verification must be run with a configured key and a running server; do not treat syntax compilation as an end-to-end pass.

Optional evaluation pricing inputs: `GEMINI_INPUT_USD_PER_MILLION` and `GEMINI_OUTPUT_USD_PER_MILLION`. Leave unset to report token counts without inventing a cost estimate.
