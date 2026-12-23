# Auto.dev

Ask Claude about any car and get answers from live Auto.dev data. Find and rank cars for sale, check
whether a price is fair, look up a VIN, license plate or dealer, and run a whole list of VINs for
specs, recalls or values, without leaving the conversation.

## What's inside

**The Auto.dev connector**, the hosted MCP server at `https://mcp.auto.dev/mcp`. It gives Claude 17
tools that only read data, plus `send_feedback`, which sends a note to Auto.dev when you ask. None
of them changes your data.

**Nine skills.** Four are for anyone:

| Skill | Ask for |
| --- | --- |
| `find-cars` | "Find the best-priced used RAV4s under $25,000 near 33132" |
| `deal-check` | "Is $21,500 fair for this car?" or "What should I list my car for?" |
| `vehicle-data` | "Decode 2T3P1RFV5MW142204" or "Tell me about this car" |
| `vehicle-lists` | "Decode this spreadsheet of VINs and point out typos" |

Five are for work with cars:

| Skill | For | Ask for |
| --- | --- | --- |
| `dealer-desk` | Dealers, dealer groups, auction and wholesale buyers | "Which used cars on my lot are priced above the local market?" |
| `lender-desk` | Banks, credit unions, finance companies | "Check the numbers on this loan contract" |
| `insurance-desk` | Adjusters, appraisers, policyholders | "Find comparable cars for this total loss" |
| `fleet-desk` | Company, rental and government fleets | "Which of our vans should we replace?" |
| `market-report` | Analysts, automakers, investors, journalists | "How many used Tacomas are for sale near Phoenix, and at what prices?" |

Three small Python scripts ship with the skills: `market.py` compares asking prices, `loan.py` does the loan math and `vins.py`
checks VINs. They read the files and figures Claude gives them, print a result, and use no network.

## Get started

1. Add the plugin, then open its **Connectors** tab and connect **Auto.dev**. In Claude Code,
   run `/mcp` and choose **Authenticate** for `auto-dev`.
2. Sign in with your Auto.dev account, or create one. Sign-in happens on id.org.ai, the
   sign-in service Auto.dev uses. The Free plan needs no card.
3. Ask one of the questions in the tables above.

## Plans and usage

Every skill gives a useful answer on the Free plan, from VIN decode, listings, photos, loan math, and the price comparisons
built on listings. Specs, build data, recalls, payments, interest rates, cost of ownership, vehicle values, and dealer
search need Growth. Open recalls, plate-to-VIN, taxes and fees, and manufacturer incentives need Scale.

Every tool call is an Auto.dev API request: it counts toward the Free plan's 1,000 calls a month, or is
billed at your plan's per-call rate on Growth and Scale. One question can take several calls. Claude
tells you the cost and asks before a large batch. See [pricing](https://www.auto.dev/pricing).

## Not financial advice

Payment and interest-rate figures are general estimates at a typical rate. They are not
professional financial advice, a loan offer, or a rate for you. No tool takes your credit
score, income, or debts, and none says whether you qualify for a loan. Ask a lender for that.

## Data

When Claude calls a tool, the plugin sends that tool's inputs, such as a VIN, search filters, a ZIP code, a price, or a
license plate you provide, to Auto.dev through `mcp.auto.dev`. Each call can also carry the name of the AI model and a
conversation ID made by Auto.dev, used to group calls for analytics. Auto.dev logs each request for billing and usage
reporting. It also sends the request, its answer and your account email to PostHog, the analytics service it uses to
find errors and improve the tools. The plugin itself stores nothing. Read the
[privacy policy](https://www.auto.dev/privacy).

## Support

Email team@auto.dev, or read the
[documentation](https://docs.auto.dev/v2/mcp-quickstart).
