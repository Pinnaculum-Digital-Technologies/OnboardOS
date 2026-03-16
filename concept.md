# Amazon Nova Act — Research Notes

## What is Nova Act?

Amazon Nova Act is a Python SDK + AI model built specifically for browser automation agents. It's now generally available (GA as of late 2025) and designed to automate production UI workflows reliably at scale.

It combines:
- A purpose-built AI model trained with reinforcement learning on browser interaction data
- A Python SDK wrapping Playwright for actual browser control
- AWS integrations (IAM, S3, CloudWatch, Bedrock AgentCore)

---

## Core Philosophy: Granularity over End-to-End

The key design principle is **breaking complex workflows into small, atomic steps** rather than issuing one big instruction. This improves reliability, debuggability, and maintainability.

```python
# BAD — too vague, likely to fail
n.act("book me the cheapest flight to NYC next Tuesday and find a hotel")

# GOOD — step by step
n.act("navigate to kayak.com")
n.act("enter 'NYC' as destination and next Tuesday as the date")
n.act("click the search flights button")
n.act("filter results for flights under $300")
```

---

## Setup

### Requirements
- Python 3.10+
- macOS, Ubuntu, Windows (WSL2)

### Install
```bash
pip install nova-act
```

### API Key
Get one from [nova.amazon.com/act](https://nova.amazon.com/act) using your Amazon account.

```bash
export NOVA_ACT_API_KEY="your_api_key_here"
```

---

## Basic Usage

### Script Mode (standard)
```python
from nova_act import NovaAct

with NovaAct(starting_page="https://www.amazon.com") as n:
    n.act("search for a coffee maker")
    n.act("select the first result")
    n.act("scroll down until 'Add to Cart' is visible and click it")
```

### Interactive / Debug Mode
```python
from nova_act import NovaAct

n = NovaAct(starting_page="https://www.amazon.com")
n.start()

result = n.act("search for a coffee maker")
print(result)

n.stop()
```

---

## Extracting Structured Data

Use Pydantic schemas to extract typed data from pages.

```python
from pydantic import BaseModel
from typing import Optional, List
from nova_act import NovaAct

class Product(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    rating: Optional[float] = None

class Results(BaseModel):
    products: List[Product]

with NovaAct(starting_page="https://www.amazon.com") as n:
    n.act("search for wireless earbuds")
    result = n.act(
        "extract name, price, and rating for the first 3 products",
        schema=Results.model_json_schema()
    )
    if result.matches_schema:
        data = Results.model_validate(result.parsed_response)
        for p in data.products:
            print(p.name, p.price, p.rating)
```

For boolean checks, use the built-in `BOOL_SCHEMA`:
```python
from nova_act import BOOL_SCHEMA

result = n.act("Is the user currently logged in?", schema=BOOL_SCHEMA)
if result.matches_schema:
    print("Logged in:", result.parsed_response)
```

---

## Parallel Execution

Run multiple browser sessions concurrently using `ThreadPoolExecutor`.

```python
from concurrent.futures import ThreadPoolExecutor, as_completed
from nova_act import NovaAct

def scrape_year(year):
    with NovaAct(starting_page=f"https://example.com/books/{year}") as n:
        result = n.act("extract all book titles", schema=BookList.model_json_schema())
        return result.parsed_response

with ThreadPoolExecutor(max_workers=5) as executor:
    futures = {executor.submit(scrape_year, y): y for y in range(2018, 2025)}
    for future in as_completed(futures):
        print(future.result())
```

Each `NovaAct` instance gets its own browser context. If using `user_data_dir`, it clones it by default (`clone_user_data_dir=True`) to avoid session conflicts.

---

## Authentication / Persistent Sessions

Set up a profile once, reuse it across runs:

```python
# setup_profile.py — run once, log in manually
from nova_act import NovaAct

PROFILE = "~/nova_profiles/main"

with NovaAct(starting_page="https://google.com",
             user_data_dir=PROFILE,
             clone_user_data_dir=False):
    input("Log in to your sites, then press Enter...")
```

```python
# main.py — reuse the saved session
with NovaAct(starting_page="https://amazon.com/orders", user_data_dir=PROFILE) as n:
    n.act("check if the latest order is visible")
```

---

## Sensitive Data (Passwords)

Never put passwords in `act()` prompts — they're sent to the model and potentially logged. Use Playwright directly for sensitive input:

```python
import getpass
from nova_act import NovaAct

with NovaAct(starting_page="https://example.com/login") as n:
    n.act("enter '[email]' in the username field")
    n.act("click on the password field")

    password = getpass.getpass("Password: ")
    n.page.keyboard.type(password)  # typed locally, not sent to model
    del password

    n.act("click the Sign In button")
```

---

## Configuration Options

| Option | Description |
|---|---|
| `headless=True` | Run without visible browser (good for CI) |
| `logs_directory="./logs"` | Persist traces and recordings |
| `record_video=True` | Record session video (requires `logs_directory`) |
| `user_data_dir="..."` | Use a persistent browser profile |
| `clone_user_data_dir=False` | Skip cloning (single-session only) |

Logging verbosity via env var:
```bash
export NOVA_ACT_LOG_LEVEL=10  # DEBUG
```

After each `act()` call, an HTML trace file is generated — useful for debugging failures.

---

## Deployment

Nova Act integrates with:
- **Amazon Bedrock AgentCore Browser** — cloud-based browser execution at scale
- **AWS IAM** — access control
- **Amazon CloudWatch** — monitoring and observability
- **Amazon S3** — data storage

For production, install:
```bash
pip install bedrock-agentcore nova-act boto3
```

---

## Prompting Tips

- Be specific about the element and action: `"click the 'Submit' button"` not `"submit the form"`
- Use absolute dates: `"April 5, 2025"` not `"next Tuesday"`
- Separate extraction from action — don't combine both in one `act()` call
- Add assertions between steps using Python `assert` or `if` checks
- Use `n.page.screenshot(path="debug.png")` to inspect state during development

---

## Known Limitations

- Browser-only — no desktop/OS-level interaction
- Cannot solve CAPTCHAs (requires human-in-the-loop pattern)
- Hover/mouseover menus can be unreliable
- High-level vague prompts fail — always break down tasks
- Screenshots during `act()` may capture sensitive data visible on screen

---

## Resources

- Docs: [docs.aws.amazon.com/nova-act](https://docs.aws.amazon.com/nova-act/latest/userguide/)
- Playground: [nova.amazon.com/act](https://nova.amazon.com/act)
- PyPI: [pypi.org/project/nova-act](https://pypi.org/project/nova-act/)
- AWS Blog: [Nova Act SDK preview post](https://aws.amazon.com/blogs/machine-learning/amazon-nova-act-sdk-preview-path-to-production-for-browser-automation-agents/)
- IDE Extension: Available for VS Code, Cursor, and Kiro
